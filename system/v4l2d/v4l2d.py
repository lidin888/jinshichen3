#!/usr/bin/env python3
"""
V4L2 Camera Daemon — all cameras (road, wide_road, stereo_left, stereo_right).
Merged from upstream v4l2d + stereod.

All four cameras share identical capture/send/restart logic driven by
CameraConfig data.  Only the VisionIPC server differs:
  "camerad" — road + wide_road  (consumed by modeld)
  "stereod"  — stereo_left + stereo_right  (consumed by gridd, recordd)
"""

import os
import threading
import time
from collections import namedtuple
from dataclasses import dataclass, field
from collections.abc import Generator

from msgq.visionipc import VisionIpcServer, VisionStreamType
from cereal import messaging
from openpilot.common.realtime import Ratekeeper
from openpilot.common.swaglog import cloudlog
from openpilot.system.hardware import HARDWARE
from openpilot.common.params import Params

# ---------------------------------------------------------------------------
# Stream type IDs — all cameras in one place
# EOP stereo IDs extend upstream enum (msgq not modified; raw ints are fine
# as long as publisher and all subscribers use these same constants).
# ---------------------------------------------------------------------------
STREAM_ROAD         = VisionStreamType.VISION_STREAM_ROAD        # 0
STREAM_WIDE_ROAD    = VisionStreamType.VISION_STREAM_WIDE_ROAD   # 2
STREAM_STEREO_LEFT  = 4   # EOP extension
STREAM_STEREO_RIGHT = 5   # EOP extension
STREAM_STEREO_DEPTH = 6   # EOP extension (reserved)

# ---------------------------------------------------------------------------
# CameraConfig — single source of truth for each camera
# ---------------------------------------------------------------------------
CameraConfig = namedtuple("CameraConfig", [
  "msg_name",     # cereal message name published each frame
  "stream_type",  # VisionIPC stream ID (int or VisionStreamType)
  "device_path",  # /dev/videoN — may be overridden by HAL or discovery
  "cam_id",       # unique string ID used for health params and logging
  "vipc_server",  # "camerad" or "stereod"
  "sensor",       # messaging.log.FrameData.ImageSensor value
])

CAMERA_RESTART_COOLDOWN_SEC = float(os.getenv("CSI_RESTART_COOLDOWN_SEC", "1.0"))


# ---------------------------------------------------------------------------
# Device discovery — robust discovery by sensor name or device path
# ---------------------------------------------------------------------------
def _get_video_device_name(node: str) -> str:
  """Read the V4L2 device name from sysfs."""
  try:
    with open(f"/sys/class/video4linux/{node}/name") as f:
      return f.read().strip().lower()
  except Exception:
    return ""


def _find_device(candidates: list[str], sensor_name: str | None = None, exclude: set[str] | None = None) -> str:
  """
  Discovery logic:
  1. If sensor_name is provided, search /sys/class/video4linux for a match.
  2. Fall back to candidates (first existing path).
  3. Final fallback to first candidate (will fail at open).
  """
  exclude = exclude or set()

  if sensor_name:
    # Rockchip nodes often look like 'rkisp-statistics', 'rkisp_mainpath', etc.
    for node in sorted(os.listdir("/sys/class/video4linux")):
      dev_path = f"/dev/{node}"
      if dev_path in exclude:
        continue

      name = _get_video_device_name(node)
      # Match sensor name (e.g., 'gc4653' or 'ox03c10')
      if sensor_name.lower() in name and ("mainpath" in name or "mp" in name or "cap" in name):
        return dev_path

  for p in candidates:
    if os.path.exists(p) and p not in exclude:
      return p
  return candidates[0]


def _default_camera_configs() -> list[CameraConfig]:
  """Default camera configs for LubanCat5 BTB (RK3588)."""
  sensor = messaging.log.FrameData.ImageSensor
  params = Params()
  stereo_enabled = params.get_bool("EOPStereoEnabled")
  used_nodes: set[str] = set()

  def _find_and_track(candidates, name):
    dev = _find_device(candidates, name, exclude=used_nodes)
    used_nodes.add(dev)
    return dev

  configs = [
    CameraConfig(
      msg_name    = "roadCameraState",
      stream_type = STREAM_ROAD,
      device_path = _find_and_track(["/dev/video0", "/dev/video2"], "ox03c10"),
      cam_id      = "road_camera",
      vipc_server = "camerad",
      sensor      = sensor.ox03c10,
    ),
    CameraConfig(
      msg_name    = "wideRoadCameraState",
      stream_type = STREAM_WIDE_ROAD,
      device_path = _find_and_track(["/dev/video1", "/dev/video3"], "ox03c10"),
      cam_id      = "wide_camera",
      vipc_server = "camerad",
      sensor      = sensor.ox03c10,
    ),
  ]

  if stereo_enabled:
    configs.extend([
      CameraConfig(
        msg_name    = "stereoCameraState",
        stream_type = STREAM_STEREO_LEFT,
        device_path = _find_and_track(["/dev/video22", "/dev/video4"], "gc4653"),
        cam_id      = "stereo_left_camera",
        vipc_server = "stereod",
        sensor      = sensor.gc4653,
      ),
      CameraConfig(
        msg_name    = "stereoCameraStateRight",
        stream_type = STREAM_STEREO_RIGHT,
        device_path = _find_and_track(["/dev/video31", "/dev/video5"], "gc4653"),
        cam_id      = "stereo_right_camera",
        vipc_server = "stereod",
        sensor      = sensor.gc4653,
      ),
    ])
  
  return configs


def load_camera_configs() -> list[CameraConfig]:
  """Load configs from HAL; fall back to defaults."""
  sensor = messaging.log.FrameData.ImageSensor
  params = Params()
  stereo_enabled = params.get_bool("EOPStereoEnabled")

  # Map HAL stream name → (stream_type, vipc_server, sensor, sensor_name)
  _HAL_STREAM_MAP = {
    "road":          (STREAM_ROAD,         "camerad", sensor.ox03c10, "ox03c10"),
    "wide_road":     (STREAM_WIDE_ROAD,    "camerad", sensor.ox03c10, "ox03c10"),
    "stereo_left":   (STREAM_STEREO_LEFT,  "stereod", sensor.gc4653,  "gc4653"),
    "stereo_right":  (STREAM_STEREO_RIGHT, "stereod", sensor.gc4653,  "gc4653"),
    "stereo_depth":  (STREAM_STEREO_DEPTH, "stereod", sensor.gc4653,  "gc4653"),
  }
  _HAL_MSG_MAP = {
    "road":         "roadCameraState",
    "wide_road":    "wideRoadCameraState",
    "stereo_left":  "stereoCameraState",
    "stereo_right": "stereoCameraStateRight",
  }

  try:
    hw_configs = HARDWARE.get_camera_configs()
  except Exception:
    hw_configs = []

  configs: list[CameraConfig] = []
  used_nodes: set[str] = set()

  for cam in hw_configs:
    stream_name = cam.get("stream", "").lower()
    if stream_name not in _HAL_STREAM_MAP:
      cloudlog.warning(f"v4l2d: unknown HAL stream '{stream_name}', skipping")
      continue
    
    if "stereo" in stream_name and not stereo_enabled:
      continue

    stream_type, vipc_server, cam_sensor, sensor_name = _HAL_STREAM_MAP[stream_name]
    
    device_path = cam.get("device")
    if not device_path:
      device_path = _find_device(["/dev/video0"], sensor_name, exclude=used_nodes)
    
    used_nodes.add(device_path)

    configs.append(CameraConfig(
      msg_name    = _HAL_MSG_MAP.get(stream_name, "roadCameraState"),
      stream_type = stream_type,
      device_path = device_path,
      cam_id      = cam.get("id", stream_name + "_camera"),
      vipc_server = vipc_server,
      sensor      = cam_sensor,
    ))

  if not configs:
    configs = _default_camera_configs()
  return configs


# ---------------------------------------------------------------------------
# Per-camera runtime state
# ---------------------------------------------------------------------------
@dataclass
class CameraState:
  config: CameraConfig
  camera: object | None = None
  generator: Generator | None = None
  frame_id: int = 0
  buffers_created: bool = False
  restart_time: float = 0.0
  healthy: bool = False

  @property
  def health_param(self) -> str:
    parts = self.config.cam_id.replace("-", "_").split("_")
    return "".join(p.capitalize() for p in parts if p) + "Ready"


# ---------------------------------------------------------------------------
# V4L2 Daemon
# ---------------------------------------------------------------------------
class V4L2D:
  """V4L2 Camera Daemon — road, wide_road, stereo_left, stereo_right."""

  def __init__(self):
    self.params = Params()
    self.camera_configs = load_camera_configs()
    self._stop_event = threading.Event()

    cloudlog.info("v4l2d: cameras loaded: %s",
                  [c.cam_id for c in self.camera_configs])

    # cereal PubMaster — one entry per unique msg_name
    msg_names = list({c.msg_name for c in self.camera_configs})
    self.pm = messaging.PubMaster(msg_names)

    # VisionIPC servers — one per unique server name
    server_names = list({c.vipc_server for c in self.camera_configs})
    self._vipc: dict[str, VisionIpcServer] = {
      name: VisionIpcServer(name) for name in server_names
    }

    # Camera states and initial open
    self.camera_states: list[CameraState] = [
      CameraState(config=cfg) for cfg in self.camera_configs
    ]
    for state in self.camera_states:
      self._ensure_camera(state, initial=True)

    # Start VisionIPC listeners
    for srv in self._vipc.values():
      srv.start_listener()

    ready = sum(1 for s in self.camera_states if s.camera is not None)
    cloudlog.info("v4l2d: %d/%d cameras ready", ready, len(self.camera_states))

  # ---- health ---------------------------------------------------------------

  def _set_health(self, state: CameraState, healthy: bool) -> None:
    if state.healthy == healthy:
      return
    state.healthy = healthy
    try:
      self.params.put_bool(state.health_param, healthy)
    except Exception:
      pass

  # ---- camera lifecycle -----------------------------------------------------

  def _release_camera(self, state: CameraState) -> None:
    if state.camera is not None:
      try:
        if hasattr(state.camera, "close"):
          state.camera.close()
      except Exception:
        pass
    state.camera = None
    state.generator = None

  def _ensure_camera(self, state: CameraState, initial: bool = False) -> bool:
    if state.camera is not None and state.generator is not None:
      return True
    now = time.monotonic()
    if not initial and now < state.restart_time:
      return False
    try:
      hal = HARDWARE.get_camera_hal()
      camera = hal.open_camera(
        device_path=state.config.device_path,
        stream_type=state.config.stream_type,
        cam_id=state.config.cam_id,
      )
      if not state.buffers_created:
        self._vipc[state.config.vipc_server].create_buffers(
          state.config.stream_type, 4, camera.W, camera.H
        )
        state.buffers_created = True
      state.camera = camera
      state.generator = camera.read_frames()
      state.restart_time = now
      self._set_health(state, True)
      cloudlog.info("v4l2d: %s opened (%dx%d)", state.config.cam_id, camera.W, camera.H)
      return True
    except Exception as e:
      cloudlog.error("v4l2d: %s open failed: %s", state.config.cam_id, e)
      self._set_health(state, False)
      state.restart_time = now + CAMERA_RESTART_COOLDOWN_SEC
      self._release_camera(state)
      return False

  def _get_frame(self, state: CameraState) -> object | None:
    if state.camera is None or state.generator is None:
      return None
    try:
      frame_obj = next(state.generator)
      self._set_health(state, True)
      return frame_obj
    except StopIteration:
      cloudlog.warning("v4l2d: %s generator exhausted", state.config.cam_id)
    except Exception as e:
      cloudlog.warning("v4l2d: %s capture error: %s", state.config.cam_id, e)
    self._set_health(state, False)
    self._release_camera(state)
    state.restart_time = time.monotonic() + CAMERA_RESTART_COOLDOWN_SEC
    return None

  # ---- frame send (identical for all cameras) -------------------------------

  def _send_frame(self, frame_obj: object, state: CameraState) -> None:
    ts = int(time.monotonic() * 1e9)

    try:
      self._vipc[state.config.vipc_server].send(
        state.config.stream_type,
        frame_obj.data,
        state.frame_id, ts, ts,
      )
    except Exception as e:
      cloudlog.error("v4l2d: %s VisionIPC send error: %s", state.config.cam_id, e)
      return

    try:
      dat = messaging.new_message(state.config.msg_name, valid=True)
      setattr(dat, state.config.msg_name, {
        "frameId":           state.frame_id,
        "timestampSof":      ts,
        "timestampEof":      ts,
        "exposureTime":      frame_obj.exposure_time,
        "gain":              frame_obj.analog_gain,
        "exposureValPercent": (1.0 - frame_obj.light_level) * 100.0,
        "sensor":            state.config.sensor,
        "transform":         [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0],
      })
      self.pm.send(state.config.msg_name, dat)
    except Exception as e:
      cloudlog.error("v4l2d: %s cereal send error: %s", state.config.cam_id, e)

  # ---- per-camera thread (identical for all cameras) -----------------------

  def camera_runner(self, state: CameraState) -> None:
    cloudlog.info("v4l2d: %s capture thread started", state.config.cam_id)
    rk: Ratekeeper | None = None

    try:
      while not self._stop_event.is_set():
        if not self._ensure_camera(state):
          time.sleep(0.1)
          continue

        if rk is None:
          rk = Ratekeeper(20, None)

        frame_obj = self._get_frame(state)
        if frame_obj is None:
          rk = None
          time.sleep(0.05)
          continue

        try:
          self._send_frame(frame_obj, state)
          state.frame_id += 1
          if rk is not None:
            rk.keep_time()
          if state.frame_id % 200 == 0:
            cloudlog.debug("v4l2d: %s frame %d", state.config.cam_id, state.frame_id)
        except Exception as e:
          cloudlog.error("v4l2d: %s frame error: %s", state.config.cam_id, e)
          rk = None
          self._set_health(state, False)
          self._release_camera(state)
          state.restart_time = time.monotonic() + CAMERA_RESTART_COOLDOWN_SEC
          time.sleep(0.05)
    finally:
      cloudlog.info("v4l2d: %s stopped (%d frames)", state.config.cam_id, state.frame_id)
      self._release_camera(state)
      self._set_health(state, False)

  # ---- main run loop --------------------------------------------------------

  def run(self) -> int:
    threads: list[tuple[CameraState, threading.Thread]] = []
    for state in self.camera_states:
      t = threading.Thread(
        target=self.camera_runner,
        args=(state,),
        daemon=True,
        name=f"cam_{state.config.cam_id}",
      )
      t.start()
      threads.append((state, t))
      cloudlog.info("v4l2d: started thread %s", state.config.cam_id)

    if not threads:
      cloudlog.error("v4l2d: no camera threads started — exiting")
      return 1

    try:
      while not self._stop_event.is_set():
        time.sleep(5)
        for idx, (state, t) in enumerate(list(threads)):
          if not t.is_alive():
            cloudlog.warning("v4l2d: %s thread died; restarting", state.config.cam_id)
            new_t = threading.Thread(
              target=self.camera_runner,
              args=(state,),
              daemon=True,
              name=f"cam_{state.config.cam_id}",
            )
            new_t.start()
            threads[idx] = (state, new_t)
    except KeyboardInterrupt:
      pass
    finally:
      cloudlog.info("v4l2d: shutting down")
      self._stop_event.set()
      for _state, t in threads:
        t.join(timeout=2.0)
    return 0


def main() -> int:
  try:
    device_type = HARDWARE.get_device_type()
    cloudlog.info("v4l2d: running on %s", device_type)
  except Exception as e:
    cloudlog.warning("v4l2d: could not detect hardware: %s", e)
  return V4L2D().run()


if __name__ == "__main__":
  exit(main())

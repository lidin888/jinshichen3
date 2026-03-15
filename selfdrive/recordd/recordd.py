#!/usr/bin/env python3
"""
RecordD — DVR recording daemon.

Continuously records stereo_right camera (and optionally road camera) to
SD card as a ring buffer of H.265 MP4 segments.

On crash (manager restart) or manual trigger via Params("RecordSnap"),
the last N segments are copied to a timestamped snap directory.

Architecture:
  VisionIPC (stereod → VISION_STREAM_STEREO_RIGHT)
    │  NV12 frames at 20 Hz
    ▼
  MPPEncoder (RK3588 H.265 hardware, or libx265 fallback)
    │  encoded frames
    ▼
  RingBuffer  (circular file segments, default 5 min × 60s = 30 segments)
    │
    ├─ Normal:  overwrite oldest on full
    └─ Snap:    copy last N segments to /data/media/snap/crash_YYYYMMDD_HHMMSS/

Params (common/params_keys.h):
  RecordEnabled      BOOL  "1"   — enable/disable DVR
  RecordDurationMin  INT   "5"   — ring buffer depth in minutes
  RecordSnapOnCrash  BOOL  "1"   — auto-snap on clean shutdown (manager exit)
  RecordSnap         BOOL  "0"   — set to "1" to trigger manual snap; cleared after
"""

from __future__ import annotations

import os
import time
import logging
from pathlib import Path

from openpilot.common.params import Params
from openpilot.common.realtime import Ratekeeper

from msgq.visionipc import VisionIpcClient
from openpilot.selfdrive.recordd.ring_buffer import RingBuffer
from openpilot.selfdrive.recordd.mpp_encoder import MPPEncoder, SEGMENT_DURATION_S

logger = logging.getLogger(__name__)

# VisionIPC stream for recording — EOP stereo_right stream ID (matches v4l2d)
_STREAM_STEREO_RIGHT = 5
VIPC_SERVER_NAME = "stereod"

# Storage defaults
DEFAULT_RECORD_DIR = "/data/media/dvr"
DEFAULT_SNAP_SEGMENTS = 4   # snap last 4 × 60s = 4 minutes of footage


def _get_record_dir() -> Path:
  """Return the recording directory (prefer SD card if mounted)."""
  sd_path = Path("/media/sd/dvr")
  try:
    if sd_path.parent.is_mount():
      return sd_path
  except Exception:
    pass
  return Path(DEFAULT_RECORD_DIR)


class RecordD:
  def __init__(self) -> None:
    self.params = Params()
    self._enabled = self.params.get_bool("EOPRecordEnabled")
    self._snap_on_exit = self.params.get_bool("EOPRecordSnapOnCrash")

    duration_min = int(self.params.get("EOPRecordDurationMin", encoding="utf8") or "5")
    max_segments = max(1, duration_min)  # 1 segment per minute

    record_dir = _get_record_dir()
    self._ring = RingBuffer(record_dir, max_segments=max_segments)

    self._encoder: MPPEncoder | None = None
    self._seg_start: float = 0.0
    self._current_seg: Path | None = None

    self._rk = Ratekeeper(20, print_delay_threshold=None)

  # ------------------------------------------------------------------
  def run(self) -> None:
    if not self._enabled:
      logger.info("RecordD: disabled via EOPRecordEnabled param — exiting")
      return

    vipc = VisionIpcClient(VIPC_SERVER_NAME, _STREAM_STEREO_RIGHT, True)

    logger.info("RecordD: waiting for VisionIPC (%s stereo_right)...", VIPC_SERVER_NAME)
    while not vipc.connect(False):
      time.sleep(0.5)
    logger.info("RecordD: VisionIPC connected  %dx%d", vipc.width, vipc.height)

    self._encoder = MPPEncoder(
      width=vipc.width,
      height=vipc.height,
      fps=20,
      bitrate_kbps=2000,
    )

    if not self._encoder.available:
      logger.warning("RecordD: encoder unavailable — exiting")
      return

    self._open_segment()

    try:
      while True:
        buf = vipc.recv()
        if buf is None:
          self._rk.keep_time()
          continue

        # Write frame to encoder
        self._encoder.write_frame(bytes(buf.data))

        # Rotate segment on interval
        elapsed = time.monotonic() - self._seg_start
        if elapsed >= SEGMENT_DURATION_S:
          self._rotate_segment()

        # Check for manual snap trigger
        if self.params.get_bool("EOPRecordSnap"):
          self._do_snap()
          self.params.put_bool("EOPRecordSnap", False)

        self._rk.keep_time()

    except KeyboardInterrupt:
      pass
    finally:
      self._close_segment()
      if self._snap_on_exit:
        self._do_snap()

  # ------------------------------------------------------------------
  def _open_segment(self) -> None:
    path = self._ring.next_path()
    if self._encoder and self._encoder.open(path):
      self._current_seg = path
      self._seg_start = time.monotonic()
      logger.info("RecordD: recording → %s", path.name)
    else:
      self._current_seg = None

  def _rotate_segment(self) -> None:
    self._close_segment()
    self._open_segment()

  def _close_segment(self) -> None:
    if self._encoder:
      self._encoder.close()
    if self._current_seg is not None:
      self._ring.commit(self._current_seg)
      self._current_seg = None

  def _do_snap(self) -> None:
    dest = self._ring.snap(n_segments=DEFAULT_SNAP_SEGMENTS)
    if dest:
      logger.info("RecordD: snap saved → %s", dest)


def main() -> None:
  logging.basicConfig(level=logging.INFO)
  RecordD().run()


if __name__ == "__main__":
  main()

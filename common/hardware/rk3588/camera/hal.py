from collections.abc import Generator
from dataclasses import dataclass
import numpy as np
from openpilot.common.hardware.rk3588.camera.v4l2 import V4L2Camera, V4L2Config, V4L2PixelFormat, V4L2Buffer
from openpilot.common.hardware.rk3588.camera.exposure import ExposureController


@dataclass
class CameraFrame:
  """Wrapper for captured frame providing both FD and data access."""

  buf: V4L2Buffer
  camera: V4L2Camera
  exposure_time: float = 0.0
  analog_gain: float = 1.0
  mean_brightness: float = 0.0

  @property
  def light_level(self) -> float:
    """Estimate ambient light level (0.0 to 1.0) based on exposure effort.
    1.0 = Very Bright, 0.0 = Very Dark
    """
    # Exposure effort = time * gain
    # Min effort ≈ 0.1, Max effort ≈ 1600
    effort = self.exposure_time * self.analog_gain
    if effort <= 0:
      return 0.5
    
    # Logarithmic mapping for more natural brightness transition
    log_effort = np.log10(effort)
    log_min = np.log10(0.1)
    log_max = np.log10(1600.0)
    
    # Normalize effort to 0.0 (bright) - 1.0 (dark)
    normalized_effort = (log_effort - log_min) / (log_max - log_min)
    normalized_effort = np.clip(normalized_effort, 0.0, 1.0)
    
    # Invert so 1.0 is bright
    return 1.0 - normalized_effort

  @property
  def data(self) -> bytes:
    """Get frame data as bytes (maps if needed)."""
    # Use get_frame_data which returns numpy array, then tobytes
    arr = self.camera.get_frame_data(self.buf)
    if arr is not None:
      return arr.tobytes()
    return b""

  @property
  def fd(self) -> int | None:
    """Get DMA-BUF file descriptor (primary/Y plane)."""
    if not self.buf.planes:
      return None
    return self.buf.planes[0].dmabuf_fd

  @property
  def timestamp(self) -> int:
    return self.buf.timestamp

  @property
  def width(self) -> int:
    return self.camera.config.width

  @property
  def height(self) -> int:
    return self.camera.config.height

  @property
  def stride(self) -> int:
    # NV12 stride is usually width, but V4L2 might have padding
    # For now assume width, or get from bytes per line if available
    return self.camera.config.width


class CameraSession:
  """
  Represents an active camera session (Road, Wide, etc.)
  Wraps V4L2Camera and ExposureController.
  """

  def __init__(self, device_path: str, stream_type: int, width: int = 1928, height: int = 1208, fps: int = 20, cam_id: str = "camera"):
    self.device_path = device_path
    self.stream_type = stream_type
    self.width = width
    self.height = height
    self.fps = fps
    self.cam_id = cam_id
    self.frame_id = 0

    # Initialize V4L2 Camera
    self.config = V4L2Config(
      device_path=self.device_path, width=self.width, height=self.height, pixel_format=V4L2PixelFormat.NV12, fps=self.fps, buffer_count=4, memory_type="dmabuf"
    )
    self.camera = V4L2Camera(self.config)

    # Initialize Exposure Controller (software AE)
    self.exposure = ExposureController(self.device_path)

    # Init hardware
    if not self.camera.open_device():
      raise RuntimeError(f"Failed to open camera {device_path}")

    # Initialize Sensor Driver (needs valid V4L2 fd)
    from openpilot.common.hardware.rk3588.camera.sensors import OX03C10Driver, GC4653Driver
    if "stereo" in self.cam_id:
      self.sensor_driver = GC4653Driver(self.camera)
    else:
      self.sensor_driver = OX03C10Driver(self.camera)
    self.sensor_driver.initialize()

    if not self.camera.set_format():
      raise RuntimeError(f"Failed to set format for {cam_id}")

    if not self.camera.request_buffers():
      raise RuntimeError(f"Failed to request buffers for {cam_id}")

    if not self.camera.setup_buffers():
      raise RuntimeError(f"Failed to setup buffers for {cam_id}")

    if not self.camera.start_streaming():
      raise RuntimeError(f"Failed to start streaming {cam_id}")

    # Update actual dimensions from driver
    self.width = self.config.width
    self.height = self.config.height

  @property
  def W(self):
    return self.width

  @property
  def H(self):
    return self.height

  @property
  def sensor_specs(self):
    # Compatibility with v4l2d expectation
    return {'fps': self.fps}

  def read_frames(self) -> Generator[CameraFrame, None, None]:
    """Yields CameraFrame objects."""
    try:
      while True:
        # Release previous buffer if held
        if self.current_buffer is not None:
          self.camera.queue_buffer(self.current_buffer)
          self.current_buffer = None

        # Capture new frame
        buf = self.camera.capture_frame()
        if buf is not None:
          self.current_buffer = buf
          self.frame_id += 1

          # Get frame data for exposure analysis
          exposure_info = {}
          if self.frame_id % 5 == 0:  # Analyze every 5th frame for efficiency
            frame_data = self.camera.get_frame_data(buf)
            if frame_data is not None:
              # NV12: Y plane is the first width*height bytes
              y_plane = frame_data[:self.width * self.height].reshape((self.height, self.width))
              _, exposure_info = self.exposure.process_frame(y_plane)

          params = self.exposure.get_current_params()
          # Use mean_brightness from stats or estimate from exposure if not available
          mean_brightness = exposure_info.get('brightness_stats', {}).get('mean_brightness', 0.0)

          # Return wrapper with current exposure stats
          yield CameraFrame(
            buf=buf,
            camera=self.camera,
            exposure_time=params.exposure_time,
            analog_gain=params.analog_gain,
            mean_brightness=mean_brightness
          )

    except Exception as e:
      print(f"Error in read_frames for {self.cam_id}: {e}")

  def close(self):
    self.camera.close_device()


class RK3588CameraHAL:
  """
  Hardware Abstraction Layer for RK3588 Cameras.
  Serves as a factory for CameraSession.
  """

  def __init__(self):
    pass

  def open_camera(self, device_path: str, stream_type: int, cam_id: str) -> CameraSession:
    from openpilot.system.hardware import HARDWARE

    # Lookup specific config for this camera ID
    width = 1928  # Default OX03C10
    height = 1208  # Default OX03C10
    fps = 20  # Default

    for cfg in HARDWARE.get_camera_configs():
      if cfg.get("id") == cam_id:
        width = int(cfg.get("width", width))
        height = int(cfg.get("height", height))
        fps = int(cfg.get("fps", fps))
        break

    return CameraSession(device_path, stream_type, width=width, height=height, fps=fps, cam_id=cam_id)

  def close(self):
    pass

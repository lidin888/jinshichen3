"""
RK3588 MPP H.265 Encoder wrapper.

Uses ffmpeg with the rkmpp hardware encoder backend (h265_rkmpp or h264_rkmpp).
The RK3588 MPP (Rockchip Media Process Platform) exposes hardware video encoding
via /dev/mpp_service. ffmpeg's rkmpp plugin uses this directly.

NV12 frames are piped to ffmpeg stdin → encoded NAL units → output MP4 file.

If rkmpp is not available (dev machine), falls back to libx265 software encode.
"""

from __future__ import annotations

import subprocess
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Prefer RK3588 hardware encoder; fallback to software
ENCODERS = [
  ("h265_rkmpp", "rkmpp hardware H.265"),
  ("libx265",    "software H.265 fallback"),
]

SEGMENT_DURATION_S = 60  # each segment file covers this many seconds


class MPPEncoder:
  """
  Wraps an ffmpeg subprocess for NV12 → H.265 MP4 encoding.

  Usage:
    enc = MPPEncoder(width=1280, height=720, fps=20)
    enc.open(output_path)
    for nv12_frame in frames:
        enc.write_frame(nv12_frame)
    enc.close()
  """

  def __init__(
    self,
    width: int,
    height: int,
    fps: int = 20,
    bitrate_kbps: int = 2000,
  ) -> None:
    self.width = width
    self.height = height
    self.fps = fps
    self.bitrate_kbps = bitrate_kbps
    self._proc: subprocess.Popen | None = None
    self._encoder_name = self._detect_encoder()

  # ------------------------------------------------------------------
  def _detect_encoder(self) -> str:
    """Probe available ffmpeg encoders and return the best one."""
    for codec, desc in ENCODERS:
      try:
        result = subprocess.run(
          ["ffmpeg", "-hide_banner", "-encoders"],
          capture_output=True, text=True, timeout=5,
        )
        if codec in result.stdout:
          logger.info("MPPEncoder: using %s (%s)", codec, desc)
          return codec
      except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    logger.warning("MPPEncoder: ffmpeg not found — encoder disabled")
    return ""

  @property
  def available(self) -> bool:
    return bool(self._encoder_name)

  # ------------------------------------------------------------------
  def open(self, output_path: Path) -> bool:
    """Start ffmpeg subprocess writing to output_path."""
    if not self.available:
      return False
    if self._proc is not None:
      self.close()

    nv12_frame_bytes = self.width * self.height * 3 // 2

    cmd = [
      "ffmpeg",
      "-hide_banner", "-loglevel", "error",
      # Input: raw NV12 piped via stdin
      "-f", "rawvideo",
      "-pix_fmt", "nv12",
      "-s", f"{self.width}x{self.height}",
      "-r", str(self.fps),
      "-i", "pipe:0",
      # Encode
      "-c:v", self._encoder_name,
      "-b:v", f"{self.bitrate_kbps}k",
      # Output
      "-y", str(output_path),
    ]

    try:
      self._proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
      )
      logger.info("MPPEncoder: opened %s  (%dx%d @ %dfps)", output_path.name, self.width, self.height, self.fps)
      return True
    except OSError as e:
      logger.error("MPPEncoder: failed to start ffmpeg: %s", e)
      self._proc = None
      return False

  def write_frame(self, nv12_data: bytes) -> bool:
    """Write one NV12 frame to the encoder stdin."""
    if self._proc is None or self._proc.stdin is None:
      return False
    try:
      self._proc.stdin.write(nv12_data)
      return True
    except BrokenPipeError:
      logger.warning("MPPEncoder: broken pipe — encoder exited early")
      self._proc = None
      return False

  def close(self) -> None:
    """Flush and close the encoder subprocess."""
    if self._proc is None:
      return
    try:
      if self._proc.stdin:
        self._proc.stdin.close()
      self._proc.wait(timeout=10)
    except (subprocess.TimeoutExpired, OSError):
      self._proc.kill()
    finally:
      self._proc = None
      logger.debug("MPPEncoder: closed")

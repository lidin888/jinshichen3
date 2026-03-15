"""RK3588 Storage HAL Implementation — SD Card and Data Directories.

Direct HAL implementation following lubancat patterns.
RK3588StorageManager inherits from StorageInterface.

Usage (HAL style):
  from openpilot.system.hardware import HARDWARE
  storage = HARDWARE.get_storage_hal()
  root = storage.get_storage_root()
  free = storage.get_free_space()

Usage (Legacy style - still works):
  from openpilot.common.hardware.rk3588.storage import get_storage_root
  root = get_storage_root()

Reference: ~/lubancat examples for SD card mount patterns
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from openpilot.common.hardware.hal.storage import StorageInterface

import logging
logger = logging.getLogger(__name__)


# ============================================================================
# Storage Configuration
# ============================================================================

# SD card mount points to check (in priority order)
SD_CARD_MOUNT_POINTS = [
  Path("/mnt/sdcard"),
  Path("/media/sdcard"),
  Path("/mnt/sd-mmcblk1"),
  Path("/media/sd-mmcblk1"),
  Path("/run/media/sdcard"),
]

# Fallback storage (internal eMMC/flash)
FALLBACK_STORAGE = Path("/data")

# Minimum free space required (bytes)
MIN_FREE_SPACE_BYTES = 500 * 1024 * 1024  # 500 MB


# ============================================================================
# RK3588 Storage HAL Implementation
# ============================================================================

class RK3588StorageManager(StorageInterface):
  """RK3588 Storage HAL - SD card management following lubancat pattern.

  This class IS the HAL implementation - no wrapper layer.
  Inherits from StorageInterface for cross-platform compatibility.
  """

  def __init__(self, hardware=None):
    """Initialize Storage HAL.

    Args:
      hardware: RK3588Hardware instance (optional, for HAL compatibility)
    """
    super().__init__(hardware)
    self._cache_lock = threading.Lock()
    self._cached_root: Path | None = None
    self._cached_is_sdcard: bool | None = None
    self._last_check_time: float = 0.0
    self._check_interval: float = 10.0

  # ========================================================================
  # HAL Interface Methods
  # ========================================================================

  def initialize(self) -> None:
    """Initialize storage subsystem (HAL requirement)."""
    self._storage_root = self._detect_storage()
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown storage subsystem (HAL requirement)."""
    self._cached_root = None
    self._initialized = False

  def get_storage_root(self) -> Path | None:
    """Get the root storage path (HAL method)."""
    self._ensure_initialized()
    return self._detect_storage()

  def is_removable(self) -> bool:
    """Check if storage is removable (HAL method)."""
    self._ensure_initialized()

    root = self._detect_storage()
    if root is None:
      return False

    sd_indicators = ['/mnt/sd', '/media/sd', '/run/media/sd']
    return any(ind in str(root) for ind in sd_indicators)

  def get_total_space(self) -> int:
    """Get total storage space in bytes (HAL method)."""
    self._ensure_initialized()

    root = self._detect_storage()
    if root is None:
      return 0

    try:
      stat = os.statvfs(root)
      return stat.f_blocks * stat.f_frsize
    except OSError:
      return 0

  def get_free_space(self) -> int:
    """Get free storage space in bytes (HAL method)."""
    self._ensure_initialized()

    root = self._detect_storage()
    if root is None:
      return 0

    try:
      stat = os.statvfs(root)
      return stat.f_bavail * stat.f_frsize
    except OSError:
      return 0

  def is_write_protected(self) -> bool:
    """Check if storage is write protected (HAL method)."""
    self._ensure_initialized()

    root = self._detect_storage()
    if root is None:
      return True

    try:
      test_file = root / ".write_test"
      test_file.touch()
      test_file.unlink()
      return False
    except (OSError, PermissionError):
      return True

  def is_available(self) -> bool:
    """Check if storage is available (HAL method)."""
    self._ensure_initialized()

    root = self._detect_storage()
    if root is None:
      return False

    return root.exists() and root.is_dir()

  # ========================================================================
  # LubanCat-Style Direct Methods (Legacy + Preferred)
  # ========================================================================

  def get_sd_card_path(self) -> Path | None:
    """Find and return SD card mount point (LubanCat pattern)."""
    for mount_point in SD_CARD_MOUNT_POINTS:
      if mount_point.is_mount() and mount_point.exists():
        return mount_point
    return None

  def is_sd_card_available(self) -> bool:
    """Check if SD card is available (LubanCat pattern)."""
    return self.get_sd_card_path() is not None

  def get_storage_path(self, subdir: str) -> Path:
    """Get path within storage root, creating if needed (LubanCat pattern)."""
    root = self._detect_storage()
    if root is None:
      raise RuntimeError("No storage available")

    path = root / subdir
    path.mkdir(parents=True, exist_ok=True)
    return path

  def check_health(self) -> dict:
    """Check storage health (LubanCat pattern)."""
    root = self._detect_storage()
    if root is None:
      return {'healthy': False, 'error': 'No storage available'}

    try:
      free = self.get_free_space()
      total = self.get_total_space()

      health = {
        'healthy': free > MIN_FREE_SPACE_BYTES,
        'total_bytes': total,
        'free_bytes': free,
        'used_bytes': total - free,
        'is_sd_card': self.is_removable(),
        'write_protected': self.is_write_protected(),
      }

      if free < MIN_FREE_SPACE_BYTES:
        health['warning'] = f'Low space: {free / (1024**3):.1f} GB free'

      return health
    except Exception as e:
      return {'healthy': False, 'error': str(e)}

  # ========================================================================
  # Internal Helpers
  # ========================================================================

  def _detect_storage(self) -> Path | None:
    """Detect and return best available storage path."""
    with self._cache_lock:
      now = time.monotonic()

      # Return cached result if fresh
      if self._cached_root is not None and (now - self._last_check_time) < self._check_interval:
        return self._cached_root

      # Check SD card first
      for mount_point in SD_CARD_MOUNT_POINTS:
        if mount_point.is_mount() and mount_point.exists():
          self._cached_root = mount_point
          self._cached_is_sdcard = True
          self._last_check_time = now
          return mount_point

      # Fallback to internal storage
      if FALLBACK_STORAGE.exists():
        self._cached_root = FALLBACK_STORAGE
        self._cached_is_sdcard = False
        self._last_check_time = now
        return FALLBACK_STORAGE

      self._cached_root = None
      self._cached_is_sdcard = None
      self._last_check_time = now
      return None

  def _ensure_initialized(self) -> None:
    """Ensure storage is initialized."""
    if not self._initialized:
      self.initialize()


# ============================================================================
# Convenience Functions (Legacy Support)
# ============================================================================

_StorageManager = RK3588StorageManager


def get_storage_root() -> Path | None:
  """Get storage root path (convenience function)."""
  mgr = RK3588StorageManager()
  mgr.initialize()
  return mgr.get_storage_root()


def get_storage_manager() -> RK3588StorageManager:
  """Get storage manager instance (convenience function)."""
  mgr = RK3588StorageManager()
  mgr.initialize()
  return mgr


# Backward compatibility alias
RK3588Storage = RK3588StorageManager

__all__ = [
  'RK3588StorageManager',
  'RK3588Storage',
  'get_storage_root',
  'get_storage_manager',
  'SD_CARD_MOUNT_POINTS',
  'FALLBACK_STORAGE',
  'MIN_FREE_SPACE_BYTES',
]

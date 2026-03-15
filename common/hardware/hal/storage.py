"""
Storage HAL Interface

Provides hardware abstraction for storage operations including:
- SD card management
- Storage path resolution
- Storage capacity queries
- Write protection status
"""

from __future__ import annotations

from abc import abstractmethod
from pathlib import Path

from openpilot.common.hardware.hal.base import HALInterface


class StorageInterface(HALInterface):
  """Hardware abstraction layer for storage operations."""

  @abstractmethod
  def get_storage_root(self) -> Path | None:
    """Get the root storage path.

    Returns:
      Path to storage root (SD card or internal storage)
      None if storage not available
    """

  @abstractmethod
  def is_removable(self) -> bool:
    """Check if storage is removable (e.g., SD card).

    Returns:
      True if storage is removable, False for internal storage
    """

  @abstractmethod
  def get_total_space(self) -> int:
    """Get total storage space in bytes.

    Returns:
      Total space in bytes
    """

  @abstractmethod
  def get_free_space(self) -> int:
    """Get free storage space in bytes.

    Returns:
      Free space in bytes
    """

  @abstractmethod
  def is_write_protected(self) -> bool:
    """Check if storage is write protected.

    Returns:
      True if write protected, False otherwise
    """

  @abstractmethod
  def is_available(self) -> bool:
    """Check if storage is available and mounted.

    Returns:
      True if storage is available, False otherwise
    """

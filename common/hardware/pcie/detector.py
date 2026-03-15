"""
PCIe Accelerator Detection

This module auto-detects PCIe AI accelerators (AXCL, Hailo, etc.)
and provides a unified interface for using them.
"""

from __future__ import annotations

import os
import subprocess
from enum import Enum, auto


class AcceleratorType(Enum):
  """Types of PCIe accelerators."""
  NONE = auto()
  AXCL = auto()      # Axera AXCL PCIe accelerator
  HAILO = auto()     # Hailo-8 PCIe accelerator


class PCIeAcceleratorDetector:
  """Detects PCIe AI accelerators present in the system.

  Detection methods:
  1. PCI device ID scanning (lspci)
  2. Kernel module presence
  3. Device file existence

  Example:
      detector = PCIeAcceleratorDetector()
      accel_type = detector.detect()
      if accel_type == AcceleratorType.AXCL:
          print("AXCL accelerator detected")
  """

  # PCI vendor and device IDs
  PCI_IDS = {
    # Axera AX650/AX630 PCIe accelerator
    'axcl': {'vendor': '1eac', 'device': '0001'},
    # Hailo-8 PCIe accelerator
    'hailo': {'vendor': '1eac', 'device': '0002'},  # Example, verify actual ID
  }

  @classmethod
  def detect(cls) -> AcceleratorType:
    """Detect which PCIe accelerator is present.

    Returns:
      AcceleratorType enum value
    """
    # Check in priority order
    if cls._check_axcl():
      return AcceleratorType.AXCL

    if cls._check_hailo():
      return AcceleratorType.HAILO

    return AcceleratorType.NONE

  @classmethod
  def _check_axcl(cls) -> bool:
    """Check for AXCL accelerator.

    Checks:
    - /dev/axcl device file
    - PCI device presence
    - Kernel module
    """
    # Check device file
    if os.path.exists('/dev/axcl'):
      return True

    # Check PCI device
    if cls._check_pci_device('axcl'):
      return True

    # Check kernel module
    if cls._check_kernel_module('axcl_drv'):
      return True

    return False

  @classmethod
  def _check_hailo(cls) -> bool:
    """Check for Hailo accelerator.

    Checks:
    - /dev/hailo0 device file
    - PCI device presence
    - Kernel module
    """
    # Check device file
    if os.path.exists('/dev/hailo0'):
      return True

    # Check PCI device
    if cls._check_pci_device('hailo'):
      return True

    # Check kernel module
    if cls._check_kernel_module('hailo_pci'):
      return True

    return False

  @classmethod
  def _check_pci_device(cls, accel_type: str) -> bool:
    """Check PCI device presence using lspci.

    Args:
      accel_type: 'axcl' or 'hailo'

    Returns:
      True if device found
    """
    try:
      ids = cls.PCI_IDS.get(accel_type)
      if not ids:
        return False

      # Run lspci
      result = subprocess.run(
        ['lspci', '-n'],
        capture_output=True,
        text=True,
        timeout=5
      )

      if result.returncode != 0:
        return False

      # Look for vendor:device ID
      vendor_device = f"{ids['vendor']}:{ids['device']}"

      for line in result.stdout.split('\n'):
        if vendor_device in line.lower():
          return True

      return False
    except Exception:
      return False

  @classmethod
  def _check_kernel_module(cls, module_name: str) -> bool:
    """Check if kernel module is loaded.

    Args:
      module_name: Name of kernel module

    Returns:
      True if module is loaded
    """
    try:
      with open('/proc/modules') as f:
        for line in f:
          if line.startswith(module_name + ' '):
            return True
      return False
    except Exception:
      return False

  @classmethod
  def get_accelerator_info(cls) -> dict:
    """Get information about detected accelerator.

    Returns:
      Dictionary with accelerator information
    """
    accel_type = cls.detect()

    info = {
      'type': accel_type.name,
      'present': accel_type != AcceleratorType.NONE,
    }

    if accel_type == AcceleratorType.AXCL:
      info['name'] = 'Axera AXCL'
      info['tops'] = cls._get_axcl_tops()
    elif accel_type == AcceleratorType.HAILO:
      info['name'] = 'Hailo-8'
      info['tops'] = 26  # Hailo-8 is 26 TOPS

    return info

  @classmethod
  def _get_axcl_tops(cls) -> int:
    """Get AXCL TOPS based on detected variant.

    Returns:
      TOPS value (28, 36, or 64)
    """
    # Try to detect variant from PCI info
    try:
      result = subprocess.run(
        ['lspci', '-v', '-d', f"{cls.PCI_IDS['axcl']['vendor']}:{cls.PCI_IDS['axcl']['device']}"],
        capture_output=True,
        text=True,
        timeout=5
      )

      output = result.stdout.lower()

      # Check for variant indicators
      if 'ax650' in output or '64' in output:
        return 64
      elif 'ax630' in output or '36' in output:
        return 36
      elif 'ax620' in output or '28' in output:
        return 28
    except Exception:
      pass

    # Default to 28 TOPS (minimum)
    return 28


def get_pcie_accelerator_npu() -> NPUInterface | None:
  """Get NPU interface for PCIe accelerator if present.

  Returns:
    NPUInterface implementation for detected accelerator,
    or None if no PCIe accelerator present
  """

  detector = PCIeAcceleratorDetector()
  accel_type = detector.detect()

  if accel_type == AcceleratorType.AXCL:
    try:
      from openpilot.common.hardware.pcie.axcl.accelerator import AXCLAccelerator
      return AXCLAccelerator()
    except ImportError:
      return None

  elif accel_type == AcceleratorType.HAILO:
    try:
      from openpilot.common.hardware.pcie.hailo.accelerator import HailoAccelerator
      return HailoAccelerator()
    except ImportError:
      return None

  return None


__all__ = [
  'AcceleratorType',
  'PCIeAcceleratorDetector',
  'get_pcie_accelerator_npu',
]

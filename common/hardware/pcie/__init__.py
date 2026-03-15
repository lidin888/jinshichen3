"""
PCIe Accelerator Support Package

This package provides support for external PCIe AI accelerators:
- AXCL (Axera) - 28-64 TOPS
- Hailo-8 - 26 TOPS

All accelerators implement the same NPU HAL interface for
unified usage across platforms.
"""

from openpilot.common.hardware.pcie.detector import (
  AcceleratorType,
  PCIeAcceleratorDetector,
  get_pcie_accelerator_npu
)

__all__ = [
  'AcceleratorType',
  'PCIeAcceleratorDetector',
  'get_pcie_accelerator_npu',
]

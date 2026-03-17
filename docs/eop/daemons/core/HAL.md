# Design Document: RK3588 Hardware Abstraction Layer (HAL)

## 1. Objective
The EOP HAL provides a unified, platform-agnostic interface for the system to interact with the unique hardware components of the RK3588 and RK3588S2 SoCs. It abstracts complex SoC-level I/O into clean Python and C++ interfaces.

## 2. Technical Architecture

### 2.1 Unified Platform Target
*   **Family:** Supports RK3588, RK3588S, and RK3588S2.
*   **Registry:** Managed by `system/hardware/registry.py`.
*   **Detection:** Uses `/proc/device-tree/compatible` strings to auto-detect the board variant.

### 2.2 Subsystem Abstractions
1.  **Camera HAL (`common/hardware/rk3588/camera/`):** Unified V4L2 MPLANE driver with software AE and sensor-specific drivers (OX03C10, GC4653).
2.  **NPU HAL (`common/hardware/rk3588/npu.py`):** Routes inference to RKNN-Toolkit2 Lite or optional PCIe accelerators (AX650N/Hailo-8).
3.  **GPS HAL:**
    - **RK3588:** `common/hardware/rk3588/gps.py` - NEO-M8U via UART7 (GPIO4)
    - **RK3576:** `common/hardware/rk3576/gps.py` - ZED-F9P RTK via UART1 (GPIO0)
4.  **GPIO HAL (`common/hardware/rk3588/gpio.py`):** High-performance V1 Event API for hardware interrupts (IMU_INT).

### 2.3 CI/CD & Testing
*   **Mock Hardware:** Implements `MockRK3588Hardware` to allow full ADAS logic testing on developer PCs without physical RK3588 hardware.
*   **Bypass:** Activated via `CI=1` or `EOP_SKIP_HW_CHECK=1` environment variables.

## 3. File & Class Management
*   **Base Class:** `system/hardware/base.py` (`HardwareBase`).
*   **RK3588 Implementation:** `common/hardware/rk3588/hardware.py` (`RK3588Hardware`).
*   **Mock Implementation:** `common/hardware/rk3588/mock.py` (`MockRK3588Hardware`).

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Unified Platform | ✅ Done | Auto-detection for RK3588 variants. |
| Camera HAL | ✅ Done | V4L2 MPLANE + sensor drivers. |
| NPU HAL | ✅ Done | RKNN-Toolkit2 Lite integration. |
| GPS HAL (RK3588) | ✅ Done | NEO-M8U on UART7 (GPIO4). |
| GPS HAL (RK3576) | 🏗️ Design | ZED-F9P on UART1 (GPIO0) with RTK. |
| GPIO HAL | ✅ Done | High-performance V1 Event API. |
| Mock Hardware | ✅ Done | Support for `CI=1` and developer PCs. |
| Watchdog Sync | ✅ Done | Hardware-level reset integration. |

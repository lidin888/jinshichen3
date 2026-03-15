# Design Document: HARDWARED (Platform Service)

## 1. Objective
HardwareD manages the platform-specific lifecycle, thermal policy, and resource health for the RK3588 SoC. It ensures the hardware operates within safe physical limits while maintaining peak ADAS performance.

## 2. Technical Architecture

### 2.1 Thermal & Performance Policy
HardwareD implements a multi-tier thermal state machine (industrial grade):
1.  **Normal (< 85°C):** Maximum performance; NPU and CPU set to `performance` scaling governor.
2.  **Warning (85°C - 98°C):** Activate full fan speed; transition to `schedutil` governor.
3.  **Critical (98°C - 105°C):** Throttle big cores (A76); notify `GridD` to reduce model resolution.
4.  **Shutdown (> 105°C):** Force system offroad state to prevent SoC damage.

---

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Thermal Policy | ✅ Done | Multi-tier state machine (industrial bands). |
| Fan Control (PI) | ✅ Done | PWM-based proportional cooling. |
| Offroad Sync | ✅ Done | `EOPDeviceGoOffRoad` parameter support. |
| Watchdog Petting | ✅ Done | SoC-level reset protection. |
| Power Monitoring | ✅ Done | Vehicle battery protection. |
| GridD Notification | 🏗️ In Progress | Explicit throttling signal to GridD pending. |

### 2.2 Fan Control
*   **Method:** Hardware PWM via the HAL.
*   **Logic:** Proportional-Integral (PI) controller targeting a 65°C die temperature.

### 2.3 Offroad/Onroad Transitions
*   Handles the `EOPDeviceGoOffRoad` parameter to gracefully wind down I/O daemons when the vehicle is parked.
*   Triggers the hardware watchdog during onroad operation.

## 3. File & Class Management
*   **Daemon:** `system/hardware/hardwared.py`
*   **HAL Integration:** Uses the `HARDWARE` singleton (`RK3588Hardware`).

## 4. Safety Constraints
*   **Watchdog Heartbeat:** HardwareD is responsible for petting the hardware watchdog timer. If the manager hangs, HardwareD will stop petting, forcing an SoC-level reset.
*   **Power Recovery:** Monitors input voltage and ensures clean shutdowns if the vehicle battery falls below a safety threshold.

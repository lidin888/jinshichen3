# Design Document: MANAGER (Process Lifecycle)

## 1. Objective
MANAGER is the central orchestrator of the EOP system. It manages the lifecycle of all ADAS daemons, monitors system health via a software watchdog, and handles the transition between offroad and onroad states.

## 2. Technical Architecture

### 2.1 RK3588 Process Configuration
MANAGER utilizes a specialized `process_config.py` tailored for the LubanCat-5 hardware:
*   **Daemon Replacement:** Swaps legacy `camerad` for **V4L2D** and `pandad` for **SOCKETD**.
*   **EOP ADAS Stack:** Includes the high-compute vision pipeline (**GRIDD**, **PATHD**, **RECORDD**).
*   **Resource Grouping:** Groups processes by their CPU affinity (A76 big cores for vision, A55 little cores for I/O).

### 2.2 Startup & Shutdown
1.  **Pre-startup:** Checks for RK3588 hardware presence via the HAL.
2.  **Ordered Launch:** Starts I/O daemons (sensord, socketd) before the vision stack.
3.  **Graceful Exit:** Sends SIGINT to all managed processes and waits for hardware cleanup (e.g., closing V4L2 sessions).

## 3. File & Class Management
*   **Entry Point:** `system/manager/manager.py`
*   **Configuration:** `system/manager/process_config.py`

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| RK3588 Process Config | ✅ Done | `process_config.py` uses EOP daemons. |
| Daemon Replacement | ✅ Done | `v4l2d` (as `camerad`), `socketd`, `pigeond`. |
| ADAS Pipeline Launch | ✅ Done | `gridd`, `pathd`, `recordd` added to `procs`. |
| Resource Grouping | ❌ Pending | CPU affinity not yet in `process_config.py`. |
| Watchdog Heartbeat | ✅ Done | Critical daemon frequency monitoring. |
| Thermal Safety | ✅ Done | Interfaced with `HardwareD` via `deviceState`. |

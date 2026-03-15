# Design Document: SENSORD (Sensor Service)

## 1. Objective
SensorD provides unified access to the vehicle's inertial and environmental sensors. It manages high-frequency polling and hardware-triggered events for the IMU, Magnetometer, and SoC thermal zones.

## 2. Technical Architecture

### 2.1 Multi-Threaded Polling
SensorD utilizes a dedicated thread per physical sensor to maintain deterministic sampling rates:
*   **IMU (LSM6DS3):** Polled at **104Hz** for high-resolution motion tracking.
*   **Magnetometer (MMC5603NJ):** Polled at **50Hz** for absolute heading (with axis remapping for vertical mounting).
*   **Thermal (RK3588):** Polled at **2Hz** across multiple SoC zones (`soc`, `gpu`, `npu`).

### 2.2 Hardware Interrupts (Crash Detection)
Leverages the V1 GPIO Event API implemented in the HAL:
*   **Trigger:** LSM6DS3 INT1 pin → RK3588 GPIO0_D3.
*   **Logic:** Asynchronous hardware interrupt triggers an immediate "Crash Snap" in `RecordD`.

### 2.3 Efficiency
*   **Core Affinity:** Affinity-pinned to **A55 little cores** (4-7) to minimize power consumption and prevent interference with high-priority ADAS tasks on big cores.

## 3. File & Class Management
*   **Daemon:** `system/sensord/sensord.py`
*   **Class:** `SensorD`
*   **Drivers:** `system/sensord/sensors/` (Class-based sensor objects).

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| IMU (104Hz) | ✅ Done | `LSM6DS3` polling threads active. |
| Magnetometer | ✅ Done | `MMC5603NJ` 50Hz polling. |
| Thermal (2Hz) | ✅ Done | `RK3588_Temp` polling in `sensord`. |
| Crash Interrupt | ❌ Pending | GPIO-based V1 interrupt not yet in `sensord.py`. |
| Core Affinity | ✅ Done | `config_realtime_process(LITTLE_CORES)`. |

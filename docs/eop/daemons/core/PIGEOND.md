# Design Document: PIGEOND (GPS Service)

## 1. Objective
PigeonD is the specialized GNSS driver for the U-blox NEO-M8U module. It provides high-frequency, dead-reckoning-enhanced position data to the system, ensuring navigation persists in tunnels and urban canyons.

## 2. Technical Architecture

### 2.1 U-blox M8U Integration (UDR)
PigeonD utilizes the **Untethered Dead Reckoning (UDR)** features of the M8U:
*   **High-Rate Navigation (HNR):** Configures the module to output `NAV-HNR` messages at 10Hz, providing low-latency position and attitude data.
*   **Sensor Fusion:** Enables `ESF-STATUS` monitoring to track the health of the internal M8U IMU fusion engine.
*   **Time Sync:** Synchronizes vehicle time with GNSS time once a sub-microsecond fix is obtained.

### 2.2 Protocol Management
*   **Baud Rate:** Implements dynamic negotiation, starting at 9600 bps and switching to **115200 bps** for stable high-bandwidth data.
*   **A-GPS:** Injects **AssistNow** orbital data via BLE or WiFi to reduce Cold Start Time-To-First-Fix (TTFF) from minutes to seconds.
*   **Almanac Management:** Periodically saves the satellite almanac to persistent storage and restores it at boot.

## 3. File & Class Management
*   **Daemon:** `system/ubloxd/pigeond.py`
*   **Class:** `PigeonD`
*   **Interface:** `common/hardware/rk3588/gps.py` (Serial plumbing).

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| HNR (10Hz) | ✅ Done | High-rate navigation configured. |
| Sensor Fusion | ✅ Done | `ESF-STATUS` monitoring enabled. |
| Time Sync | ⚠️ Partial | A-GPS time injection; system time sync pending. |
| Baud Rate (115.2k) | ✅ Done | Dynamic negotiation implemented. |
| AssistNow | ✅ Done | Orbital data injection. |
| Almanac Management | ✅ Done | Periodic persistence and restoration. |
| Hardware Reset | ✅ Done | GPIO-based power and reset management. |

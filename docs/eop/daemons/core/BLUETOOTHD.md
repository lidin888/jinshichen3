# Design Document: BLUETOOTHD (Connectivity Service)

## 1. Objective
BluetoothD serves as the primary connectivity hub for EOP. It facilitates low-latency communication with mobile devices, enabling navigation integration, live telemetry, and ELM327 OBD2 emulation.

## 2. Technical Architecture

### 2.1 BLE GATT Implementation
Utilizes the BlueZ stack via D-Bus to export custom GATT services:
1.  **ELM327 Service (NUS):** Emulates a standard ELM327 interface over BLE, allowing external apps to read vehicle CAN data via standard OBD2 AT commands.
2.  **Telemetry Service:** Broadcasts real-time vehicle metrics (Speed, Steering, Alerts) at 2Hz for mobile dashboards.
3.  **Navigation Service:** Receives route and maneuver data from the EOP Mobile App (HERE/Mapbox) and forwards it to **NAVD**.

### 2.2 Data Pipeline
*   **Bridge:** `system/bluetoothd/services/` (Individual service logic).
*   **CAN Access:** Bridges the `EOPBluetoothCANInterface` (default: `can0`) to the BLE serial port.

## 3. File & Class Management
*   **Daemon:** `system/bluetoothd/bluetoothd.py`
*   **Class:** `BluetoothD`
*   **Manager:** `system/bluetoothd/ble_manager.py` (GATT/Advertising lifecycle).

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| BLE GATT App | ✅ Done | BlueZ D-Bus implementation. |
| ELM327 Service | ✅ Done | NUS/UART emulation with SocketCAN. |
| Telemetry Service | ✅ Done | 2Hz metrics broadcast. |
| Navigation Service | ❌ Pending | Not yet implemented in `bluetoothd.py`. |
| ISO-TP Support | ✅ Done | Reassembly of multi-frame ECU responses. |
| Secure Pairing | ❌ Pending | Currently open for testing. |
| In-Motion Lock | ❌ Pending | Safety restriction not yet active. |

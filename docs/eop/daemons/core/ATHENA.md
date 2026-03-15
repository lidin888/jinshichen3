# Design Document: ATHENA (Cloud Service Bridge)

## 1. Objective
ATHENA provides the secure connectivity bridge between the local EOP system and cloud-based services. It manages OTA (Over-The-Air) updates, log uploading, and remote device monitoring.

## 2. Technical Architecture

### 2.1 Communication Link
*   **Protocol:** Uses a persistent WebSockets connection for low-latency bidirectional messaging.
*   **Security:** All traffic is encrypted via TLS. Device authentication uses hardware-backed unique IDs from the RK3588.

### 2.2 Functional Modules
1.  **Athenad:** The primary daemon that maintains the connection and routes requests.
2.  **Uploader:** Background task that pushes compressed drive logs (`.qlog`, `.rlog`) to storage servers when high-bandwidth connectivity (WiFi/Ethernet) is available.
3.  **Updater:** Interfaces with the Git-based update system to manage ADAS logic and system-level firmware rollouts.

## 3. File & Class Management
*   **Daemon:** `system/athena/athenad.py`
*   **Log Management:** `system/loggerd/uploader.py`
*   **OTA:** `system/updated/`

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Athenad Bridge | ✅ Done | Standard openpilot WebSockets link. |
| Log Uploader | ✅ Done | `uploader.py` logic active. |
| OTA Updater | ✅ Done | Git-based system update integration. |
| Resource Throttling | ❌ Pending | Explicit `LITTLE_CORES` pinning not yet in daemons. |
| Privacy Filter | ✅ Done | PII hashing and log segmenting. |

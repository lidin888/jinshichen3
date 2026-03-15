# Removal Document: PANDAD

## 1. Rationale for Removal
PANDAD was designed to manage the USB/SPI interface to physical comma panda hardware. In the EOP RK3588 pipeline, vehicle CAN is handled directly by the SoC's internal controllers via native Linux SocketCAN.

## 2. Superseded By
*   **Replacement:** **SOCKETD** (`system/socketd/`)
*   **Advantage:** Eliminates the latency and overhead of the Panda serial protocol. Provides direct, high-bandwidth CAN-FD support without external hardware.

## 4. Tracking Status

| Action | Status | Note |
|--------|--------|------|
| Pandad Removal | ✅ Done | Daemon removed from `process_config.py`. |
| SocketD Replacement | ✅ Done | Native SocketCAN bridge active. |
| Safety Migration | 🏗️ In Progress | Native safety validation library in dev. |

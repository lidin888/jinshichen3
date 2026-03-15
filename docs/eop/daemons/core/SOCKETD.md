# Design Document: SocketD (CAN Bridge)

## 1. Objective
SocketD is a high-performance CAN bridge that replaces the legacy `pandad` daemon. It interfaces directly with the RK3588's internal CAN controllers via the Linux SocketCAN API, providing a low-latency link between the vehicle bus and cereal messaging.

## 2. Technical Architecture

### 2.1 Interface Management
*   **API:** Linux Character Device (V1) and SocketCAN.
*   **Channels:**
    *   `can0`: Primary vehicle bus (ECU communication).
    *   `can1`: Secondary bus (External Radar or specialized sensors).
*   **Protocol:** Supports standard CAN 2.0B and CAN-FD.

### 2.2 Messaging Bridge
*   **RX:** Reads raw CAN frames from the socket and publishes them to the `can` cereal service.
*   **TX:** Subscribes to the `sendcan` cereal service and writes frames to the appropriate physical socket.
*   **Performance:** Uses a dedicated thread for each CAN interface to prevent bus-to-bus blocking.

## 3. File, Class & Parameter Management
*   **Module:** `system/socketd/socketd.py`
*   **Class:** `SocketD`
*   **Parameters:**
    *   `EOPLonExtRadar`: Configures `can1` for external radar packet filtering.

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| SocketCAN Bridge | ✅ Done | `socketd.py` implementation. |
| Multi-Channel Support | ✅ Done | `can0`, `can1` support via HAL. |
| CAN 2.0B / FD | ✅ Done | Configurable FD support. |
| RX/TX Threads | ✅ Done | Dedicated recv/send loops. |
| Bus-Off Recovery | ✅ Done | Basic retry logic. |
| Hardware Filtering | ⚠️ Partial | Currently using "receive all" filter. |
| Real-time Priority | ❌ Pending | `SCHED_FIFO` not yet in daemon. |

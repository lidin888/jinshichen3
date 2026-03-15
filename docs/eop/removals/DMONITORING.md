# Removal Document: DMONITORING

## 1. Rationale for Removal
Internal Driver Monitoring (`dmonitoringd`) was designed for a 3-camera Qualcomm setup where one sensor is dedicated to the cabin. In the current EOP RK3588 implementation, all 4 CSI interfaces are utilized for forward-facing vision (Road, Wide, Stereo L/R).

## 2. Status
*   **Disabled:** The `dmonitoringd` process is not started by the manager.
*   **Logic:** Replaced by a persistent "Eyes on Road" safety invariant.
*   **Hardware Constraint:** Future re-integration will require an external USB-UVC cabin camera managed via the **HAL** and **V4L2D**.

## 4. Tracking Status

| Action | Status | Note |
|--------|--------|------|
| Dmonitoring Removal | ✅ Done | Daemon disabled in `process_config.py`. |
| Resource Offloading | ✅ Done | Core 0/1 fully allocated to vision. |
| UVC Integration | ❌ Pending | Support for external cabin camera planned. |

# Design Document: LOCATIOND (Localizer Service)

## 1. Objective
LOCATIOND is the core state estimation engine for EOP. It fuses data from the GNSS module (**PIGEOND**), the high-frequency IMU (**SENSORD**), and the vision model to provide a precise, real-time estimate of the vehicle's position, velocity, and orientation.

## 2. Technical Architecture

### 2.1 EKF Fusion
LOCATIOND implements an Extended Kalman Filter (EKF) optimized for the RK3588 pipeline:
*   **Primary GNSS:** Consumes fused UDR/HNR data from the NEO-M8U via the `ubloxRaw` and `gpsLocation` services.
*   **Inertial Data:** Integrates 104Hz IMU data from the board-level LSM6DS3.
*   **Vision Odometry:** Uses the vision model's predicted path and lead offsets to refine local positioning during GNSS degradation.

### 2.2 RK3588 Optimizations
*   **Core Affinity:** Runs on A76 big cores to ensure the math-heavy EKF update cycle completes within the 100Hz target.
*   **Zero-Copy Logic:** Directly interfaces with the internal messaging bus, minimizing latency between sensor arrival and state publication.

## 3. File & Class Management
*   **Logic:** `selfdrive/locationd/locationd.py`
*   **Models:** `selfdrive/locationd/models/` (Pose and Orientation KF implementations).

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| EKF Fusion | ✅ Done | Standard openpilot `locationd` integration. |
| GNSS Integration | ✅ Done | Uses `pigeond` UDR/HNR data. |
| IMU Integration | ✅ Done | Fuses 104Hz data from `sensord`. |
| Core Affinity | ✅ Done | Pinned to A76 big cores (0-3). |
| Predict Only Mode | ✅ Done | Graceful degradation on sensor loss. |

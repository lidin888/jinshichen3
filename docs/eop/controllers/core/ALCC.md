# Design Document: Always Lane Centering Control (ALCC)

> **Note:** ALCC is a **control mode/behavior**, not a daemon. The logic runs inside `controlsd` as part of the lateral control state machine, not as a separate process. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md#6-controllers-vs-daemons) for details.

> **Note:** ALCC is a **control feature**, not a daemon. The logic runs inside `controlsd` as part of the lateral control state machine. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md#6-controllers-vs-daemons) for the distinction between controllers and daemons.

> **Component Type:** Logic Module (inside `controlsd`)
>
> ALCC is a **control logic feature** that modifies how `controlsd` manages the lateral active state. It is NOT a standalone daemon or controller class. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) for component type definitions.

## 1. Objective
ALCC provides continuous lateral assistance independently of the main engagement state. It ensures the vehicle remains centered in the lane whenever the system is capable, reducing driver fatigue during manual longitudinal control.

## 2. Technical Architecture

### 2.1 State Decoupling
In stock openpilot, `latActive` is a slave to `selfdriveState.active`. ALCC promotes `latActive` to a first-class state determined by:
*   **Master Toggle:** `EOPLatALCC` (bool)
*   **Operational Switch:** `EOPALCCAllowAlways` (bool) - determines if ALCC runs when Cruise is NOT available.
*   **Inhibitors:** Physical faults, extreme curvatures, or user overrides.

### 2.2 Control Flow
1.  **Input Sampling:** `controlsd` polls `CarState` for user steering torque and `selfdriveState` for engagement status.
2.  **Safety Invariant Check:** Logic verifies calibration status, gear position (D/L only), and cabin safety (doors/seatbelts).
3.  **Arbitration:**
    *   If `engaged` -> Full control.
    *   If `not engaged` AND `ALCC enabled` -> Evaluate `soft_override`.
4.  **Output:** `CarControl.latActive` is set to `True` even if `CarControl.enabled` is `False`.

### 2.3 User Steering Override (Soft-Resume)
To prevent "fighting" the driver, ALCC implements a torque-based pause:
*   **Threshold:** `abs(steeringTorque) > 1.0` (Nm or internal unit depending on car).
*   **Action:** Temporarily set `latActive = False` and reset the lateral controller (`LaC.reset()`).
*   **Resumption:** Re-activates immediately when torque falls below threshold for > 200ms.

## 4. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Master Toggle | ✅ Done | `EOPLatALCC` param. |
| Operational Switch | ✅ Done | `EOPALCCAllowAlways` param. |
| Soft Override | ✅ Done | Torque-based pausing (1.0 Nm). |
| Standstill Hold | ✅ Done | `EOPALCCHoldAtStandstill` param. |
| controlsd Integration | ✅ Done | Lines 126-148 in controlsd.py |
| Visual Feedback | ✅ Done | UI wheel turns Blue (implemented in `ui`). |

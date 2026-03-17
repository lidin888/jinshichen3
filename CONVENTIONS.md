# EOP Project Conventions

This document defines the authoritative naming, architectural, and hardware standards for the EnhancedOpenPilot (EOP) project.

## 1. Daemon Architecture (The Class-D Pattern)
All Python-based system services MUST encapsulate their logic in a class-based structure.

*   **File Naming:** `snake_case.py` (e.g., `v4l2d.py`).
*   **Main Class:** `CamelCase` ending in a capital `D` (e.g., `V4L2D`, `SocketD`, `PigeonD`).
*   **Entry Point:** A `main()` function that instantiates the class and calls `.run()` or `.start()`.
*   **Lifecycle:** Classes must implement proper startup/shutdown methods to handle hardware cleanup.

## 2. Parameter & Extension Strategy
To ensure zero collisions with upstream `openpilot` and maintain professional modularity:

*   **The "EOP" Prefix:** 
    *   **REQUIRED** for: Any new key in `common/params_keys.h`, environment variables, custom cereal services, and UI components.
    *   **Examples:** `EOPDLONEnabled`, `EOPRecordSnap`, `EOPMapdEnabled`.
*   **Local Code:** Do NOT prefix internal local variables or private methods with `eop_` unless they are explicitly exported for external use.

## 3. Casing Standards
*   **Classes:** `UpperCamelCase` (e.g., `RK3588Hardware`).
*   **Variables/Functions:** `snake_case` (e.g., `compute_curvature_limit`).
*   **Constants:** `SCREAMING_SNAKE_CASE` (e.g., `MAX_LATERAL_JERK`).
*   **Files:** `snake_case.py` for source, `ALL_CAPS.md` for technical design documents in `docs/eop/`.

## 4. Hardware Standards (RK3588 Unity)
*   **Platform Unity:** Treat `RK3588` and `RK3588S2` as a single unified target. Avoid model-specific branching unless physically required (e.g., specific MIPI lane counts).
*   **I/O Efficiency:** Prioritize **V4L2 MPLANE** and **DMA-BUF** for high-bandwidth vision tasks.
*   **Resource Allocation:**
    *   Pollers/Low-priority: A55 little cores.
    *   ADAS/Vision: A76 big cores.
    *   Inference: Strictly partitioned NPU cores (0, 1, 2).

## 5. Documentation Standards
Every major component or behavior MUST have a corresponding design document in `docs/eop/system/` or `docs/eop/features/` named in `ALL_CAPS.md`.

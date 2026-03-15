# EnhancedOpenPilot (EOP) Project Context

Instructional context for Gemini CLI interactions within the `openpilot` (EOP branch) workspace.

## Project Overview
EnhancedOpenPilot (EOP) is a specialized fork of the open-source driver assistance system `openpilot`, specifically optimized for the **Rockchip RK3588 and RK3588S2** SoC family (targeting the **LubanCat-5 BTB** hardware). 

### Key Technologies
*   **Languages:** Python (daemons, ADAS logic), C++ (vision, messaging, performance-critical tasks).
*   **Hardware:** RK3588/RK3588S2 NPU (RKNN), GPU (Mali-G610), ISP (V4L2 Multi-Plane).
*   **Messaging:** `cereal` (Cap'n Proto) for IPC, `VisionIPC` for zero-copy frame passing.
*   **I/O:** Native SocketCAN (replaces Panda), U-blox UBX (PigeonD), V4L2 (Camera).

## Architecture & Daemons
The system uses a decentralized daemon architecture managed by `system/manager/manager.py`.

### Core EOP Daemons
*   **`V4L2D`** (`system/v4l2d/`): Handles multi-camera capture (Road, Wide, Stereo L/R) with dynamic sensor discovery and MPLANE/DMA-BUF support.
*   **`SocketD`** (`system/socketd/`): Bridges cereal CAN messages to native Linux SocketCAN interfaces.
*   **`PigeonD`** (`system/ubloxd/`): Specialized U-blox M8U driver for dead reckoning and high-rate GNSS.
*   **`SensorD`** (`system/sensord/`): Polls IMU and thermal sensors, affinity-pinned to A55 cores.
*   **`GridD`** (`selfdrive/gridd/`): Vision layer for stereo depth, segmentation, and occupancy grids.
*   **`PathD`** (`selfdrive/pathd/`): ADAS policy layer for collision avoidance and trajectory enhancement.

## Development Conventions
All code MUST strictly adhere to the standards defined in **[CONVENTIONS.md](./CONVENTIONS.md)**.

### 1. Naming & Styles (See CONVENTIONS.md)
*   **Daemon Pattern:** Every daemon must be a class named `[Name]D` (e.g., `V4L2D`, `PathD`) inside a `snake_case.py` file.
*   **Prefixing:** Use the `EOP` prefix for **Parameters** (`common/params_keys.h`), **Environment Variables**, and **Custom Services** to avoid upstream collisions.
*   **Casing:**
    *   `CamelCase` for Classes.
    *   `snake_case` for variables, functions, and filenames.
    *   `SCREAMING_SNAKE_CASE` for constants.

### 2. Hardware Unity
*   Treat `RK3588` and `RK3588S2` as a unified platform.
*   Use the `HARDWARE` registry (`system/hardware/`) for all hardware-specific abstractions.
*   Avoid model-specific branching unless physically required.

### 3. V4L2 & Vision Pipeline
*   Use **MPLANE** (Multi-Plane) API for camera capture.
*   Utilize **DMA-BUF** system heaps for zero-copy operations.
*   Cameras must be discovered dynamically by sensor name (`ox03c10`, `gc4653`) via sysfs.

## Building and Running

### Key Commands
*   **Build C++:** `scons -j$(nproc)`
*   **Run openpilot:** `./launch_openpilot.sh`
*   **Environment Setup:** `source launch_env.sh`
*   **Tests:** `pytest` (standard openpilot tests) or project-specific tests in `system/hardware/tests`.

## Important Directories
*   `common/hardware/rk3588/`: Platform-specific HAL and drivers.
*   `system/v4l2d/`: Camera management daemon.
*   `selfdrive/gridd/` & `selfdrive/pathd/`: EOP ADAS vision/policy layers.
*   `docs/eop/OVERVIEW.md`: Technical reference, competitive analysis, and strategic roadmap.
*   `docs/eop/hardware/RK3588_PINS.md`: Detailed RK3588 pin and bus mapping.
*   `docs/eop/system/`: Core infrastructure design documents (V4L2D, PIGEOND, etc.).
*   `docs/eop/features/`: Tiered ADAS feature design documents (Core vs Enhanced).
*   `docs/eop/removals/`: Rationale for removed/superseded Qualcomm-legacy code.
*   `AGENTS.md`: Technical conventions and guidelines for AI coding agents.

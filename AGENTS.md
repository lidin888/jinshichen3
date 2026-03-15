# EnhancedOpenPilot (EOP) - Agent Guide

## Project Overview

**EnhancedOpenPilot (EOP)** is an open-source driver assistance system specifically designed for the **RK3588 / RK3588S2** platform (LubanCat5 BTB). It combines OpenPilot's proven process model with Autoware-inspired planning and specialized I/O daemons.

**Key Design Principles:**
- **Single platform target:** RK3588 family only (no PC fallback)
- **Always-On ADAS:** Decoupled lateral control (ALCC) and dynamic safety guardrails (RED)
- **Hybrid Planning:** Turn speed control fused from Vision (VTSC) and Map (MTSC) data
- **Zero-Copy Pipeline:** Multi-Plane V4L2 capture with system-heap DMA-BUF
- **NPU Core Allocation:** Strict partitioning across 3 NPU cores (2 TOPS each = 6 TOPS total)

---

## Architecture Overview

### Core Pipeline

```
CAMERA CAPTURE (20Hz)
  v4l2d    → road + wide_road              → VisionIPC → modeld
  stereod  → stereo_left + stereo_right    → VisionIPC → gridd

GRIDD — vision layer (selfdrive/gridd/)
  gridd.py      SGBM stereo → XYZ point cloud           (A76)
  scene_seg.py  SceneSeg    → foreground mask            (NPU Core 1)
  pp_liteseg.py PPLiteSeg   → road mask                  (NPU Core 1)
  lazy_bev.py   lazy BEV    → gridObjects (20Hz)

PATHD — policy layer (selfdrive/pathd/)
  track.py      cluster BEV blobs → stable tracked IDs
  predict.py    constant-velocity → trajectory projection
  pathd.py      collision avoidance → enhancedTrajectory → controlsd

MAIN DRIVING MODEL (20Hz, NPU Core 0)
  modeld: road + wide_road → path prediction, lead detection, lanes

CONTROLSD — control loop (selfdrive/controls/)
  Lateral + longitudinal control at 100Hz
  Consumes enhancedTrajectory from pathd
```

### Daemons Reference

| Daemon | File | Role | Cores | Rate |
|--------|------|------|-------|------|
| `v4l2d` | `system/v4l2d/v4l2d.py` | Camera capture (dynamic discovery) | A55 | 20 Hz |
| `stereod` | `selfdrive/gridd/` | Stereo depth + SceneSeg + BEV | A76 | 20 Hz |
| `modeld` | `selfdrive/modeld/modeld.py` | Driving neural network | A76 + NPU 0 | 20 Hz |
| `pathd` | `selfdrive/pathd/pathd.py` | Track + predict + collision avoidance | A76 | 20 Hz |
| `controlsd` | `selfdrive/controls/controlsd.py` | Lateral + longitudinal control | A76 | 100 Hz |
| `sensord` | `system/sensord/sensord.py` | LSM6DS3 accel/gyro poll | A55 | 104/2 Hz |
| `socketd` | `system/socketd/socketd.py` | SocketCAN ↔ cereal bridge | A55 | always-on |
| `pigeond` | `system/ubloxd/pigeond.py` | U-blox NEO-M8U driver (HNR/ESF) | A55 | always-on |
| `hardwared` | `system/hardware/hardwared.py` | Thermal, power, fan management | A55 | 2 Hz |
| `bluetoothd` | `system/bluetoothd/bluetoothd.py` | BLE GATT (ELM327 + telemetry) | A55 | always-on |
| `recordd` | `selfdrive/recordd/recordd.py` | DVR ring-buffer recording | A76 | always-on |
| `manager` | `system/manager/manager.py` | Process lifecycle + watchdog | — | always-on |

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| **Build System** | SCons (SConstruct) + Python hatchling |
| **Python** | 3.11 - 3.13 (required) |
| **C/C++** | Clang (C11, C++17) |
| **UI Framework** | Qt5 |
| **Messaging** | Cap'n Proto (cereal) + msgq (shared memory) |
| **Package Manager** | uv (modern Python package manager) |
| **NPU Runtime** | RKNN (RK3588), optional AX650N/Hailo-8 PCIe |
| **CAN** | SocketCAN (Linux native) |
| **Logging** | zstandard-compressed logs |

---

## Build and Run Commands

```bash
# Full build (after git submodule update --init)
scons -j$(nproc)

# Minimal build (no tests, tools)
scons -j$(nproc) --minimal

# Build with sanitizers
scons -j$(nproc) --asan    # AddressSanitizer
scons -j$(nproc) --ubsan   # UndefinedBehaviorSanitizer

# Launch openpilot
bash launch_openpilot.sh

# Or manually:
cd system/manager && ./build.py && ./manager.py
```

---

## Testing Strategy

### Running Tests

```bash
# Run all tests
pytest

# Run with 8 parallel workers
pytest -n 8

# Run specific test file
pytest selfdrive/test/test_onroad.py

# Run tests marked for RK3588 only
pytest -m "rk3588"

# Skip slow tests
pytest -m "not slow"

# Run on actual hardware (tici marker)
pytest -m "tici"
```

### Test Configuration

- **Framework**: pytest with custom fixtures in `conftest.py`
- **Parallel Execution**: pytest-xdist with auto-dist grouping
- **Test Discovery**: `test_*.py` files in configured testpaths
- **Hardware Tests**: Marked with `@pytest.mark.tici`, skipped on PC
- **CI Environment**: Set `CI=1` to use `MockRK3588Hardware`

### Key Test Files

| Test | Purpose |
|------|---------|
| `selfdrive/test/test_onroad.py` | End-to-end on-road integration test |
| `common/tests/test_*.py` | Unit tests for common utilities |
| `system/*/tests/` | Per-module tests |

---

## Code Organization

```
openpilot/
├── common/           # Shared utilities (params, logging, transformations)
├── cereal/           # Cap'n Proto messaging definitions
├── msgq/             # Shared memory messaging queue
├── msgq_repo/        # msgq submodule
├── selfdrive/        # Core ADAS pipeline
│   ├── assets/       # UI assets
│   ├── car/          # Car-specific interfaces
│   ├── controls/     # controlsd, plannerd, radard
│   ├── gridd/        # Stereo vision + occupancy grid
│   ├── modeld/       # Driving neural network
│   ├── pathd/        # Path planning (track/predict/path)
│   ├── locationd/    # Calibration, localization
│   ├── monitoring/   # Driver monitoring
│   ├── selfdrived/   # Self-driving state machine
│   ├── ui/           # Qt-based UI
│   └── test/         # Integration tests
├── system/           # System services
│   ├── manager/      # Process manager
│   ├── hardware/     # Hardware abstraction (RK3588)
│   ├── v4l2d/        # Camera capture daemon
│   ├── socketd/      # SocketCAN bridge
│   ├── loggerd/      # Data logging
│   ├── sensord/      # IMU sensor polling
│   ├── ubloxd/       # GPS driver
│   └── updated/      # OTA update daemon
├── opendbc/          # CAN database definitions
├── opendbc_repo/     # opendbc submodule
├── panda/            # CAN/Power management firmware
├── tinygrad/         # ML framework
├── tinygrad_repo/    # tinygrad submodule
├── rednose/          # EKF library
├── third_party/      # External dependencies
└── tools/            # Development tools
    ├── cabana/       # CAN analyzer
    ├── replay/       # Log replay
    └── car_porting/  # Car porting tools
```

---

## Development Conventions

### 1. Daemon Architecture (Class-D Pattern)

All Python-based system services MUST use a class-based structure:

- **File Naming**: `snake_case.py` (e.g., `v4l2d.py`)
- **Main Class**: `CamelCase` ending in capital `D` (e.g., `V4L2D`, `SocketD`)
- **Entry Point**: `main()` function that instantiates the class and calls `.run()`
- **Lifecycle**: Implement proper startup/shutdown for hardware cleanup

Example:
```python
class V4L2D:
    def __init__(self): ...
    def run(self): ...
    def stop(self): ...

def main():
    d = V4L2D()
    d.run()
```

### 2. Parameter Naming (EOP Prefix)

All new parameters MUST use the `EOP` prefix to avoid collisions with upstream:

```cpp
{"EOPLatALCC", {PERSISTENT, BOOL, "1"}},
{"EOPDLonEnabled", {PERSISTENT, BOOL, "0"}},
{"EOPVTSCEnabled", {PERSISTENT, BOOL, "0"}},
```

Defined in: `common/params_keys.h`

### 3. Casing Standards

| Type | Convention | Example |
|------|------------|---------|
| Classes | UpperCamelCase | `RK3588Hardware` |
| Functions/Variables | snake_case | `compute_curvature` |
| Constants | SCREAMING_SNAKE_CASE | `MAX_LATERAL_JERK` |
| Files | snake_case.py | `v4l2d.py` |
| Docs | ALL_CAPS.md | `ARCHITECTURE.md` |

### 4. Import Rules

Banned imports (enforced by ruff):
- `selfdrive.*` → Use `openpilot.selfdrive.*`
- `common.*` → Use `openpilot.common.*`
- `unittest` → Use `pytest`
- `time.time` → Use `time.monotonic`

---

## Hardware Abstraction

### Platform Registry

Located in: `system/hardware/registry.py`

Only RK3588 platforms are supported. Mock hardware is used for CI/testing:

```python
from openpilot.system.hardware.registry import PlatformRegistry

# Auto-detect platform
hardware = PlatformRegistry.create()

# Force mock (for testing)
CI=1 pytest ...  # Uses MockRK3588Hardware
```

### HAL (Hardware Abstraction Layer)

Base class: `system/hardware/base.py`

Capabilities are queried via `HardwareCapability` enum:
- `NPU`, `GPU`, `GPIO`, `CAN`, `I2C`, `UART`
- `CAMERA_MIPI`, `V4L2`, `RGA`
- `GPS`, `WIFI`, `BLUETOOTH`

PCIe accelerators (optional) are auto-detected:
- AX650N (72 TOPS)
- Hailo-8 (26 TOPS)

---

## EOP Features & Parameters

### Core Vision Features (always available)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `EOPLatALCC` | 1 | Always-On Lateral Centering Control |
| `EOPDLatMode` | Auto | Dynamic Lateral strategy (Auto/Laneful/Laneless) |
| `EOPDLonEnabled` | 0 | Dynamic Longitudinal profile |
| `EOPDLonMode` | Chill | DLon personality (Chill/Standard/Aggressive) |
| `EOPSOCControllerEnabled` | 1 | Safety Override for Cut-ins |
| `EOPRedControllerEnabled` | 1 | Road Edge Detection guardrail |
| `EOPVTSCEnabled` | 0 | Vision Turn Speed Control (0-250m) |

### Enhanced Vision Features (stereo pipeline)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `EOPStereoEnabled` | 1 | Enable stereo vision pipeline |
| `EOPGridEnabled` | 1 | BEV occupancy grid |
| `EOPGroundEnabled` | 1 | Stereo ground estimation |
| `EOPTrackEnabled` | 1 | Object tracking |
| `EOPPredictEnabled` | 1 | Trajectory prediction |

### Navigation Features

| Parameter | Default | Description |
|-----------|---------|-------------|
| `EOPMapdEnabled` | 0 | Background OSM curve provider |
| `EOPNavEnabled` | 0 | Mobile App Navigation bridge |
| `EOPMTSCEnabled` | 0 | Map Turn Speed Control (250-500m) |

### DVR/Recording

| Parameter | Default | Description |
|-----------|---------|-------------|
| `EOPRecordEnabled` | 1 | DVR recording on/off |
| `EOPRecordDurationMin` | 5 | Ring buffer depth (minutes) |
| `EOPRecordSnapOnCrash` | 1 | Auto-snapshot on crash |

---

## Security Considerations

1. **Parameter Safety**: All EOP parameters are `PERSISTENT` and validated on write
2. **CAN Safety**: SocketD implements the same safety model as pandad
3. **Process Isolation**: Each daemon runs in its own process with minimal privileges
4. **Data Logging**: Logs are opt-in; driver camera is opt-in; no microphone on EOP hardware
5. **Code Signing**: Release builds are signed; development builds show "Unofficial" warning

---

## Quick Reference

| Task | Command |
|------|---------|
| Build | `scons -j$(nproc)` |
| Launch | `bash launch_openpilot.sh` |
| Run tests | `pytest` or `pytest -n 8` |
| Run on hardware | `pytest -m "rk3588"` |
| Mock HW (CI) | `CI=1 pytest ...` |
| Code linting | `ruff check .` |
| Type checking | `mypy` |
| Spell check | `codespell` |
| Calibrate stereo | `python tools/factory_calibration/calibrate_stereo.py` |

---

## Documentation

- Architecture: `docs/eop/OVERVIEW.md`
- System docs: `docs/eop/system/*.md`
- Feature docs: `docs/eop/features/*.md`
- Car porting: `docs/CARS.md`
- Contributing: `docs/CONTRIBUTING.md`

*This guide is for AI coding agents. For human contributors, see `docs/CONTRIBUTING.md`.*

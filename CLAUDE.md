# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

EnhancedOpenPilot (EOP) is a fork of openpilot targeting the RK3588 platform (LubanCat5 BTB). It replaces comma hardware with Rockchip-based solutions using V4L2, SocketCAN, and RKNN NPU inference.

**Branch:** `EOP10` (production branch, RK3588 only)

## Build & Run Commands

```bash
# Build (uses half of CPU cores by default)
scons -j$(nproc)

# Build options
scons --asan           # Address sanitizer
scons --ubsan          # Undefined behavior sanitizer
scons --minimal        # Minimal build (no tests/tools)

# Launch
bash launch_openpilot.sh

# Stereo calibration (required before first use)
python tools/factory_calibration/calibrate_stereo.py
```

## Testing

```bash
# Run all tests (parallel by default with -n auto)
pytest

# Run single test file
pytest selfdrive/controls/tests/test_controlsd.py

# Run single test
pytest selfdrive/controls/tests/test_controlsd.py::TestControls::test_startup

# Run tests matching pattern
pytest -k "test_lane"

# Skip slow tests
pytest -m "not slow"

# Run RK3588-specific tests only
pytest -m "rk3588"
```

## Linting

```bash
# Ruff (primary linter)
ruff check .
ruff check --fix .    # Auto-fix

# Type checking
mypy .

# Spell check
codespell
```

## Architecture

### Process Model

Processes are managed by `system/manager/process_config.py`. Three types:
- `PythonProcess`: Python daemons
- `NativeProcess`: C++ executables
- `DaemonProcess`: Background services

### Messaging

Uses **cereal** (Cap'n Proto) for IPC:
- Message definitions: `cereal/log.capnp`, `cereal/car.capnp`
- EOP-specific messages: `stereoGround`, `gridObjects`, `enhancedTrajectory`
- Vision transport: VisionIPC (shared memory)

### Daemon Pattern (Class-D)

All Python daemons follow this pattern:
- File: `*d.py` (e.g., `pathd.py`)
- Class: `*D` (e.g., `PathD`)
- Must have `run()` loop with `Ratekeeper`
- Registered in `system/manager/process_config.py`

### Key Daemons

| Daemon | Path | Role | Rate |
|--------|------|------|------|
| `v4l2d` | `system/v4l2d/` | Camera capture (registered as `camerad`) | 20 Hz |
| `modeld` | `selfdrive/modeld/` | Driving neural network | 20 Hz |
| `gridd` | `selfdrive/gridd/` | Stereo depth + occupancy grid | 20 Hz |
| `pathd` | `selfdrive/pathd/` | Trajectory planning | 20 Hz |
| `controlsd` | `selfdrive/controls/` | Lateral/longitudinal control | 100 Hz |
| `socketd` | `system/socketd/` | SocketCAN bridge | always |
| `mapd` | `system/mapd/` | OSM map data provider | 1 Hz |

### Controllers vs Daemons

**Controllers** run inside `controlsd` or `plannerd`, not as separate processes:
- Located in `selfdrive/controls/lib/`
- Files: `vtsc.py`, `dlat.py`, `dlon.py`, `tja.py`
- Classes: `VTSC`, `DLAT`, `DLON`

### NPU Core Allocation (RK3588)

| Core | Model | Camera |
|------|-------|--------|
| 0 | driving_vision (modeld) | road |
| 1 | SceneSeg + PP-LiteSeg | stereo_left |
| 2 | Policy + YOLO | road + stereo_right |

## EOP Naming Conventions

### Parameters
All EOP parameters use `EOP` prefix: `EOPVTSCEnabled`, `EOPDLATMode`, `EOPLCAEnabled`

### Files
- Daemons: `*d.py` in `*d/` directory
- Controllers: `<feature>.py` in `selfdrive/controls/lib/`
- Design docs: `docs/eop/` with `ALL_CAPS.md` naming

### Imports
Use fully-qualified imports:
```python
from openpilot.selfdrive.controls.lib.vtsc import VTSC  # correct
from selfdrive.controls.lib.vtsc import VTSC  # incorrect - ruff error
```

## Key Files

| Purpose | Path |
|---------|------|
| Process config | `system/manager/process_config.py` |
| Car interface | `selfdrive/car/` |
| Control loop | `selfdrive/controls/controlsd.py` |
| Longitudinal planner | `selfdrive/controls/plannerd.py` |
| Model inference | `selfdrive/modeld/modeld.py` |
| Message definitions | `cereal/log.capnp` |
| Hardware abstraction | `common/hardware/rk3588/` |
| EOP design docs | `docs/eop/` |

## Hardware Target

**LubanCat5 BTB (RK3588)**
- CPU: 4×A76 (big) + 4×A55 (little)
- NPU: 3 cores × 2 TOPS = 6 TOPS
- Cameras: road, wide_road, stereo_left, stereo_right (4× CSI)
- CAN: can0, can1 (SocketCAN)
- Optional PCIe: AX650N (72 TOPS) or Hailo-8 (26 TOPS)

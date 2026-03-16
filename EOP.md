# EnhancedOpenPilot (EOP) Project Agenda

This document serves as the primary directory for all project-specific technical designs and architectural decisions.

## 1. Core Daemons (`docs/eop/daemons/core/`)
Foundational daemons and services optimized for the RK3588 platform.

*   [V4L2D.md](./docs/eop/daemons/core/V4L2D.md) - Unified Camera Service (MPLANE/DMA-BUF)
*   [TRIPD.md](./docs/eop/daemons/core/TRIPD.md) - Trip Statistics Tracking (sunnypilot-style)
*   [SOCKETD.md](./docs/eop/daemons/core/SOCKETD.md) - High-Performance CAN Bridge (SocketCAN)
*   [PIGEOND.md](./docs/eop/daemons/core/PIGEOND.md) - U-blox NEO-M8U GPS/UDR Driver
*   [SENSORD.md](./docs/eop/daemons/core/SENSORD.md) - IMU/Magn/Thermal Monitoring & Crash Interrupts
*   [MODELD.md](./docs/eop/daemons/core/MODELD.md) - NPU Inference Engine & Scheduling
*   [MANAGER.md](./docs/eop/daemons/core/MANAGER.md) - Process Lifecycle & Watchdog
*   [LOGGERD.md](./docs/eop/daemons/core/LOGGERD.md) - Hardware-Accelerated Logging (RKMPP)
*   [BLUETOOTHD.md](./docs/eop/daemons/core/BLUETOOTHD.md) - BLE Hub & ELM327 Bridge
*   [BLUETOOTH_CONNECTION.md](./docs/eop/daemons/core/BLUETOOTH_CONNECTION.md) - Bluetooth Pairing GUI (WiFi-Style)
*   [NAVD.md](./docs/eop/daemons/core/NAVD.md) - Navigation Interface (Mobile App Link)
*   [MAPD.md](./docs/eop/daemons/core/MAPD.md) - Map Geometry Provider (OSM)
*   [HAL.md](./docs/eop/daemons/core/HAL.md) - Unified RK3588 Hardware Abstraction

## 2. ADAS Features
Intelligent behaviors split by vision hardware requirements.

### Core Controllers (`docs/eop/controllers/core/`)
*   [ALCC.md](./docs/eop/controllers/core/ALCC.md) - Always Lane Centering Control
*   [DLAT.md](./docs/eop/controllers/core/DLAT.md) - Dynamic Lateral Profile (Laneful/Laneless)
*   [DLON.md](./docs/eop/controllers/core/DLON.md) - Dynamic Longitudinal Profile (Chill/Experimental)
*   [LCA.md](./docs/eop/controllers/core/LCA.md) - Lane Change Assist
*   [MSLC.md](./docs/eop/controllers/core/MSLC.md) - Map Speed Limit Control
*   [MTSC.md](./docs/eop/controllers/core/MTSC.md) - Map Turn Speed Control
*   [RED.md](./docs/eop/controllers/core/RED.md) - Road Edge Detection (Vision Guardrail)
*   [SOC.md](./docs/eop/controllers/core/SOC.md) - Smart Offset Controller (Truck Nudge)
*   [TJA.md](./docs/eop/controllers/core/TJA.md) - Traffic Jam Assist Ramp
*   [VTSC.md](./docs/eop/controllers/core/VTSC.md) - Vision Turn Speed Control

### Enhanced Controllers (`docs/eop/controllers/enhanced/`)
*   [AEB.md](./docs/eop/controllers/enhanced/AEB.md) - Automatic Emergency Braking
*   [ELAT.md](./docs/eop/controllers/enhanced/ELAT.md) - Enhanced Lateral Controller
*   [ELON.md](./docs/eop/controllers/enhanced/ELON.md) - Enhanced Longitudinal Controller
*   [RCD.md](./docs/eop/controllers/enhanced/RCD.md) - Road Condition Detection

### Enhanced Daemons (`docs/eop/daemons/enhanced/`)
*   [STEREOD.md](./docs/eop/daemons/enhanced/STEREOD.md) - Stereo Management & Calibration
*   [GRIDD.md](./docs/eop/daemons/enhanced/GRIDD.md) - Perception Layer (Depth/BEV Grid)
*   [PATHD.md](./docs/eop/daemons/enhanced/PATHD.md) - Policy & Spatial Fusion
*   [RECORDD.md](./docs/eop/daemons/enhanced/RECORDD.md) - 2K Stereo DVR Recording

### UI (`docs/eop/ui/`)
*   [UI.md](./docs/eop/ui/UI.md) - EOP Panel Interface

## 3. Project Documentation
*   [IMPLEMENTATION_TRACKING.md](./docs/eop/IMPLEMENTATION_TRACKING.md) - **Current Implementation Status**
*   [NEXT_ACTIONS.md](./docs/eop/NEXT_ACTIONS.md) - Implementation Priority Guide
*   [DESIGN_STATUS.md](./docs/eop/DESIGN_STATUS.md) - Component Status Matrix
*   [STRATEGY.md](./docs/eop/STRATEGY.md) - Competitive Analysis & Roadmap
*   [OVERVIEW.md](./docs/eop/OVERVIEW.md) - Technical Pipeline Reference
*   [EOP_DESIGN_CROSS_CHECK.md](./docs/eop/EOP_DESIGN_CROSS_CHECK.md) - Reference Fork Analysis

## 4. Hardware & Platform
*   [RK3588_PINS.md](./docs/eop/hardware/RK3588_PINS.md) - LubanCat-5 Interface Mapping
*   [DSI_DISPLAY.md](./docs/eop/hardware/DSI_DISPLAY.md) - 7-inch MIPI DSI LCD Support
*   [UI_SCALING_7INCH.md](./docs/eop/hardware/UI_SCALING_7INCH.md) - UI Adaptation for 7-inch Display
*   [DUAL_DISPLAY.md](./docs/eop/hardware/DUAL_DISPLAY.md) - Dual Display (DSI + HDMI Debug)
*   [RESOURCE_ANALYSIS.md](./docs/eop/hardware/RESOURCE_ANALYSIS.md) - NPU/CPU Resource Allocation
*   [RK3576_PLATFORM.md](./docs/eop/hardware/RK3576_PLATFORM.md) - Premium 5-Camera + 16mm Telephoto Platform
*   [NAMING_CONVENTIONS.md](./docs/eop/NAMING_CONVENTIONS.md) - Coding Standards

## 5. Architectural Removals (`docs/eop/removals/`)
*   [PANDAD.md](./docs/eop/removals/PANDAD.md) - Shift to SocketCAN
*   [CAMERAD.md](./docs/eop/removals/CAMERAD.md) - Shift to V4L2D
*   [DMONITORING.md](./docs/eop/removals/DMONITORING.md) - Hardware constraints
*   [PRIME_REMOVAL.md](./docs/eop/removals/PRIME_REMOVAL.md) - Comma Prime Independence
*   [FIREHOSE_REMOVAL.md](./docs/eop/removals/FIREHOSE_REMOVAL.md) - Data Upload Independence
*   [COMMA_SERVER_REMOVAL.md](./docs/eop/removals/COMMA_SERVER_REMOVAL.md) - Complete Cloud Infrastructure Removal

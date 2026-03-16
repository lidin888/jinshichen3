# RK3576 vs RK3588 Implementation Check

## Executive Summary

| Aspect | RK3588 (Base) | RK3576 (Premium) | Status |
|--------|---------------|------------------|--------|
| **SoC** | RK3588/RK3588S | RK3576 | ✅ Different |
| **CPU** | 4×A76 + 4×A55 | 4×A72 + 4×A55 | ✅ Different |
| **GPU** | Mali-G610 | Mali-G52 | ⚠️ Need update |
| **NPU** | 6 TOPS (3 cores) | 6 TOPS (3 cores) | ✅ Same |
| **Cameras** | 4 (Road, Wide, 2×Stereo) | **5** (+Telephoto) | ⚠️ Need update |
| **Stereo Baseline** | 80mm | **160mm** | ✅ Correct |
| **Display** | 7" 1024×600 | **9.3" 1600×600** | ⚠️ Need update |
| **PCIe** | Yes (RK3588), No (RK3588S) | **Yes** | ✅ Different |

## Critical Issues Found

### 1. Hardware Registration ❌
**Issue:** RK3576 is NOT registered in `system/hardware/registry.py`
```python
# Current registry only supports RK3588
PlatformRegistry.register('rk3588', RK3588Hardware, ['rk3588s', 'rk3588s2'])
# MISSING: RK3576 registration
```

**Fix Required:**
```python
from openpilot.common.hardware.rk3576.hardware import RK3576Hardware
PlatformRegistry.register('rk3576', RK3576Hardware, ['rk3576-premium'])
```

### 2. GPU Difference ⚠️
**Issue:** RK3576 uses Mali-G52, not Mali-G610
```python
# RK3588
gpu_paths = [Path('/sys/class/devfreq/fb000000.gpu'), Path('/dev/mali0')]

# RK3576 should use different GPU path
# Mali-G52 has different device path
```

### 3. Camera Configuration ⚠️
**Issue:** RK3576 has 5th camera (telephoto) not in RK3588

| Camera | RK3588 | RK3576 |
|--------|--------|--------|
| Road | ✅ /dev/video0 | ✅ /dev/video0 |
| Wide | ✅ /dev/video1 | ✅ /dev/video1 |
| Stereo Left | ✅ /dev/video22 | ✅ /dev/video22 |
| Stereo Right | ✅ /dev/video31 | ✅ /dev/video31 |
| **Telephoto** | ❌ N/A | **⚠️ /dev/video4** |

### 4. Stereo Baseline ⚠️
**Issue:** RK3576 has 160mm vs RK3588 80mm
```python
# RK3588
baseline_mm = 80  # GC4653 sensors

# RK3576
baseline_mm = 160  # GC4653 sensors, wider for better depth
```

### 5. CPU Core Types ⚠️
**Issue:** RK3576 uses A72, RK3588 uses A76
```python
# RK3588
'A76 big cores'  # High performance

# RK3576
'A72 big cores'  # Different architecture
```

## Detailed Comparison

### Device Tree Detection

```python
# RK3588 detection
if 'rk3588' in compatible.lower():
    return 'RK3588-XXX'

# RK3576 detection (MISSING)
if 'rk3576' in compatible.lower():
    return 'RK3576-XXX'
```

### Thermal Zones

| Zone | RK3588 | RK3576 |
|------|--------|--------|
| CPU | soc-thermal | ⚠️ Different path |
| GPU | gpu-thermal | ⚠️ Different (Mali-G52) |
| NPU | npu-thermal | ✅ Same |
| PMIC | rk806-thermal | ⚠️ May differ |

### Power Management Paths

```python
# RK3588
GPU_GOV_PATH = "/sys/class/devfreq/fb000000.gpu/governor"  # Mali-G610
NPU_GOV_PATH = "/sys/class/devfreq/fdab0000.npu/governor"

# RK3576 - Mali-G52 has different base address
GPU_GOV_PATH = "/sys/class/devfreq/ffc30000.gpu/governor"  # Mali-G52
NPU_GOV_PATH = "/sys/class/devfreq/fdab0000.npu/governor"  # Same NPU
```

### Camera Sensors

| Platform | Road | Wide | Stereo | Telephoto |
|----------|------|------|--------|-----------|
| RK3588 | OX03C10 | OX03C10 | GC4653 | N/A |
| RK3576 | OX03C10 | OX03C10 | **GC4653** | **OX03C10** |

**Key Difference:** RK3576 uses OX03C10 for Road/Wide/Telephoto, GC4653 for Stereo (same as RK3588)

## Required Fixes

### 1. Update `system/hardware/registry.py`
```python
def _auto_register() -> None:
    """Auto-register RK3588 and RK3576 platforms."""
    # RK3588 variants
    from openpilot.common.hardware.rk3588.hardware import RK3588Hardware
    PlatformRegistry.register('rk3588', RK3588Hardware, 
                              ['rk3588s', 'rk3588s2', 'lubancat5'])
    
    # RK3576 variants (NEW)
    from openpilot.common.hardware.rk3576.hardware import RK3576Hardware
    PlatformRegistry.register('rk3576', RK3576Hardware, 
                              ['rk3576-premium', 'pro-rk3576x'])
```

### 2. Fix RK3576 Hardware Paths
```python
class RK3576Hardware(HardwareBase):
    """RK3576 hardware platform"""
    
    # RK3576 uses Mali-G52 (different from RK3588's Mali-G610)
    GPU_GOV_PATH = "/sys/class/devfreq/ffc30000.gpu/governor"
    GPU_FREQ_PATH = "/sys/class/devfreq/ffc30000.gpu/userspace/set_freq"
    
    # NPU is same as RK3588
    NPU_GOV_PATH = "/sys/class/devfreq/fdab0000.npu/governor"
    NPU_FREQ_PATH = "/sys/class/devfreq/fdab0000.npu/userspace/set_freq"
```

### 3. Add Telephoto Camera
```python
self._camera_defaults: list[dict[str, str]] = [
    # ... existing 4 cameras ...
    {
        "msg": "telephotoCameraState",
        "stream": "telephoto",
        "device": os.getenv("RK3576_TELE_CAM", "/dev/video4"),
        "id": "telephoto_camera",
        "sensor": os.getenv("RK3576_TELE_SENSOR", "OX03C10"),
        "mipi_lanes": 4,
        "lens_focal_mm": 16.0,  # Telephoto lens
        "width": 1920,
        "height": 1280,
        "fps": 30,
    },
]
```

### 4. Fix Stereo Baseline
```python
# RK3576 uses 160mm baseline (vs 80mm on RK3588)
{
    "baseline_mm": float(os.getenv("RK3576_STEREO_BASELINE_MM", "160")),
}
```

## Testing Checklist

- [ ] RK3576 detection via device tree
- [ ] GPU path validation (Mali-G52)
- [ ] 5-camera initialization
- [ ] Telephoto camera streaming
- [ ] 160mm stereo depth calculation
- [ ] 9.3" display resolution
- [ ] Thermal zone reading
- [ ] NPU 3-core scheduling

## File Locations

| Component | RK3588 | RK3576 |
|-----------|--------|--------|
| Hardware Class | `system/hardware/rk3588/hardware.py` | `common/hardware/rk3576/hardware.py` ⚠️ |
| Config | `common/hardware/rk3588/config.py` | `common/hardware/rk3576/config.py` ✅ |
| Registry | `system/hardware/registry.py` | ❌ Not integrated |

## Action Items

1. **Move RK3576 to `system/hardware/rk3576/`** (following RK3588 pattern)
2. **Integrate into registry.py** (add detection and registration)
3. **Fix GPU paths** (Mali-G52 vs Mali-G610)
4. **Add telephoto camera** (5th camera support)
5. **Update stereo baseline** (160mm)
6. **Add CPU A72 detection** (vs A76)

# RK3576 Implementation vs RongPin SDK - Dual Support Strategy

> **Date:** 2026-03-16  
> **Purpose:** Compare and align RK3576 HAL with both RongPin SDK AND standard Ubuntu methods  
> **Strategy:** Support vendor interfaces for compatibility, prefer standard Linux methods

---

## 1. Philosophy: Vendor vs Standard Linux

### The Dilemma
| Approach | Pros | Cons |
|----------|------|------|
| **RongPin SDK** (`/proc/rp_*`) | Factory-tested, optimized for hardware | Non-standard, vendor-specific |
| **Standard Linux** (`/sys/class/*`) | Portable, Ubuntu-compatible, well-documented | May need driver configuration |

### EOP Decision: **Dual Support with Auto-Detection**
```python
def set_fan_power(self, percentage: float) -> bool:
    # Try vendor interface first (if available)
    if self._rp_fan_available():
        return self._set_fan_rongpin(percentage)
    
    # Fall back to standard Linux PWM
    return self._set_fan_pwm_standard(percentage)
```

---

## 2. GPIO: `/proc/rp_gpio/` vs `/sys/class/gpio/`

### The Issue
RongPin uses custom `/proc/rp_gpio/` but **standard Ubuntu uses `/sys/class/gpio/`**.

### Root Cause
RongPin provides a custom GPIO driver that pre-exports pins. This is NOT standard Linux GPIO sysfs.

### Solution: Dual Support
```python
class RK3576GPIO:
    """RK3576 GPIO with dual interface support.
    
    Priority:
    1. Standard Linux sysfs (/sys/class/gpio/) - preferred for Ubuntu
    2. RongPin interface (/proc/rp_gpio/) - fallback for vendor images
    """
    
    def __init__(self):
        self._standard_gpio = Path('/sys/class/gpio')
        self._rp_gpio = Path('/proc/rp_gpio')
        
        # Detect which interface is available
        self._use_standard = self._standard_gpio.exists()
        self._use_rongpin = self._rp_gpio.exists()
    
    def list_pins(self) -> list[str]:
        """List available GPIO pins."""
        if self._use_standard:
            # Standard Linux: gpioN directories
            return [d.name for d in self._standard_gpio.glob('gpio*') if d.is_dir()]
        elif self._use_rongpin:
            # RongPin: files in /proc/rp_gpio/
            return [f.name for f in self._rp_gpio.iterdir() if f.is_file()]
        return []
    
    def set_value(self, pin: str, value: int) -> bool:
        """Set GPIO value - works with both interfaces."""
        try:
            if self._use_standard:
                pin_path = self._standard_gpio / f'gpio{pin}' / 'value'
            else:
                pin_path = self._rp_gpio / pin
            
            pin_path.write_text(str(value))
            return True
        except Exception as e:
            cloudlog.error(f"GPIO write failed: {e}")
            return False
```

### Recommendation
**Prefer standard `/sys/class/gpio/`** - it's the Linux-standard and works on Ubuntu without vendor modifications.

---

## 3. Fan Control: `/proc/rp_fan/` vs PWM sysfs

### The Issue
RongPin uses thermal-based `/proc/rp_fan/` but **standard Linux uses `/sys/class/pwm/`** or `/sys/class/thermal/`.

### Solution: Triple Support
```python
def set_fan_power(self, percentage: float) -> bool:
    """Set fan power with multiple fallback strategies.
    
    Priority:
    1. Standard PWM (/sys/class/pwm/) - best for Ubuntu
    2. Standard thermal cooling_device - Linux standard
    3. RongPin thermal (/proc/rp_fan/) - vendor-specific
    """
    # Try standard PWM first
    if self._pwm_available():
        return self._set_fan_pwm(percentage)
    
    # Try standard thermal cooling
    if self._thermal_cooling_available():
        return self._set_fan_thermal(percentage)
    
    # Fall back to RongPin interface
    if self._rp_fan_available():
        return self._set_fan_rongpin(percentage)
    
    return False
```

---

## 4. Memory: RK3576 8GB Configuration

Since RK3576 will have **8GB RAM** (same as RK3588), update memory handling:

```python
def _detect_memory_size(self) -> float:
    """Detect actual memory size."""
    try:
        meminfo_path = Path('/proc/meminfo')
        if meminfo_path.exists():
            with open(meminfo_path) as f:
                for line in f:
                    if line.startswith('MemTotal:'):
                        mem_kb = int(line.split()[1])
                        mem_gb = round(mem_kb / (1024 * 1024), 1)
                        return mem_gb
        
        # RK3576 configurations
        return 8.0  # Default to 8GB for RK3576 Premium
    except Exception:
        return 8.0
```

### RAM Usage Optimization for 8GB
```python
# system/hardware/rk3576/hardware.py
RK3576_MEMORY_CONFIG = {
    'total_gb': 8,
    'reserved_for_system': 1.0,  # 1GB for OS
    'available_for_eop': 7.0,     # 7GB for EOP
    'camera_buffers_mb': 512,     # Camera frame buffers
    'npu_model_cache_mb': 1024,   # NPU model caching
    'gridd_depth_mb': 256,        # Stereo depth processing
}
```

---

## 5. Unified HAL for RK3588 and RK3576

### Shared Base Class
```python
# common/hardware/rk_base.py
class RockchipBase(HardwareBase):
    """Base class for Rockchip SoCs (RK3588, RK3576)."""
    
    def __init__(self):
        self._gpio_impl = self._detect_gpio_interface()
        self._fan_impl = self._detect_fan_interface()
        self._npu_cores = 3  # Both have 6 TOPS, 3-core NPU
    
    def _detect_gpio_interface(self):
        """Auto-detect and return appropriate GPIO implementation."""
        if Path('/sys/class/gpio').exists():
            return StandardGPIO()
        elif Path('/proc/rp_gpio').exists():
            return RongPinGPIO()
        return None
    
    def _detect_fan_interface(self):
        """Auto-detect and return appropriate fan implementation."""
        if list(Path('/sys/class/pwm').glob('pwmchip*')):
            return PWMFan()
        elif Path('/proc/rp_fan').exists():
            return RongPinFan()
        return None
```

### RK3588-Specific (LubanCat)
```python
# common/hardware/rk3588/hardware.py
class RK3588Hardware(RockchipBase):
    """RK3588 - LubanCat platform."""
    
    GPU_PATH = "/sys/class/devfreq/fb000000.gpu"  # Mali-G610
    NPU_PATH = "/sys/class/devfreq/fdab0000.npu"
    
    # 4-camera setup
    CAMERA_CONFIG = {
        'road': '/dev/video0',
        'wide': '/dev/video1', 
        'stereo_left': '/dev/video22',
        'stereo_right': '/dev/video31',
    }
```

### RK3576-Specific (RongPin)
```python
# common/hardware/rk3576/hardware.py
class RK3576Hardware(RockchipBase):
    """RK3576 - RongPin platform with 5-camera telephoto."""
    
    GPU_PATH = "/sys/class/devfreq/ffc30000.gpu"  # Mali-G52
    NPU_PATH = "/sys/class/devfreq/fdab0000.npu"  # Same NPU as RK3588
    
    # 5-camera setup (including telephoto)
    CAMERA_CONFIG = {
        'road': '/dev/video0',
        'wide': '/dev/video1',
        'stereo_left': '/dev/video22',
        'stereo_right': '/dev/video31',
        'telephoto': '/dev/video4',  # 16mm long-range
    }
    
    # 8GB RAM standard
    DEFAULT_MEMORY_GB = 8
```

---

## 6. Ubuntu-Standard File Paths Reference

### Standard Linux (Ubuntu) Paths
| Component | Standard Path | RongPin Path | Preferred |
|-----------|--------------|--------------|-----------|
| **GPIO** | `/sys/class/gpio/` | `/proc/rp_gpio/` | Standard |
| **PWM** | `/sys/class/pwm/pwmchip*/` | Same | Standard |
| **Fan** | `/sys/class/thermal/cooling_device*/` | `/proc/rp_fan/` | Standard |
| **NPU** | `/sys/class/devfreq/fdab0000.npu/` | Same | Standard |
| **GPU** | `/sys/class/devfreq/*.gpu/` | Same | Standard |
| **Backlight** | `/sys/class/backlight/` | Same | Standard |
| **Camera** | `/dev/video*`, `/sys/class/video4linux/` | Same | Standard |

### Only RongPin Uses Custom Paths
- `/proc/rp_gpio/` - GPIO (instead of `/sys/class/gpio/`)
- `/proc/rp_fan/` - Fan control (instead of PWM sysfs)

---

## 7. Migration Strategy

### Phase 1: Dual Support (Current)
```python
# Support both, prefer standard
def set_fan_power(self, percentage):
    if self._standard_pwm_available():
        return self._set_standard_pwm(percentage)
    return self._set_rongpin_fan(percentage)
```

### Phase 2: Standard-First (Target)
```python
# Use standard, warn if falling back
def set_fan_power(self, percentage):
    if not self._standard_pwm_available():
        cloudlog.warning("Using vendor-specific interface - consider enabling standard drivers")
    return self._set_standard_pwm(percentage) or self._set_rongpin_fan(percentage)
```

### Phase 3: Ubuntu-Only (Future)
```python
# Standard Linux only - vendor drivers deprecated
def set_fan_power(self, percentage):
    return self._set_standard_pwm(percentage)
```

---

## 8. Implementation Checklist

### GPIO Implementation
- [ ] Create `StandardGPIO` class using `/sys/class/gpio/`
- [ ] Create `RongPinGPIO` class using `/proc/rp_gpio/` (fallback)
- [ ] Auto-detect and use appropriate implementation
- [ ] Document GPIO pin mappings for both interfaces

### Fan Control Implementation  
- [ ] Implement standard PWM control (`/sys/class/pwm/`)
- [ ] Implement standard thermal control (`/sys/class/thermal/`)
- [ ] Implement RongPin thermal fallback (`/proc/rp_fan/`)
- [ ] Add fan curve configuration for 8GB thermals

### Memory Management
- [ ] Update RK3576 to default 8GB detection
- [ ] Optimize buffer allocations for 8GB
- [ ] Add memory pressure monitoring

### Camera HAL
- [ ] Support both NV12 (RongPin) and NV21 (standard)
- [ ] Auto-negotiate pixel format
- [ ] Add 5th camera (telephoto) support

### Unified Base Class
- [ ] Create `RockchipBase` for shared RK3588/RK3576 code
- [ ] Implement interface auto-detection
- [ ] Move common functionality to base class

---

## 9. Document Updates Required

| Document | Update Needed |
|----------|---------------|
| `RK3576_PLATFORM.md` | Add 8GB memory specs, dual interface support |
| `RK3576_IMPLEMENTATION_CHECK.md` | Update GPIO/fan paths, add Ubuntu compatibility |
| `RK3576_CODE_COMPARISON.md` | ✅ This document - DONE |
| `NAMING_CONVENTIONS.md` | No changes needed |
| `NEXT_ACTIONS.md` | Add HAL unification tasks |

---

## 10. Summary

**Key Principle:** Support vendor interfaces for compatibility, but **prefer standard Linux methods** for long-term maintainability and Ubuntu portability.

RK3576 having 8GB RAM aligns it closely with RK3588 - the main differences are:
1. **Brand/SDK:** RongPin vs LubanCat
2. **GPU:** Mali-G52 vs Mali-G610  
3. **Cameras:** 5 (with telephoto) vs 4
4. **GPIO/Fan:** Custom /proc interfaces on vendor images

By implementing dual support with auto-detection, EOP will work on both vendor images (RongPin) and standard Ubuntu installations.

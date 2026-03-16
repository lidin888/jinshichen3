# Design Document: DSI Display Support (Multi-Resolution MIPI LCD)

> **Category:** Hardware Display Interface  
> **Platform:** RK3588 / LubanCat-5 (current), RK3576 (future)  
> **Resolution:** 1024x600 (7-inch), 1600x600 (9.3-inch future)  
> **Interface:** MIPI DSI-1 (4-lane)  

---

## 1. Objective

Enable support for 7-inch MIPI DSI LCD displays on LubanCat RK3588 boards, specifically targeting:
- **1024x600 resolution** (standard 7-inch MIPI LCD from Embedfire/Wildfire)
- Touchscreen integration (GT911/Goodix controller)
- Backlight PWM control

---

## 2. Hardware Overview

### 2.1 RK3588 Display Capabilities

| Feature | Specification |
|---------|--------------|
| **DSI Interfaces** | 2x MIPI DSI (DSI0, DSI1) |
| **Max Resolution** | 3840x2160@60Hz (per interface) |
| **Lane Support** | Up to 4 lanes per DSI |
| **Display Ports** | HDMI0, HDMI1, DP0, DSI0, DSI1, eDP |
| **Video Ports** | VP0, VP1, VP2, VP3 (compositor planes) |

### 2.2 LubanCat-5 Display Interfaces

```
┌─────────────────────────────────────────────────────────────┐
│                    LubanCat-5 Board                          │
├─────────────────────────────────────────────────────────────┤
│  Front Side (Component Side)                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  DSI0 Interface (30-pin FPC)                        │   │
│  │  - FPC connector, 0.5mm pitch                       │   │
│  │  - 4-lane MIPI DSI                                  │   │
│  │  - Touch I2C (GT911 on I2C-6)                       │   │
│  │  - Backlight PWM                                    │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  DSI1 Interface (30-pin FPC)                        │   │
│  │  - Same specification as DSI0                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Back Side: HDMI0, HDMI1, DP0                              │
└─────────────────────────────────────────────────────────────┘
```

### 2.3 Display Specifications

#### Current: 7-inch Panel (RK3588)

| Parameter | Value |
|-----------|-------|
| **Resolution** | 1024x600 (native) |
| **Aspect Ratio** | 16:9 (~1.78:1) |
| **PPI** | 170 |
| **Interface** | MIPI DSI-1 (4-lane) |
| **Touch** | Capacitive (GT911) |
| **Backlight** | LED, PWM controlled |
| **Viewing Angle** | 170° |
| **Brightness** | 400 cd/m² |
| **FPC Cable** | 30-pin, 0.5mm, different-side |

#### Future: 9.3-inch Ultrawide Panel (RK3576)

| Parameter | Value |
|-----------|-------|
| **Resolution** | 1600x600 (native) |
| **Aspect Ratio** | 8:3 (~2.67:1) |
| **PPI** | ~185 |
| **Interface** | MIPI DSI-1 (4-lane) |
| **Touch** | Capacitive (GT911/Goodix) |
| **Backlight** | LED, PWM controlled |
| **Notes** | Ultrawide automotive display |

### 2.4 UI Adaption Strategy

Different resolutions require different UI layouts:

| Display | Resolution | Strategy | Key Differences |
|---------|------------|----------|-----------------|
| **7-inch** | 1024x600 | Compact layout | Stacked elements, vertical efficiency |
| **9.3-inch** | 1600x600 | Ultrawide layout | Side-by-side panels, horizontal spread |

```
7-inch (1024x600) - Compact Layout:
┌────────────────────────────────┐
│  [Status Bar]                  │  60px
├────────────────────────────────┤
│                                │
│      [Camera View]             │  360px
│                                │
├────────────────────────────────┤
│  [Speed]  [Controls]           │  120px
├────────────────────────────────┤
│  [Drive Stats]                 │  60px
└────────────────────────────────┘

9.3-inch (1600x600) - Ultrawide Layout:
┌──────────────────────────────────────────────┐
│  [Status]          [Camera View]    [Status] │  60px
├──────────────────────────────────────────────┤
│                                              │
│  [Settings]        [Camera View]    [Nav]    │  420px
│  [Panel]                                     │
│                                              │
├──────────────────────────────────────────────┤
│  [Speed/Controls]        [Drive Stats]       │  120px
└──────────────────────────────────────────────┘
```

---

## 3. Device Tree Configuration

### 3.1 Device Tree Overlay

Create overlay file: `rk3588-lubancat-5-dsi0-1024x600-overlay.dts`

```dts
/dts-v1/;
/plugin/;

#include <dt-bindings/clock/rk3588-cru.h>
#include <dt-bindings/gpio/gpio.h>
#include <dt-bindings/interrupt-controller/irq.h>
#include <dt-bindings/pinctrl/rockchip.h>

/ {
    fragment@0 {
        target-path = "/";
        __overlay__ {
            dsi0_backlight: dsi0-backlight {
                compatible = "pwm-backlight";
                pwms = <&pwm14 0 50000 1>;  /* PWM14, period 50us (20kHz) */
                brightness-levels = <
                    0  20  40  60  80  100 120 140
                    160 180 200 220 240 260 280 300
                    320 340 360 380 400 420 440 460
                    480 500
                >;
                default-brightness-level = <20>;
                enable-gpios = <&gpio3 RK_PD4 GPIO_ACTIVE_HIGH>;
                status = "okay";
            };
        };
    };

    fragment@1 {
        target = <&pwm14>;
        __overlay__ {
            status = "okay";
            pinctrl-0 = <&pwm14m2_pins>;
        };
    };

    fragment@2 {
        target = <&dsi0>;
        __overlay__ {
            status = "okay";
            #address-cells = <1>;
            #size-cells = <0>;

            dsi0_panel: panel@0 {
                compatible = "simple-panel-dsi";
                reg = <0>;
                backlight = <&dsi0_backlight>;
                
                /* Power/Reset GPIOs */
                enable-gpios = <&gpio1 RK_PB3 GPIO_ACTIVE_HIGH>;
                reset-gpios = <&gpio1 RK_PA1 GPIO_ACTIVE_LOW>;
                
                /* Power sequencing delays (ms) */
                enable-delay-ms = <50>;
                prepare-delay-ms = <200>;
                reset-delay-ms = <50>;
                init-delay-ms = <55>;
                unprepare-delay-ms = <50>;
                disable-delay-ms = <20>;
                mipi-data-delay-ms = <200>;
                
                /* Physical dimensions (mm) */
                size,width = <154>;   /* 7-inch diagonal ~154mm width */
                size,height = <86>;   /* ~86mm height */
                
                /* DSI configuration */
                dsi,flags = <(MIPI_DSI_MODE_VIDEO | 
                              MIPI_DSI_MODE_VIDEO_BURST | 
                              MIPI_DSI_MODE_LPM)>;
                dsi,format = <MIPI_DSI_FMT_RGB888>;
                dsi,lanes = <4>;
                
                /* Panel initialization sequence */
                panel-init-sequence = [
                    05 78 01 11  /* Sleep Out */
                    05 32 01 29  /* Display On */
                ];
                
                panel-exit-sequence = [
                    05 00 01 28  /* Display Off */
                    05 00 01 10  /* Sleep In */
                ];

                /* Display timings for 1024x600 @ 60Hz */
                disp_timings0: display-timings {
                    native-mode = <&dsi0_timing0>;
                    dsi0_timing0: timing0 {
                        clock-frequency = <48000000>;  /* 48 MHz pixel clock */
                        hactive = <1024>;
                        vactive = <600>;
                        
                        /* Horizontal timing */
                        hsync-len = <10>;
                        hback-porch = <100>;
                        hfront-porch = <100>;
                        
                        /* Vertical timing */
                        vsync-len = <4>;
                        vback-porch = <20>;
                        vfront-porch = <20>;
                        
                        hsync-active = <0>;
                        vsync-active = <0>;
                        de-active = <0>;
                        pixelclk-active = <0>;
                    };
                };

                ports {
                    #address-cells = <1>;
                    #size-cells = <0>;
                    port@0 {
                        reg = <0>;
                        panel_in_dsi: endpoint {
                            remote-endpoint = <&dsi_out_panel>;
                        };
                    };
                };
            };

            ports {
                #address-cells = <1>;
                #size-cells = <0>;
                port@1 {
                    reg = <1>;
                    dsi_out_panel: endpoint {
                        remote-endpoint = <&panel_in_dsi>;
                    };
                };
            };
        };
    };

    /* Connect DSI0 to Video Port 2 */
    fragment@3 {
        target = <&dsi0_in_vp2>;
        __overlay__ {
            status = "okay";
        };
    };

    /* Enable MIPI DPHY for DSI0 */
    fragment@4 {
        target = <&mipi_dcphy0>;
        __overlay__ {
            status = "okay";
        };
    };

    /* Touchscreen: GT911 on I2C6 */
    fragment@5 {
        target = <&i2c6>;
        __overlay__ {
            status = "okay";
            pinctrl-names = "default";
            pinctrl-0 = <&i2c6m0_xfer>;

            gt911: touchscreen@5d {
                compatible = "goodix,gt911";
                reg = <0x5d>;
                interrupt-parent = <&gpio0>;
                interrupts = <RK_PB7 IRQ_TYPE_EDGE_FALLING>;
                irq-gpios = <&gpio0 RK_PB7 GPIO_ACTIVE_HIGH>;
                reset-gpios = <&gpio0 RK_PC6 GPIO_ACTIVE_LOW>;
                touchscreen-size-x = <1024>;
                touchscreen-size-y = <600>;
                status = "okay";
            };
        };
    };
};
```

### 3.2 RK3576 Device Tree (Future) - 1600x600

For the 9.3-inch ultrawide automotive display on RK3576:

```dts
// arch/arm64/boot/dts/rockchip/rk3576-dsi0-vp2-1600x600-overlay.dts
/dts-v1/;
/plugin/;

#include <dt-bindings/clock/rk3576-cru.h>
#include <dt-bindings/gpio/gpio.h>
#include <dt-bindings/interrupt-controller/irq.h>
#include <dt-bindings/pinctrl/rockchip.h>

/ {
    fragment@0 {
        target-path = "/";
        __overlay__ {
            dsi0_backlight: dsi0-backlight {
                compatible = "pwm-backlight";
                pwms = <&pwm14 0 50000 1>;
                brightness-levels = <0  20  40  60  80  100 120 140
                                     160 180 200 220 240 260 280 300
                                     320 340 360 380 400 420 440 460
                                     480 500>;
                default-brightness-level = <20>;
                enable-gpios = <&gpio3 RK_PD4 GPIO_ACTIVE_HIGH>;
                status = "okay";
            };
        };
    };

    fragment@1 {
        target = <&pwm14>;
        __overlay__ {
            status = "okay";
            pinctrl-0 = <&pwm14m2_pins>;
        };
    };

    fragment@2 {
        target = <&dsi0>;
        __overlay__ {
            status = "okay";
            #address-cells = <1>;
            #size-cells = <0>;

            dsi0_panel: panel@0 {
                compatible = "simple-panel-dsi";
                reg = <0>;
                backlight = <&dsi0_backlight>;
                
                enable-gpios = <&gpio1 RK_PB3 GPIO_ACTIVE_HIGH>;
                reset-gpios = <&gpio1 RK_PA1 GPIO_ACTIVE_LOW>;
                
                enable-delay-ms = <50>;
                prepare-delay-ms = <200>;
                reset-delay-ms = <50>;
                init-delay-ms = <55>;
                unprepare-delay-ms = <50>;
                disable-delay-ms = <20>;
                mipi-data-delay-ms = <200>;
                
                size,width = <235>;   /* 9.3-inch diagonal ~235mm width */
                size,height = <88>;   /* ~88mm height */
                
                dsi,flags = <(MIPI_DSI_MODE_VIDEO | 
                              MIPI_DSI_MODE_VIDEO_BURST | 
                              MIPI_DSI_MODE_LPM)>;
                dsi,format = <MIPI_DSI_FMT_RGB888>;
                dsi,lanes = <4>;
                
                panel-init-sequence = [
                    05 78 01 11
                    05 32 01 29
                ];
                
                panel-exit-sequence = [
                    05 00 01 28
                    05 00 01 10
                ];

                /* Display timings for 1600x600 @ 60Hz */
                disp_timings0: display-timings {
                    native-mode = <&dsi0_timing0>;
                    dsi0_timing0: timing0 {
                        clock-frequency = <72000000>;  /* 72 MHz pixel clock */
                        hactive = <1600>;
                        vactive = <600>;
                        
                        hsync-len = <16>;
                        hback-porch = <160>;
                        hfront-porch = <160>;
                        
                        vsync-len = <4>;
                        vback-porch = <20>;
                        vfront-porch = <20>;
                        
                        hsync-active = <0>;
                        vsync-active = <0>;
                        de-active = <0>;
                        pixelclk-active = <0>;
                    };
                };

                ports {
                    #address-cells = <1>;
                    #size-cells = <0>;
                    port@0 {
                        reg = <0>;
                        panel_in_dsi: endpoint {
                            remote-endpoint = <&dsi_out_panel>;
                        };
                    };
                };
            };

            ports {
                #address-cells = <1>;
                #size-cells = <0>;
                port@1 {
                    reg = <1>;
                    dsi_out_panel: endpoint {
                        remote-endpoint = <&panel_in_dsi>;
                    };
                };
            };
        };
    };

    fragment@3 {
        target = <&dsi0_in_vp2>;
        __overlay__ {
            status = "okay";
        };
    };

    fragment@4 {
        target = <&mipi_dcphy0>;
        __overlay__ {
            status = "okay";
        };
    };

    /* Touchscreen: GT911 on I2C6 - 1600x600 coordinate space */
    fragment@5 {
        target = <&i2c6>;
        __overlay__ {
            status = "okay";
            pinctrl-names = "default";
            pinctrl-0 = <&i2c6m0_xfer>;

            gt911: touchscreen@5d {
                compatible = "goodix,gt911";
                reg = <0x5d>;
                interrupt-parent = <&gpio0>;
                interrupts = <RK_PB7 IRQ_TYPE_EDGE_FALLING>;
                irq-gpios = <&gpio0 RK_PB7 GPIO_ACTIVE_HIGH>;
                reset-gpios = <&gpio0 RK_PC6 GPIO_ACTIVE_LOW>;
                touchscreen-size-x = <1600>;
                touchscreen-size-y = <600>;
                status = "okay";
            };
        };
    };
};
```

---

## 4. Software Integration

### 4.1 EOP Hardware Abstraction

Update `common/hardware/rk3588/hardware.py`:

```python
class RK3588Hardware(HardwareBase):
    """RK3588 hardware platform with DSI display support"""

    def __init__(self, detected: bool | None = None):
        super().__init__()
        # ... existing init ...
        
        # Auto-detect display resolution
        self._dsi_display: dict[str, any] = self._detect_dsi_display()
    
    def _detect_dsi_display(self) -> dict[str, any]:
        """Auto-detect connected DSI display configuration."""
        # Check for 1600x600 (RK3576 9.3-inch)
        if Path("/sys/class/drm/card0-DSI-1/modes").exists():
            modes = Path("/sys/class/drm/card0-DSI-1/modes").read_text()
            if "1600x600" in modes:
                return {
                    "enabled": True,
                    "interface": "dsi0",
                    "resolution": (1600, 600),
                    "aspect_ratio": "8:3",
                    "layout_mode": "ultrawide",
                    "touch_enabled": True,
                    "touch_controller": "GT911",
                    "backlight_path": "/sys/class/backlight/dsi0_backlight",
                }
        
        # Default: 1024x600 (RK3588 7-inch)
        return {
            "enabled": True,
            "interface": os.getenv("RK3588_DSI_INTERFACE", "dsi0"),
            "resolution": (
                int(os.getenv("RK3588_DSI_WIDTH", "1024")),
                int(os.getenv("RK3588_DSI_HEIGHT", "600"))
            ),
            "aspect_ratio": "16:9",
            "layout_mode": "compact",
            "touch_enabled": True,
            "touch_controller": "GT911",
            "backlight_path": "/sys/class/backlight/dsi0_backlight",
        }

    def get_preferred_display_resolution(self) -> tuple[int, int] | None:
        """Return configured DSI resolution."""
        return self._dsi_display["resolution"]
    
    def get_display_config(self) -> dict:
        """Get full display configuration."""
        return self._dsi_display.copy()

    def set_screen_brightness(self, percentage: int) -> bool:
        """Set DSI backlight brightness (0-100)."""
        try:
            brightness_path = Path(self._dsi_display["backlight_path"]) / "brightness"
            max_path = Path(self._dsi_display["backlight_path"]) / "max_brightness"
            
            if not brightness_path.exists():
                return False
                
            max_brightness = 255
            if max_path.exists():
                max_brightness = int(max_path.read_text().strip())
            
            target = int((percentage / 100.0) * max_brightness)
            brightness_path.write_text(f"{target}\n")
            return True
            
        except Exception as e:
            _cloudlog().warning(f"Failed to set DSI brightness: {e}")
            return False
```

### 4.2 Touchscreen Configuration

Update touch environment setup in `hardware.py`:

```python
def ensure_touchscreen_env(self) -> None:
    """Configure Qt/Raylib touch for GT911 on DSI display."""
    if self._touch_env_configured:
        return

    # GT911 on I2C6 typically shows as /dev/input/eventX
    # or /dev/input/by-name/goodix-ts
    touch_event = self._discover_dsi_touchscreen()
    
    if touch_event:
        # For 1024x600 display, no rotation needed
        os.environ.setdefault(
            "QT_QPA_EVDEV_TOUCHSCREEN_PARAMETERS", 
            f"{touch_event}:rotate=0:scale=1"
        )
        os.environ.setdefault("TSLIB_TSDEVICE", touch_event)
        
        # Store for UI scaling
        params = Params()
        params.put("EOPDisplayWidth", str(self._dsi_display["resolution"][0]))
        params.put("EOPDisplayHeight", str(self._dsi_display["resolution"][1]))
        
    self._touch_env_configured = True

def _discover_dsi_touchscreen(self) -> str | None:
    """Discover GT911 touchscreen event node."""
    # Try by-name first
    by_name = Path("/dev/input/by-name")
    if by_name.exists():
        for entry in by_name.iterdir():
            if "goodix" in entry.name.lower() or "gt911" in entry.name.lower():
                return str(entry.resolve())
    
    # Scan /dev/input for event devices
    for event in sorted(Path("/dev/input").glob("event*")):
        name_path = Path(f"/sys/class/input/{event.name}/device/name")
        if name_path.exists():
            name = name_path.read_text().strip().lower()
            if "goodix" in name or "gt911" in name:
                return str(event)
    
    return None
```

### 4.3 UI Scaling for Multi-Resolution Support

EOP UI must adapt to different display resolutions dynamically:

```cpp
// In UI initialization - supports 1024x600 and 1600x600
void UIState::initDisplay() {
    // Get display resolution from params
    int width = Params().getInt("EOPDisplayWidth");
    int height = Params().getInt("EOPDisplayHeight");
    
    if (width == 0 || height == 0) {
        // Auto-detect from framebuffer
        width = 1024;
        height = 600;
    }
    
    // Calculate aspect ratio
    float aspect = width / (float)height;
    
    // Determine layout mode based on resolution
    if (width == 1024 && height == 600) {
        // 7-inch: Compact stacked layout
        ui_layout = LAYOUT_COMPACT_7INCH;
        ui_scale = 0.47f;  // Relative to 2160x1080 base
    } else if (width == 1600 && height == 600) {
        // 9.3-inch: Ultrawide side-by-side layout
        ui_layout = LAYOUT_ULTRAWIDE_9INCH;
        ui_scale = 0.56f;  // Slightly larger due to higher PPI
    } else {
        // Generic fallback - calculate scale
        float scale_x = width / 2160.0f;
        float scale_y = height / 1080.0f;
        ui_scale = std::min(scale_x, scale_y);
        ui_layout = (aspect > 2.0f) ? LAYOUT_ULTRAWIDE : LAYOUT_COMPACT;
    }
    
    // Store for widgets
    Params().put("EOPLayoutMode", std::to_string(ui_layout));
}
```

#### Layout Mode Enum

```cpp
enum UILayoutMode {
    LAYOUT_COMPACT_7INCH = 0,    // 1024x600 - stacked vertical
    LAYOUT_ULTRAWIDE_9INCH = 1,  // 1600x600 - horizontal spread
    LAYOUT_GENERIC = 2           // Auto-calculated
};
```

#### Widget Positioning Strategy

```cpp
// Example: Speedometer widget positioning
void SpeedometerWidget::updatePosition() {
    switch (ui_layout) {
        case LAYOUT_COMPACT_7INCH:
            // Bottom center, compact
            setGeometry(px(360), px(480), px(304), px(100));
            break;
            
        case LAYOUT_ULTRAWIDE_9INCH:
            // Bottom left with more space
            setGeometry(px(40), px(480), px(360), px(100));
            break;
    }
}
```

#### Physical Sizing Reference

| Element | 7-inch (1024x600) | 9.3-inch (1600x600) | Rationale |
|---------|-------------------|---------------------|-----------|
| Touch Target | 80x80 px (12mm) | 93x93 px (12mm) | Same physical size |
| Font Base | 22 px | 26 px | ~4mm readable |
| Camera View | 1024x360 | 960x420 | Maintains aspect |
| Side Panel | N/A | 320x600 | 9.3-inch only |

---

## 5. Device Tree Overlays by Platform

### 5.1 RK3588 (Current) - 1024x600

```bash
# /boot/uEnv/uEnv.txt - LubanCat-5 v2 with 7-inch DSI display

# vp2 (plugins can only enable one at a time)
dtoverlay=/dtb/overlay/rk3588-lubancat-5-v2-dsi0-vp2-1024x600-overlay.dtbo

# vp3 (can be used simultaneously with vp2)
# Can enable additional displays here
```

### 5.2 RK3576 (Future) - 1600x600

```bash
# /boot/uEnv/uEnv.txt - RK3576 with 9.3-inch ultrawide DSI display

# vp2 - 9.3-inch 1600x600 ultrawide panel
dtoverlay=/dtb/overlay/rk3576-dsi0-vp2-1600x600-overlay.dtbo
```

### 5.2 Automated Selection Script

Create `/opt/eop/scripts/select-display.sh`:

```bash
#!/bin/bash
# Display selection script for EOP

DISPLAY_TYPE=${1:-"dsi0"}
UENV_FILE="/boot/uEnv/uEnv.txt"

backup_uenv() {
    cp "$UENV_FILE" "$UENV_FILE.bak.$(date +%Y%m%d%H%M%S)"
}

case "$DISPLAY_TYPE" in
    "dsi0-1024x600")
        backup_uenv
        sed -i 's/^dtoverlay=.*hdmi1.*$/#dtoverlay=\/dtb\/overlay\/rk3588-lubancat-5-hdmi1-vp2-overlay.dtbo/' "$UENV_FILE"
        sed -i 's/^#dtoverlay=.*dsi0-vp2-1024x600.*$/dtoverlay=\/dtb\/overlay\/rk3588-lubancat-5-v2-dsi0-vp2-1024x600-overlay.dtbo/' "$UENV_FILE"
        echo "Selected: DSI0 1024x600 (7-inch)"
        ;;
    "dsi0-1600x600")
        # Future: RK3576 9.3-inch ultrawide
        backup_uenv
        sed -i 's/^dtoverlay=.*hdmi1.*$/#dtoverlay=\/dtb\/overlay\/rk3588-lubancat-5-hdmi1-vp2-overlay.dtbo/' "$UENV_FILE"
        sed -i 's/^#dtoverlay=.*dsi0-vp2-1600x600.*$/dtoverlay=\/dtb\/overlay\/rk3576-dsi0-vp2-1600x600-overlay.dtbo/' "$UENV_FILE"
        echo "Selected: DSI0 1600x600 (9.3-inch ultrawide)"
        ;;
    "hdmi1")
        backup_uenv
        sed -i 's/^dtoverlay=.*dsi0-vp2.*$/#dtoverlay=\/dtb\/overlay\/rk3588-lubancat-5-v2-dsi0-vp2-1024x600-overlay.dtbo/' "$UENV_FILE"
        sed -i 's/^#dtoverlay=.*hdmi1.*$/dtoverlay=\/dtb\/overlay\/rk3588-lubancat-5-hdmi1-vp2-overlay.dtbo/' "$UENV_FILE"
        echo "Selected: HDMI1"
        ;;
    *)
        echo "Usage: $0 {dsi0-1024x600|dsi0-1600x600|hdmi1}"
        exit 1
        ;;
esac

echo "Reboot to apply changes: sudo reboot"
```

---

## 6. EOP Parameters

Add to `common/params_keys.h`:

```cpp
// Display configuration (auto-detected, but can be overridden)
{"EOPDisplayInterface", {PERSISTENT, STRING, "dsi0"}},    // dsi0, dsi1, hdmi0, hdmi1
{"EOPDisplayWidth", {PERSISTENT, INT, "1024"}},           // 1024 (7-inch) or 1600 (9.3-inch)
{"EOPDisplayHeight", {PERSISTENT, INT, "600"}},           // 600 for both
{"EOPDisplayAspectRatio", {PERSISTENT, STRING, "16:9"}},  // 16:9 or 8:3
{"EOPDisplayRotation", {PERSISTENT, INT, "0"}},           // 0, 90, 180, 270
{"EOPDisplayBrightness", {PERSISTENT, INT, "80"}},        // 0-100
{"EOPDisplayLayout", {PERSISTENT, STRING, "compact"}},    // compact (7-inch) or ultrawide (9.3-inch)

// Touchscreen
{"EOPTouchEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPTouchEventNode", {PERSISTENT, STRING, ""}},          // Auto-detected
{"EOPTouchSwapXY", {PERSISTENT, BOOL, "0"}},              // For display rotation
{"EOPTouchInvertX", {PERSISTENT, BOOL, "0"}},
{"EOPTouchInvertY", {PERSISTENT, BOOL, "0"}},
```

---

## 7. Testing & Validation

### 7.1 Display Test Script

```python
#!/usr/bin/env python3
"""DSI Display test for EOP"""

import os
import sys
import time
from pathlib import Path

def test_backlight():
    """Test backlight control"""
    backlight_path = Path("/sys/class/backlight/dsi0_backlight")
    if not backlight_path.exists():
        print("❌ Backlight path not found")
        return False
    
    max_brightness = int((backlight_path / "max_brightness").read_text())
    brightness_file = backlight_path / "brightness"
    
    print(f"Max brightness: {max_brightness}")
    
    # Test brightness levels
    for level in [0, 25, 50, 75, 100]:
        value = int((level / 100) * max_brightness)
        brightness_file.write_text(str(value))
        print(f"  Brightness {level}%: {value}")
        time.sleep(0.5)
    
    return True

def test_touchscreen():
    """Test touchscreen detection"""
    touch_paths = [
        Path("/dev/input/by-name/goodix-ts"),
        Path("/dev/input/by-name/gt911"),
    ]
    
    for path in touch_paths:
        if path.exists():
            print(f"✅ Touchscreen found: {path}")
            return True
    
    # Scan /dev/input
    for event in Path("/dev/input").glob("event*"):
        name_path = Path(f"/sys/class/input/{event.name}/device/name")
        if name_path.exists():
            name = name_path.read_text().strip()
            if "goodix" in name.lower() or "gt911" in name.lower():
                print(f"✅ Touchscreen found: {event} ({name})")
                return True
    
    print("❌ Touchscreen not detected")
    return False

def test_display_resolution():
    """Test display resolution"""
    # Try to read from fbset or similar
    result = os.popen("fbset 2>/dev/null || echo 'No fbset'").read()
    print(f"Framebuffer info:\n{result}")
    
    # Check DRM info
    drm_path = Path("/sys/class/drm")
    if drm_path.exists():
        for card in drm_path.glob("card*-DSI-*"):
            status = (card / "status").read_text().strip() if (card / "status").exists() else "unknown"
            print(f"  {card.name}: {status}")
    
    return True

if __name__ == "__main__":
    print("=" * 50)
    print("EOP DSI Display Test")
    print("=" * 50)
    
    print("\n1. Testing backlight...")
    test_backlight()
    
    print("\n2. Testing touchscreen...")
    test_touchscreen()
    
    print("\n3. Testing display resolution...")
    test_display_resolution()
    
    print("\n" + "=" * 50)
    print("Test complete")
```

---

## 8. Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| Black screen | Wrong overlay enabled | Check uEnv.txt, ensure DSI overlay is uncommented |
| No touch | GT911 not detected | Check I2C6, verify 0x5d/0x14 addresses |
| Flickering | Incorrect timing | Adjust clock-frequency in DTS |
| Wrong colors | Wrong DSI format | Ensure RGB888 format |
| Backlight not working | PWM not configured | Check pwm14 configuration |

---

## 9. References

- [LubanCat RK3588 MIPI DSI Documentation](https://doc.embedfire.com/linux/rk3588/quick_start/en/latest/quick_start/screen/mipi_dsi.html)
- [Rockchip DRM Driver](https://www.kernel.org/doc/html/latest/gpu/drm-driver-usage.html)
- [Goodix GT911 Datasheet](https://www.goodix.com/en/products/touch)
- [RK3588 TRM - Display Chapter](https://www.rockchip.fr)

---

## 10. Tracking Status

| Requirement | Status | Platform | Note |
|-------------|--------|----------|------|
| **RK3588 (Current)** ||||
| Device Tree Overlay | ⏳ Design | RK3588 | 1024x600 DTS template |
| 1024x600 Timing | ⏳ Design | RK3588 | Standard 7-inch display |
| Touchscreen (GT911) | ⏳ Design | RK3588 | I2C6 integration |
| Backlight PWM | ⏳ Design | RK3588 | PWM14 configuration |
| **RK3576 (Future)** ||||
| Device Tree Overlay | 📋 Planned | RK3576 | 1600x600 DTS template |
| 1600x600 Timing | 📋 Planned | RK3576 | 9.3-inch ultrawide |
| Touch Calibration | 📋 Planned | RK3576 | 1600x600 coordinate space |
| **UI (Cross-Platform)** ||||
| Resolution Detection | ⏳ Design | Both | Auto-detect 1024/1600 width |
| Layout Engine | ⏳ Design | Both | Compact vs Ultrawide modes |
| Hardware.py updates | ⏳ Design | Both | Display abstraction |
| Test Scripts | ⏳ Design | Both | Validation tools |


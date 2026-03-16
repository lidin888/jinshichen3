# Design Document: UI Scaling for 7-inch DSI Display

> **Display:** 7-inch MIPI DSI LCD  
> **Resolution:** 1024x600 (native)  
> **Physical Size:** 7-inch diagonal (~154mm x 86mm)  
> **Reference:** Comma 3X (5.5-inch, 2160x1080)  

---

## 1. Display Characteristics Comparison

### 1.1 Key Metrics

| Metric | Comma 3X (Reference) | 7-inch DSI (1024x600) |
|--------|---------------------|----------------------|
| **Resolution** | 2160x1080 | 1024x600 |
| **Physical Size** | ~5.5-inch (137mm) | 7-inch (177mm) |
| **Aspect Ratio** | 2:1 (18:9) | ~1.71:1 (16:9) |
| **PPI (Pixels/Inch)** | ~440 PPI | ~170 PPI |
| **Pixel Density** | High (retina-like) | Medium (visible pixels) |
| **Touch Target** | 9mm (per design) | 12mm (scaled) |

### 1.2 Physical Size Implications

```
Physical Dimensions (approximate):
┌─────────────────────────────────────────┐
│         Comma 3X (2160x1080)            │
│     ┌───────────────────────┐           │
│     │  Physical: 137x68mm   │           │
│     │  PPI: 440             │           │
│     │  9mm button = 156px   │           │
│     └───────────────────────┘           │
└─────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│           7-inch DSI (1024x600)                  │
│   ┌──────────────────────────────────┐          │
│   │  Physical: 154x90mm              │          │
│   │  PPI: 170                        │          │
│   │  9mm button = 60px               │          │
│   │  (MUCH smaller touch target!)    │          │
│   └──────────────────────────────────┘          │
└──────────────────────────────────────────────────┘
```

**Critical Issue:** A fixed pixel-size button (e.g., 100px) is physically smaller on the 7-inch display than on Comma 3X, despite the larger screen size.

---

## 2. Scaling Strategy

### 2.1 Physical-First Design Approach

**Principle:** UI elements should be sized by physical dimensions (mm), not pixels.

```python
# WRONG: Pixel-based sizing (too small on 7-inch)
button_width = 200  # pixels - will be tiny!

# CORRECT: Physical-based sizing
BUTTON_SIZE_MM = 12  # 12mm minimum touch target
button_width_px = mm_to_px(BUTTON_SIZE_MM, ppi)
```

### 2.2 Scaling Formulas

```python
import os

class DisplayProfile:
    """Display profile for 7-inch DSI"""
    
    def __init__(self):
        # Read from params or auto-detect
        self.width_px = int(os.getenv("EOPDisplayWidth", 1024))
        self.height_px = int(os.getenv("EOPDisplayHeight", 600))
        self.diagonal_inch = 7.0
        
        # Calculate PPI
        diagonal_px = (self.width_px**2 + self.height_px**2)**0.5
        self.ppi = diagonal_px / self.diagonal_inch
        
        # Physical dimensions (mm)
        self.width_mm = (self.width_px / self.ppi) * 25.4
        self.height_mm = (self.height_px / self.ppi) * 25.4
        
        # Scale factor vs Comma 3X (reference: 440 PPI)
        REFERENCE_PPI = 440
        self.scale_factor = self.ppi / REFERENCE_PPI
        
    def mm_to_px(self, mm: float) -> int:
        """Convert millimeters to pixels"""
        return int((mm / 25.4) * self.ppi)
    
    def px_to_mm(self, px: float) -> float:
        """Convert pixels to millimeters"""
        return (px / self.ppi) * 25.4

# Singleton instance
display_profile = DisplayProfile()
```

### 2.3 UI Element Sizing Guidelines

| Element | Min Physical Size | 1024x600 (170 PPI) |
|---------|------------------|-------------------|
| **Touch Button** | 12mm x 12mm | 80px x 80px |
| **Small Button** | 9mm x 9mm | 60px x 60px |
| **Icon** | 8mm x 8mm | 54px x 54px |
| **Text (Body)** | 4mm cap height | 27px font |
| **Text (Title)** | 6mm cap height | 40px font |
| **Spacing** | 3mm | 20px |
| **Margin** | 5mm | 34px |

---

## 3. Raylib-Specific Adaptations

### 3.1 Base Font Sizes

```python
# system/ui/lib/display_config.py

from enum import Enum
from dataclasses import dataclass

class DisplayType(Enum):
    COMMA_3X = "comma_3x"      # 2160x1080, 440 PPI
    DSI_7INCH_1024x600 = "dsi_7inch_1024x600"  # 170 PPI
    HDMI_1080P = "hdmi_1080p"  # Varies by monitor

@dataclass
class FontSizeProfile:
    """Font sizes in points (pt) for readability"""
    small: int      # 10pt
    body: int       # 14pt
    medium: int     # 18pt
    large: int      # 24pt
    title: int      # 32pt
    headline: int   # 48pt

FONT_PROFILES = {
    DisplayType.COMMA_3X: FontSizeProfile(
        small=24, body=32, medium=40, large=56, title=72, headline=108
    ),
    DisplayType.DSI_7INCH_1024x600: FontSizeProfile(
        # Larger fonts for lower PPI
        small=28, body=38, medium=48, large=64, title=88, headline=128
    ),
}
```

### 3.2 Raylib UI Scaling

```python
# system/ui/lib/scaling.py

import pyray as rl
from common.params import Params

class UIScaler:
    """UI scaling manager for different display profiles"""
    
    def __init__(self):
        params = Params()
        self.width = int(params.get("EOPDisplayWidth") or 1024)
        self.height = int(params.get("EOPDisplayHeight") or 600)
        
        # Detect display type
        if self.width == 2160 and self.height == 1080:
            self.display_type = DisplayType.COMMA_3X
            self.ppi = 440
        elif self.width == 1024 and self.height == 600:
            self.display_type = DisplayType.DSI_7INCH_1024x600
            self.ppi = 170
        else:
            # Auto-calculate PPI assuming 7-inch for DSI
            diagonal_px = (self.width**2 + self.height**2)**0.5
            self.ppi = diagonal_px / 7.0
            self.display_type = DisplayType.HDMI_1080P
        
        self.font_profile = FONT_PROFILES.get(
            self.display_type, 
            FONT_PROFILES[DisplayType.DSI_7INCH_1024x600]
        )
        
        # Base scaling factor (relative to 1080p design)
        self.scale_x = self.width / 2160.0
        self.scale_y = self.height / 1080.0
        self.scale = min(self.scale_x, self.scale_y)
        
        # Physical scaling (compensate for lower PPI)
        self.physical_scale = 440.0 / self.ppi  # Make elements physically larger
        
    def px(self, mm: float) -> int:
        """Convert millimeters to pixels for this display"""
        return int((mm / 25.4) * self.ppi)
    
    def scale_px(self, reference_px: int) -> int:
        """Scale pixel value from reference design"""
        return int(reference_px * self.scale * self.physical_scale * 0.5)
        # 0.5 factor prevents over-scaling
    
    def get_font_size(self, size_key: str) -> int:
        """Get font size for current display"""
        return getattr(self.font_profile, size_key, 32)
    
    def button_rect(self, x_mm: float, y_mm: float, 
                    w_mm: float, h_mm: float) -> rl.Rectangle:
        """Create a button rectangle in physical coordinates"""
        return rl.Rectangle(
            self.px(x_mm),
            self.px(y_mm),
            self.px(w_mm),
            self.px(h_mm)
        )

# Global scaler instance
ui_scaler = UIScaler()
```

### 3.3 Raylib Widget Adaptations

```python
# system/ui/widgets/adaptive_button.py

import pyray as rl
from system.ui.lib.scaling import ui_scaler
from system.ui.lib.application import gui_app, FontWeight

class AdaptiveButton:
    """Button that adapts to display size"""
    
    def __init__(self, text: str, x_mm: float, y_mm: float, 
                 w_mm: float = 20, h_mm: float = 12):
        """
        Args:
            text: Button label
            x_mm, y_mm: Position in millimeters from top-left
            w_mm, h_mm: Size in millimeters (default 20x12mm)
        """
        self.text = text
        self.rect = ui_scaler.button_rect(x_mm, y_mm, w_mm, h_mm)
        self.color = rl.Color(70, 91, 234, 255)
        self.hover_color = rl.Color(90, 111, 254, 255)
        
    def draw(self):
        # Draw button background
        mouse_pos = rl.get_mouse_position()
        is_hover = rl.check_collision_point_rec(mouse_pos, self.rect)
        
        color = self.hover_color if is_hover else self.color
        rl.draw_rectangle_rounded(self.rect, 0.1, 10, color)
        
        # Draw text centered
        font = gui_app.font(FontWeight.MEDIUM)
        font_size = ui_scaler.get_font_size("medium")
        text_size = rl.measure_text_ex(font, self.text, font_size, 0)
        
        text_x = self.rect.x + (self.rect.width - text_size.x) / 2
        text_y = self.rect.y + (self.rect.height - text_size.y) / 2
        
        rl.draw_text_ex(font, self.text, 
                       rl.Vector2(text_x, text_y), 
                       font_size, 0, rl.WHITE)
        
    def is_clicked(self) -> bool:
        """Check if button was clicked this frame"""
        if not rl.is_mouse_button_pressed(rl.MouseButton.MOUSE_BUTTON_LEFT):
            return False
        mouse_pos = rl.get_mouse_position()
        return rl.check_collision_point_rec(mouse_pos, self.rect)
```

---

## 4. Qt-Specific Adaptations (Legacy UI)

### 4.1 DPI Awareness

```cpp
// selfdrive/ui/qt/main.cpp

#include <QApplication>
#include <QScreen>
#include <QFontDatabase>

void configure_display_scaling() {
    // Get display DPI
    QScreen *screen = QApplication::primaryScreen();
    qreal dpi = screen->physicalDotsPerInch();
    QSize resolution = screen->size();
    
    // Calculate physical size
    qreal width_mm = (resolution.width() / dpi) * 25.4;
    qreal height_mm = (resolution.height() / dpi) * 25.4;
    
    // Set appropriate DPI scaling
    if (resolution.width() == 1024 && resolution.height() == 600) {
        // 7-inch DSI - disable automatic scaling, use physical sizing
        qputenv("QT_AUTO_SCREEN_SCALE_FACTOR", "0");
        qputenv("QT_SCALE_FACTOR", "1.0");
        
        // Override font sizes for lower PPI
        QFont defaultFont = QApplication::font();
        defaultFont.setPointSize(14);  // Larger base font
        QApplication::setFont(defaultFont);
    }
}

int main(int argc, char *argv[]) {
    QApplication a(argc, argv);
    configure_display_scaling();
    // ... rest of initialization
}
```

### 4.2 Qt Stylesheet Adaptations

```cpp
// Apply 7-inch specific styles

void apply_7inch_styles(QWidget *widget) {
    // Get resolution from params
    int width = Params().getInt("EOPDisplayWidth");
    
    if (width != 1024) return;  // Not 7-inch display
    
    // Larger touch targets, fonts
    widget->setStyleSheet(R"(
        QPushButton {
            min-width: 80px;      /* ~12mm at 170 PPI */
            min-height: 80px;
            font-size: 18px;      /* ~4mm text */
            padding: 12px;
        }
        
        QLabel {
            font-size: 16px;
        }
        
        QLabel[heading="true"] {
            font-size: 28px;      /* Title text */
        }
        
        QSlider::handle {
            width: 60px;          /* Larger grab handle */
            height: 60px;
        }
        
        QScrollBar::handle {
            min-height: 80px;     /* Easier to grab */
        }
    )");
}
```

---

## 5. Layout Adaptations for 16:10 Aspect Ratio

### 5.1 Aspect Ratio Comparison

```
Comma 3X (2:1 / 18:9):
┌────────────────────────────────────┐
│                                    │
│         Main Content               │
│                                    │
├────────────────────────────────────┤
│  Bottom Bar (small height)         │
└────────────────────────────────────┘

7-inch DSI (16:9 / 1.71:1):
┌────────────────────────────┐
│                            │
│    Main Content            │
│    (more vertical space)   │
│                            │
│                            │
├────────────────────────────┤
│  Bottom Bar (larger)       │
└────────────────────────────┘
```

### 5.2 Layout Strategy

```python
# system/ui/layouts/adaptive_layout.py

from enum import Enum

class AspectRatio(Enum):
    WIDE_2_1 = "2:1"        # Comma 3X
    STANDARD_16_9 = "16:9"  # 1024x600, HDMI

class AdaptiveLayout:
    """Layout that adapts to aspect ratio"""
    
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.ratio = width / height
        
        if abs(self.ratio - 2.0) < 0.1:
            self.aspect = AspectRatio.WIDE_2_1
        else:
            self.aspect = AspectRatio.STANDARD_16_9
    
    def get_main_area(self) -> tuple:
        """Get main content area (x, y, w, h in mm)"""
        if self.aspect == AspectRatio.STANDARD_16_9:
            # 1024x600 uses standard layout
            return (5, 5, 144, 70)  # x, y, w, h in mm
        else:
            # Standard 2:1 layout
            return (5, 5, 144, 75)
    
    def get_bottom_bar_height_mm(self) -> float:
        """Bottom bar height based on aspect ratio"""
        if self.aspect == AspectRatio.STANDARD_16_9:
            return 18  # mm - larger for 16:9
        return 15  # mm
    
    def get_button_grid(self, cols: int, rows: int) -> list:
        """Calculate button positions for grid layout"""
        # ... grid calculation based on physical size
        pass
```

---

## 6. Touch Target Optimization

### 6.1 Minimum Touch Target Guidelines

| Use Case | Minimum Size | Padding | Notes |
|----------|-------------|---------|-------|
| **Critical Safety** | 15mm x 15mm | 3mm | Emergency buttons |
| **Primary Actions** | 12mm x 12mm | 2mm | Enable/disable |
| **Secondary Actions** | 10mm x 10mm | 2mm | Settings, navigation |
| **Toggle Switches** | 12mm x 8mm | 2mm | On/off toggles |
| **Slider Handles** | 12mm diameter | - | Draggable handles |

### 6.2 Touch Target Implementation

```python
class TouchTarget:
    """Defines touch target with visual and hit areas"""
    
    def __init__(self, visual_rect: rl.Rectangle, 
                 min_hit_size_mm: float = 12):
        """
        visual_rect: Actual drawn size
        min_hit_size_mm: Minimum touch target size
        """
        self.visual = visual_rect
        
        # Calculate hit area (may be larger than visual)
        min_hit_px = ui_scaler.px(min_hit_size_mm)
        
        hit_w = max(visual_rect.width, min_hit_px)
        hit_h = max(visual_rect.height, min_hit_px)
        
        # Center hit area on visual
        self.hit = rl.Rectangle(
            visual_rect.x + (visual_rect.width - hit_w) / 2,
            visual_rect.y + (visual_rect.height - hit_h) / 2,
            hit_w,
            hit_h
        )
    
    def is_pressed(self) -> bool:
        """Check if touch target is pressed"""
        # Use hit area for touch detection
        mouse_pos = rl.get_mouse_position()
        return rl.check_collision_point_rec(mouse_pos, self.hit)
    
    def draw_debug(self):
        """Draw hit area for debugging"""
        rl.draw_rectangle_lines_ex(
            self.hit, 2, rl.Color(255, 0, 0, 128)
        )
```

---

## 7. Font Rendering Considerations

### 7.1 Low PPI Font Issues

At 170 PPI (1024x600 7-inch), fonts can appear:
- **Jagged** at small sizes (< 20px)
- **Pixelated** with thin strokes
- **Hard to read** at distance

### 7.2 Font Solutions

```python
# system/ui/lib/fonts.py

import pyray as rl

class FontManager:
    """Font loading with hinting for low PPI displays"""
    
    def __init__(self):
        self.ppi = ui_scaler.ppi
        self.use_hinting = self.ppi < 200  # Enable for 7-inch displays
        
    def load_font(self, path: str, size: int) -> rl.Font:
        """Load font with appropriate filtering"""
        font = rl.load_font_ex(path, size, None, 0)
        
        if self.use_hinting:
            # Use trilinear filtering for smoother fonts
            rl.set_texture_filter(
                font.texture, 
                rl.TextureFilter.TEXTURE_FILTER_TRILINEAR
            )
        
        return font
    
    def get_rendered_font_size(self, intended_mm: float) -> int:
        """Get pixel font size that renders at intended physical size"""
        px = ui_scaler.px(intended_mm)
        
        # Add extra pixels for low PPI displays to maintain readability
        if self.ppi < 200:
            px = int(px * 1.2)  # 20% larger for readability
        
        return px

# Font sizes for 7-inch 1024x600 (170 PPI)
FONT_SIZES_7INCH = {
    'caption': 24,      # ~3.5mm
    'body': 32,         # ~4.8mm  
    'heading': 44,      # ~6.5mm
    'title': 60,        # ~9mm
    'display': 88,      # ~13mm
}
```

---

## 8. EOP Parameters for Display

```cpp
// Add to common/params_keys.h

// Display configuration (physical)
{"EOPDisplayWidth", {PERSISTENT, INT, "1024"}},
{"EOPDisplayHeight", {PERSISTENT, INT, "600"}},
{"EOPDisplayPPI", {PERSISTENT, FLOAT, "170.0"}},
{"EOPDisplayDiagonal", {PERSISTENT, FLOAT, "7.0"}},  // inches

// UI Scaling
{"EOPUIScaleMode", {PERSISTENT, STRING, "physical"}},  // "physical" or "pixel"
{"EOPUIFontScale", {PERSISTENT, FLOAT, "1.0"}},        // Additional font scaling
{"EOPUIButtonScale", {PERSISTENT, FLOAT, "1.0"}},      // Button size scaling
{"EOPUITouchMinSize", {PERSISTENT, FLOAT, "12.0"}},    // Minimum touch target (mm)

// Accessibility
{"EOPUIHighContrast", {PERSISTENT, BOOL, "0"}},
{"EOPUILargeText", {PERSISTENT, BOOL, "0"}},
```

---

## 9. Testing Checklist

### 9.1 Visual Tests

- [ ] All buttons ≥ 12mm physical size
- [ ] Text readable from 50cm distance
- [ ] No font rendering artifacts
- [ ] Touch targets aligned with visual elements
- [ ] Layout doesn't clip at edges

### 9.2 Touch Tests

- [ ] All buttons easily tappable
- [ ] No accidental touches on adjacent elements
- [ ] Slider handles grabbable
- [ ] Scroll areas have sufficient friction

### 9.3 Aspect Ratio Tests

- [ ] 1024x600: Layout uses vertical space appropriately
- [ ] Elements don't overlap at edges

---

## 10. Migration Guide

### From Comma 3X to 7-inch DSI

1. **Update display detection** in `hardware.py`
2. **Apply scaling profile** in UI initialization
3. **Test all touch targets** for physical size
4. **Adjust layouts** for 16:10 aspect ratio
5. **Increase font sizes** for readability
6. **Verify touch registration** across entire screen

### Code Changes Required

```python
# Before (Comma 3X only)
button = rl.Rectangle(100, 100, 200, 100)  # pixels

# After (Adaptive)
button = ui_scaler.button_rect(10, 10, 20, 12)  # mm
```

---

## 11. References

- [Android Touch Target Guidelines](https://developer.android.com/guide/topics/ui/controls/button)
- [Apple Human Interface Guidelines - Touch Targets](https://developer.apple.com/design/human-interface-guidelines/touch-targets)
- [Material Design - Touch & Click Targets](https://m3.material.io/foundations/accessible-design/touch-targets)
- [Raylib Font Loading](https://www.raylib.com/cheatsheet/cheatsheet.html)

---

## 12. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Physical scaling formulas | ✅ Design | mm_to_px conversion |
| Font size profiles | ✅ Design | Per-display-type sizes |
| Touch target sizing | ✅ Design | 12mm minimum guideline |
| Raylib integration | ✅ Design | AdaptiveButton widget |
| Qt stylesheet adaptations | ✅ Design | 7-inch specific CSS |
| Aspect ratio handling | ✅ Design | 16:10 vs 2:1 layouts |
| EOP parameters | ✅ Design | Display config params |
| Testing checklist | ✅ Design | Visual/touch tests |

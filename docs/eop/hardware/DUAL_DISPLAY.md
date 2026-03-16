# Design Document: Dual Display Support (DSI + HDMI)

> **Primary Display:** 7-inch DSI LCD (1024x600) - ADAS UI  
> **Secondary Display:** HDMI (1920x1080 or auto-detected) - Debug/Terminal  
> **Platform:** RK3588 / LubanCat-5  
> **Use Case:** Primary driving UI + debugging/development terminal  

---

## 1. Objective

Support simultaneous dual-display output where:
- **DSI** (7-inch): Primary ADAS driving interface (EOP UI)
- **HDMI** (external monitor): Debug terminal, logging, development tools, rear passenger entertainment

---

## 2. Hardware Architecture

### 2.1 RK3588 Display Controller

```
┌─────────────────────────────────────────────────────────────────┐
│                    RK3588 VOP (Video Output Processor)          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌──────────────────────────────────────────────────────┐     │
│   │                 VOP2 (Display Controller)             │     │
│   │                                                      │     │
│   │   ┌──────────┐  ┌──────────┐  ┌──────────┐          │     │
│   │   │  Layer0  │  │  Layer1  │  │  Layer2  │          │     │
│   │   │ (Primary)│  │ (Overlay)│  │ (Cursor) │          │     │
│   │   └────┬─────┘  └────┬─────┘  └────┬─────┘          │     │
│   │        └──────────────┴──────────────┘               │     │
│   │                      │                               │     │
│   │                 ┌────┴────┐                          │     │
│   │                 │ Composer│                          │     │
│   │                 └────┬────┘                          │     │
│   │                      │                               │     │
│   │   ┌──────────────────┼──────────────────┐            │     │
│   │   │                  │                  │            │     │
│   │   ▼                  ▼                  ▼            │     │
│   │ ┌──────┐        ┌──────┐        ┌──────┐            │     │
│   │ │ VP0  │        │ VP1  │        │ VP2  │            │     │
│   │ │(HDMI)│        │(DSI0)│        │(DSI1)│            │     │
│   │ └──┬───┘        └──┬───┘        └──┬───┘            │     │
│   │    │               │               │                │     │
│   └────┼───────────────┼───────────────┼────────────────┘     │
│        │               │               │                       │
│        ▼               ▼               ▼                       │
│    ┌────────┐     ┌────────┐     ┌────────┐                   │
│    │  HDMI  │     │  DSI0  │     │  DSI1  │                   │
│    │ Output │     │ Output │     │ Output │                   │
│    └────────┘     └────────┘     └────────┘                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Video Port (VP) Assignment

| Video Port | Output | Resolution | Use Case |
|------------|--------|------------|----------|
| **VP0** | HDMI0 | 1920x1080@60Hz | Debug terminal / Rear display |
| **VP1** | DSI0 | 1024x600@60Hz | Primary ADAS UI |
| **VP2** | DSI1 | Optional | Secondary camera view |
| **VP3** | - | - | Available for expansion |

### 2.3 LubanCat-5 Display Routing

```
┌─────────────────────────────────────────────────────────────┐
│                    LubanCat-5 BTB                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   Front Side (Component)                                    │
│   ┌─────────────────────────────────────────────────────┐  │
│   │  DSI0 (30-pin FPC)                                  │  │
│   │  └─► Primary Display (7-inch LCD)                   │  │
│   │     - EOP UI (openpilot interface)                  │  │
│   │     - Touch-enabled                                 │  │
│   │     - ADAS controls, alerts, navigation             │  │
│   └─────────────────────────────────────────────────────┘  │
│                                                              │
│   ┌─────────────────────────────────────────────────────┐  │
│   │  DSI1 (30-pin FPC) - Optional                       │  │
│   │  └─► Secondary camera display / Passenger UI        │  │
│   └─────────────────────────────────────────────────────┘  │
│                                                              │
│   Back Side (Connectors)                                    │
│   ┌─────────────────────────────────────────────────────┐  │
│   │  HDMI0 (Full-size HDMI)                             │  │
│   │  └─► Debug Terminal / Development Monitor           │  │
│   │     - Serial console output                         │  │
│   │     - System logs                                   │  │
│   │     - Python REPL / SSH terminal                    │  │
│   │     - Qt debug window                               │  │
│   └─────────────────────────────────────────────────────┘  │
│                                                              │
│   ┌─────────────────────────────────────────────────────┐  │
│   │  HDMI1 (Mini HDMI) - Optional                       │  │
│   │  └─► Rear passenger entertainment / Status display  │  │
│   └─────────────────────────────────────────────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Device Tree Configuration

### 3.1 Dual Display DTS Overlay

```dts
// rk3588-lubancat-5-dual-display-overlay.dts

/dts-v1/;
/plugin/;

#include <dt-bindings/clock/rk3588-cru.h>

/ {
    fragment@0 {
        target = <&hdmi0>;
        __overlay__ {
            status = "okay";
            // Enable HDMI0 at 1080p60
            // Auto-detect EDID for monitor capabilities
        };
    };

    fragment@1 {
        target = <&hdmi0_in_vp0>;
        __overlay__ {
            status = "okay";
        };
    };

    fragment@2 {
        target = <&route_hdmi0>;
        __overlay__ {
            status = "okay";
            connect = <&vp0_out_hdmi0>;
        };
    };

    fragment@3 {
        target = <&hdptxphy_hdmi0>;
        __overlay__ {
            status = "okay";
        };
    };

    // DSI0 for primary display (7-inch)
    fragment@4 {
        target = <&dsi0>;
        __overlay__ {
            status = "okay";
        };
    };

    fragment@5 {
        target = <&dsi0_in_vp1>;
        __overlay__ {
            status = "okay";
        };
    };

    fragment@6 {
        target = <&mipi_dcphy0>;
        __overlay__ {
            status = "okay";
        };
    };

    // Add 7-inch panel configuration (from DSI_DISPLAY.md)
    fragment@7 {
        target = <&dsi0>;
        __overlay__ {
            panel@0 {
                status = "okay";
                // 1024x600 timing (refer to DSI_DISPLAY.md)
            };
        };
    };
};
```

### 3.2 uEnv.txt Configuration

```bash
# /boot/uEnv/uEnv.txt

# Dual Display Configuration (DSI0 + HDMI0)

# HDMI0 on VP0 - Debug Terminal (1920x1080)
dtoverlay=/dtb/overlay/rk3588-lubancat-5-hdmi0-vp2-overlay.dtbo

# DSI0 on VP1 - Primary ADAS UI (1024x600)
dtoverlay=/dtb/overlay/rk3588-lubancat-5-v2-dsi0-vp2-1024x600-overlay.dtbo

# Enable both displays
# Note: VP assignments are fixed in hardware
```

---

## 4. Software Architecture

### 4.1 Display Manager Daemon

```python
# system/displayd/displayd.py

#!/usr/bin/env python3
"""Display Manager - Handles dual display setup"""

import os
import subprocess
from dataclasses import dataclass
from typing import Optional, List

from openpilot.common.params import Params
from openpilot.common.realtime import Ratekeeper
from openpilot.common.swaglog import cloudlog

@dataclass
class Display:
    name: str
    connector: str      # e.g., "DSI-1", "HDMI-A-1"
    resolution: tuple   # (width, height)
    primary: bool       # Is this the main ADAS display?
    enabled: bool
    
class DisplayD:
    """Display management daemon for multi-output support"""
    
    def __init__(self):
        self.params = Params()
        self.displays: List[Display] = []
        self.rk = Ratekeeper(1)  # 1 Hz
        
        # Display configuration from params
        self.enable_hdmi_debug = self.params.get_bool("EOPDisplayHDMIEnabled")
        self.hdmi_mode = self.params.get("EOPDisplayHDMIMode", "debug")  # debug, mirror, extend
        
    def detect_displays(self) -> List[Display]:
        """Detect connected displays via DRM"""
        displays = []
        
        try:
            # Use drm_info or parse /sys/class/drm
            result = subprocess.run(
                ["drm_info", "-j"],
                capture_output=True,
                text=True,
                timeout=5
            )
            # Parse DRM info to find connected displays
            # ... parsing logic ...
            
        except Exception as e:
            cloudlog.error(f"Failed to detect displays: {e}")
            
        # Fallback: Check sysfs
        drm_path = "/sys/class/drm"
        for card in os.listdir(drm_path):
            if card.startswith("card") and "-" in card:
                status_file = os.path.join(drm_path, card, "status")
                if os.path.exists(status_file):
                    with open(status_file) as f:
                        status = f.read().strip()
                        if status == "connected":
                            # Parse connector name
                            connector = card.split("-")[1]
                            displays.append(self._create_display(connector))
        
        return displays
    
    def _create_display(self, connector: str) -> Display:
        """Create Display object from connector name"""
        if "DSI" in connector:
            return Display(
                name="Primary ADAS",
                connector=connector,
                resolution=(1024, 600),
                primary=True,
                enabled=True
            )
        elif "HDMI" in connector:
            return Display(
                name="Debug Terminal",
                connector=connector,
                resolution=(1920, 1080),
                primary=False,
                enabled=self.enable_hdmi_debug
            )
        else:
            return Display(
                name=f"Unknown {connector}",
                connector=connector,
                resolution=(1920, 1080),
                primary=False,
                enabled=False
            )
    
    def configure_displays(self):
        """Configure display outputs"""
        for display in self.displays:
            if not display.enabled:
                self._disable_display(display)
                continue
                
            if display.primary:
                self._configure_primary(display)
            else:
                self._configure_secondary(display)
    
    def _configure_primary(self, display: Display):
        """Configure primary ADAS display (DSI)"""
        # Primary display gets the main Qt UI
        cloudlog.info(f"Configuring primary display: {display.name}")
        
        # Set environment variables for UI
        os.environ["QT_QPA_EGLFS_PHYSICAL_WIDTH"] = str(display.resolution[0])
        os.environ["QT_QPA_EGLFS_PHYSICAL_HEIGHT"] = str(display.resolution[1])
        os.environ["EOP_DISPLAY_PRIMARY"] = display.connector
        
    def _configure_secondary(self, display: Display):
        """Configure secondary HDMI display"""
        cloudlog.info(f"Configuring secondary display: {display.name}")
        
        if self.hdmi_mode == "debug":
            self._setup_debug_terminal(display)
        elif self.hdmi_mode == "mirror":
            self._setup_mirror(display)
        elif self.hdmi_mode == "extend":
            self._setup_extended_display(display)
    
    def _setup_debug_terminal(self, display: Display):
        """Setup HDMI as debug terminal"""
        # Launch terminal on HDMI
        subprocess.Popen([
            "conspy",  # or "fbterm", "kmscube" with terminal
            "--resolution", f"{display.resolution[0]}x{display.resolution[1]}",
            "--device", f"/dev/dri/{display.connector.lower()}"
        ])
        
        # Alternative: Use kmscon or launch Qt terminal window
        os.environ["EOP_DISPLAY_DEBUG"] = display.connector
        
    def _setup_mirror(self, display: Display):
        """Mirror primary display to HDMI"""
        # Use DRM leasing or compositor mirroring
        subprocess.run([
            "modetest", "-M", "rockchip",
            "-s", f"{display.connector}@{display.resolution[0]}x{display.resolution[1]}"
        ])
        
    def _setup_extended_display(self, display: Display):
        """Extended desktop mode"""
        # X11-style extended desktop (requires X or Wayland)
        # For bare framebuffer, use separate framebuffer devices
        pass
    
    def run(self):
        """Main daemon loop"""
        cloudlog.info("DisplayD starting...")
        
        while True:
            # Detect displays
            new_displays = self.detect_displays()
            
            # Check for changes
            if new_displays != self.displays:
                cloudlog.info("Display configuration changed")
                self.displays = new_displays
                self.configure_displays()
            
            self.rk.keep_time()

def main():
    daemon = DisplayD()
    daemon.run()

if __name__ == "__main__":
    main()
```

---

## 5. Debug Terminal Implementation

### 5.1 Terminal Launcher

```python
# system/displayd/terminal.py

#!/usr/bin/env python3
"""Debug terminal for HDMI display"""

import os
import pty
import select
import subprocess
import threading
import termios
import tty

class DebugTerminal:
    """Virtual terminal for HDMI debug output"""
    
    def __init__(self, device: str = "/dev/tty1", resolution: tuple = (1920, 1080)):
        self.device = device
        self.resolution = resolution
        self.master_fd = None
        self.slave_fd = None
        self.running = False
        
    def start(self):
        """Start debug terminal on HDMI"""
        self.running = True
        
        # Create pseudo-terminal
        self.master_fd, self.slave_fd = pty.openpty()
        
        # Configure terminal
        old_tty = termios.tcgetattr(self.slave_fd)
        tty.setraw(self.slave_fd)
        
        # Start shell on slave side
        shell = os.environ.get("SHELL", "/bin/bash")
        self.shell_proc = subprocess.Popen(
            [shell],
            stdin=self.slave_fd,
            stdout=self.slave_fd,
            stderr=self.slave_fd,
            preexec_fn=self._set_terminal_size
        )
        
        # Start output threads
        threading.Thread(target=self._read_output, daemon=True).start()
        threading.Thread(target=self._handle_input, daemon=True).start()
        
    def _set_terminal_size(self):
        """Set terminal size based on resolution"""
        # Calculate rows/cols based on 8x16 font
        cols = self.resolution[0] // 8
        rows = self.resolution[1] // 16
        
        # Set terminal size via ioctl
        import struct
        import fcntl
        
        TIOCSWINSZ = 0x5414
        size = struct.pack('HHHH', rows, cols, 0, 0)
        fcntl.ioctl(self.slave_fd, TIOCSWINSZ, size)
        
    def _read_output(self):
        """Read output from PTY and display"""
        while self.running:
            try:
                ready, _, _ = select.select([self.master_fd], [], [], 0.1)
                if ready:
                    data = os.read(self.master_fd, 1024)
                    # Output to framebuffer/console
                    os.write(1, data)  # Or write to specific framebuffer
            except Exception as e:
                print(f"Terminal read error: {e}")
                
    def _handle_input(self):
        """Handle keyboard input"""
        # Input handling for terminal
        pass
        
    def stop(self):
        """Stop terminal"""
        self.running = False
        if self.shell_proc:
            self.shell_proc.terminate()
        os.close(self.master_fd)
        os.close(self.slave_fd)

# Alternative: Use kmscon (modern KMS console)
def start_kmscon(display: str):
    """Start kmscon on specified display"""
    subprocess.Popen([
        "kmscon",
        "--drm", f"--drm-device={display}",
        "--no-switchvt",  # Don't switch VT, stay in background
        "--login",  "/bin/login",
        "--font-size", "12"
    ])
```

### 5.2 Qt Debug Window

```cpp
// selfdrive/ui/qt/debug/debug_window.cc

#include "selfdrive/ui/qt/debug/debug_window.h"

#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QTextEdit>
#include <QPushButton>
#include <QComboBox>

DebugWindow::DebugWindow(QWidget *parent) : QMainWindow(parent) {
  // This window goes to HDMI display
  setWindowTitle("EOP Debug Terminal");
  resize(1920, 1080);
  
  auto *central = new QWidget(this);
  auto *layout = new QVBoxLayout(central);
  
  // Log viewer
  logViewer = new QTextEdit(this);
  logViewer->setReadOnly(true);
  logViewer->setStyleSheet(R"(
    QTextEdit {
      background-color: #1a1a1a;
      color: #00ff00;
      font-family: "Monospace";
      font-size: 14px;
      padding: 10px;
    }
  )");
  layout->addWidget(logViewer);
  
  // Control bar
  auto *controls = new QHBoxLayout();
  
  auto *clearBtn = new QPushButton("Clear", this);
  connect(clearBtn, &QPushButton::clicked, logViewer, &QTextEdit::clear);
  controls->addWidget(clearBtn);
  
  auto *filterCombo = new QComboBox(this);
  filterCombo->addItems({"All", "ERROR", "WARNING", "INFO", "DEBUG"});
  controls->addWidget(filterCombo);
  
  auto *captureBtn = new QPushButton("Start CAN Capture", this);
  connect(captureBtn, &QPushButton::clicked, this, &DebugWindow::startCanCapture);
  controls->addWidget(captureBtn);
  
  controls->addStretch();
  layout->addLayout(controls);
  
  setCentralWidget(central);
  
  // Start log tailing
  startLogTailing();
}

void DebugWindow::startLogTailing() {
  // Tail system logs
  logProcess = new QProcess(this);
  logProcess->setProcessChannelMode(QProcess::MergedChannels);
  
  connect(logProcess, &QProcess::readyReadStandardOutput, [this]() {
    QString output = logProcess->readAllStandardOutput();
    logViewer->append(output.trimmed());
    // Auto-scroll to bottom
    logViewer->verticalScrollBar()->setValue(
      logViewer->verticalScrollBar()->maximum()
    );
  });
  
  // Tail EOP logs
  logProcess->start("journalctl", QStringList{
    "-u", "openpilot",
    "-f",
    "--no-hostname",
    "-o", "short"
  });
}

void DebugWindow::moveToDisplay(const QString &display) {
  // Move window to specified display
  QScreen *targetScreen = nullptr;
  for (QScreen *screen : QGuiApplication::screens()) {
    if (screen->name().contains(display)) {
      targetScreen = screen;
      break;
    }
  }
  
  if (targetScreen) {
    setScreen(targetScreen);
    move(targetScreen->geometry().topLeft());
    showFullScreen();
  }
}
```

---

## 6. Window Management Modes

### 6.1 Mode Selection

| Mode | Description | Use Case |
|------|-------------|----------|
| **Debug** | HDMI shows terminal/logs | Development, debugging issues |
| **Mirror** | HDMI mirrors DSI exactly | Demonstrations, external viewing |
| **Extend** | HDMI shows different content | Rear passenger display, separate controls |
| **Off** | HDMI disabled | Normal driving, power saving |

### 6.2 Mode Implementation

```python
# system/displayd/modes.py

class DisplayMode:
    """Base class for display modes"""
    
    def setup(self, displays):
        raise NotImplementedError
        
    def teardown(self):
        raise NotImplementedError

class DebugMode(DisplayMode):
    """Debug terminal on HDMI"""
    
    def setup(self, displays):
        dsi = [d for d in displays if d.primary][0]
        hdmi = [d for d in displays if not d.primary][0]
        
        # DSI: EOP UI
        launch_ui_on(dsi)
        
        # HDMI: Debug terminal
        launch_terminal_on(hdmi)
        
    def teardown(self):
        kill_terminal()

class MirrorMode(DisplayMode):
    """Mirror DSI to HDMI"""
    
    def setup(self, displays):
        # Use DRM plane mirroring
        subprocess.run([
            "drm_mirror",
            "--source", "DSI-1",
            "--target", "HDMI-A-1"
        ])
        
class ExtendMode(DisplayMode):
    """Extended desktop"""
    
    def setup(self, displays):
        # Launch UI on both displays
        dsi = [d for d in displays if d.primary][0]
        hdmi = [d for d in displays if not d.primary][0]
        
        # Primary UI on DSI
        launch_ui_on(dsi, "main")
        
        # Extended UI on HDMI (rear controls, media, etc.)
        launch_ui_on(hdmi, "extended")
```

---

## 7. EOP Parameters

```cpp
// common/params_keys.h

// Display configuration
{"EOPDisplayDualEnabled", {PERSISTENT, BOOL, "0"}},
{"EOPDisplayHDMIMode", {PERSISTENT, STRING, "debug"}},  // debug, mirror, extend, off
{"EOPDisplayHDMIResolution", {PERSISTENT, STRING, "1920x1080@60"}},

// Debug terminal settings
{"EOPDebugTerminalEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPDebugAutostart", {PERSISTENT, BOOL, "0"}},  // Start terminal on boot
{"EOPDebugLogLevel", {PERSISTENT, STRING, "INFO"}},

// Rear display settings (if used)
{"EOPRearDisplayEnabled", {PERSISTENT, BOOL, "0"}},
{"EOPRearDisplayContent", {PERSISTENT, STRING, "media"}},  // media, navigation, camera
```

---

## 8. Usage Examples

### 8.1 Development/Debugging

```bash
# Start with HDMI debug terminal
$ export EOP_DISPLAY_MODE=debug
$ ./launch_openpilot.sh

# On HDMI monitor:
# - See system logs in real-time
# - Python REPL for debugging
# - CAN message monitoring
```

### 8.2 Mirror Mode (Demo)

```bash
# Mirror UI to HDMI for external viewing
$ export EOP_DISPLAY_MODE=mirror
$ ./launch_openpilot.sh

# Projector/big screen shows same as 7-inch
```

### 8.3 Rear Entertainment

```bash
# Extended mode for rear passengers
$ export EOP_DISPLAY_MODE=extend
$ ./launch_openpilot.sh

# 7-inch: Driver ADAS UI
# HDMI (rear): Media player, navigation view
```

---

## 9. Testing

### 9.1 Display Detection

```bash
# Check DRM status
cat /sys/kernel/debug/dri/0/state

# List connectors
ls /sys/class/drm/

# Check connection status
cat /sys/class/drm/card0-HDMI-A-1/status  # Should show "connected"
cat /sys/class/drm/card0-DSI-1/status     # Should show "connected"

# Test with modetest
modetest -M rockchip -s HDMI-A-1:1920x1080
```

### 9.2 Dual Display Verification

```bash
# Check both displays are active
$ kmscon --list-displays
# Should show:
# - DSI-1: 1024x600
# - HDMI-A-1: 1920x1080

# Check framebuffer devices
$ ls /dev/fb*
# /dev/fb0 (DSI)
# /dev/fb1 (HDMI) - if available
```

---

## 10. Troubleshooting

| Issue | Solution |
|-------|----------|
| HDMI not detected | Check cable, verify `status` file shows "connected" |
| Wrong resolution | Use `video=HDMI-A-1:1920x1080@60` kernel parameter |
| DSI turns off when HDMI connected | Check power supply (dual display draws more power) |
| Touch not working | Verify touch is mapped to DSI, not HDMI |
| Lag on mirror mode | Reduce HDMI resolution or use hardware overlay |

---

## 11. References

- [DRM/KMS Overview](https://dri.freedesktop.org/docs/drm/gpu/drm-kms.html)
- [RK3588 TRM - VOP Chapter](https://www.rockchip.fr)
- [LubanCat Display Docs](https://doc.embedfire.com/linux/rk3588/quick_start/)
- [kmscon - KMS Console](https://github.com/dvdhrm/kmscon)

---

## 12. Tracking Status

| Component | Status | Note |
|-----------|--------|------|
| Device Tree overlay | ⏳ Design | Dual display DTS |
| DisplayD daemon | ⏳ Design | Display manager |
| Debug terminal | ⏳ Design | kmscon or custom |
| Qt debug window | ⏳ Design | Log viewer |
| Mode switching | ⏳ Design | Debug/Mirror/Extend |
| Auto-detection | ⏳ Design | Hotplug support |
| Documentation | ✅ Done | This document |

# Design Document: Bluetooth Connection Management (WiFi-Style)

> **Category:** Connectivity Service  
> **Pattern:** Follows WiFiManager/Networking UI pattern  
> **Interface:** BlueZ D-Bus (Classic BR/EDR + BLE)  
> **GUI:** Qt-based settings panel  

---

## 1. Objective

Implement Bluetooth device discovery, pairing, and connection management following the same UI/UX pattern as WiFi settings. This provides users with a familiar interface for managing Bluetooth accessories (phones, OBD adapters, navigation devices).

---

## 2. Architecture Overview

### 2.1 System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        EOP System                                   │
│                                                                     │
│  ┌─────────────────────┐        ┌───────────────────────────────┐  │
│  │   SettingsWindow    │        │       system/bluetoothd/      │  │
│  │  ┌───────────────┐  │        │  ┌─────────────────────────┐  │  │
│  │  │  NetworkPanel │  │        │  │    BluetoothDaemon      │  │  │
│  │  │  (existing)   │  │        │  │   ┌─────────────────┐   │  │  │
│  │  └───────────────┘  │        │  │   │ GATT Services   │   │  │  │
│  │  ┌───────────────┐  │        │  │   │ - ELM327        │   │  │  │
│  │  │ BluetoothPanel│  │◄───────┼──┼──►│ - Telemetry     │   │  │  │
│  │  │   (NEW)       │  │  D-Bus │  │   │ - NAVD          │   │  │  │
│  │  └───────────────┘  │        │  │   └─────────────────┘   │  │  │
│  │  ┌───────────────┐  │        │  │   ┌─────────────────┐   │  │  │
│  │  │  DevicePanel  │  │        │  │   │ Classic Profile │   │  │  │
│  │  │   (NEW)       │  │        │  │   │ - Pairing       │   │  │  │
│  │  └───────────────┘  │        │  │   │ - Connection    │   │  │  │
│  └─────────────────────┘        │  │   └─────────────────┘   │  │  │
│           │                     │  └─────────────────────────┘  │  │
│           │ Qt Signals          │             │                 │  │
│           ▼                     │             ▼ D-Bus           │  │
│  ┌─────────────────────┐        │    ┌──────────────────┐       │  │
│  │  BluetoothManager   │◄───────┼────┤    BlueZ         │       │  │
│  │  (selfdrive/ui/qt)  │        │    │  bluetoothd      │       │  │
│  └─────────────────────┘        │    └──────────────────┘       │  │
│                                 └───────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Component Mapping (WiFi → Bluetooth)

| WiFi Component | Bluetooth Equivalent | Purpose |
|----------------|---------------------|---------|
| `WifiManager` | `BluetoothManager` | D-Bus interface to backend |
| `Networking` | `BluetoothPanel` | Main settings panel |
| `WifiUI` | `BluetoothDeviceList` | Device list widget |
| `Network` struct | `BluetoothDevice` struct | Device info container |
| `AdvancedNetworking` | `BluetoothAdvanced` | Advanced settings |
| `wpa_supplicant` | `BlueZ` | Backend service |

---

## 3. Data Structures

### 3.1 Bluetooth Device Structure

```cpp
// selfdrive/ui/qt/network/bluetooth_manager.h

enum class BluetoothDeviceType {
  UNKNOWN,
  PHONE,           // Mobile phone (HFP, PAN)
  OBD_ADAPTER,     // ELM327, OBDLink (SPP)
  NAVIGATION,      // HERE device, GPS (SPP)
  HEADSET,         // Audio headset (HFP, A2DP)
  COMPUTER,        // Laptop/Desktop
  EOP_DEVICE,      // Another EOP unit (custom service)
  OTHER
};

enum class BluetoothProfile {
  NONE      = 0x0000,
  SPP       = 0x0001,   // Serial Port (OBD, NAV)
  HFP       = 0x0002,   // Hands-Free (voice)
  A2DP      = 0x0004,   // Audio streaming
  PAN       = 0x0008,   // Network sharing
  HID       = 0x0010,   // Keyboard/Mouse
  GATT      = 0x0020,   // BLE services
  EOP_SVC   = 0x0040    // Custom EOP service
};

enum class BluetoothConnectionState {
  DISCONNECTED,
  CONNECTING,
  CONNECTED,
  DISCONNECTING,
  PAIRING,
  PAIRED_DISCONNECTED
};

struct BluetoothDevice {
  QString address;              // MAC address (AA:BB:CC:DD:EE:FF)
  QString name;                 // Device name
  QString alias;                // User-defined alias
  int rssi;                     // Signal strength (-100 to 0)
  bool paired;                  // Is device paired?
  bool trusted;                 // Is device trusted?
  bool blocked;                 // Is device blocked?
  BluetoothConnectionState state;
  BluetoothDeviceType type;
  int profiles;                 // Bitmask of BluetoothProfile
  QString icon;                 // BlueZ icon name
  QString devicePath;           // D-Bus object path
  QDateTime lastSeen;           // Last discovery time
  
  // Helper methods
  bool isConnectable() const;
  bool requiresPairing() const;
  QString typeString() const;
  QString stateString() const;
};
```

---

## 4. Bluetooth Manager (Backend)

### 4.1 Class Definition

```cpp
// selfdrive/ui/qt/network/bluetooth_manager.h

#pragma once

#include <QObject>
#include <QMap>
#include <QTimer>
#include <QtDBus>

#include "selfdrive/ui/qt/network/bluetooth_types.h"

#define BLUEZ_SERVICE "org.bluez"
#define BLUEZ_ADAPTER_PATH "/org/bluez/hci0"
#define BLUEZ_ADAPTER_IFACE "org.bluez.Adapter1"
#define BLUEZ_DEVICE_IFACE "org.bluez.Device1"
#define BLUEZ_AGENT_IFACE "org.bluez.Agent1"
#define DBUS_OBJECT_MANAGER "org.freedesktop.DBus.ObjectManager"
#define DBUS_PROPERTIES "org.freedesktop.DBus.Properties"

class BluetoothManager : public QObject {
  Q_OBJECT

public:
  explicit BluetoothManager(QObject *parent = nullptr);
  ~BluetoothManager();

  // Lifecycle
  void start();
  void stop();
  bool isRunning() const { return scanning || !adapterPath.isEmpty(); }

  // Device discovery
  void startDiscovery();
  void stopDiscovery();
  bool isDiscovering() const { return scanning; }
  void refreshDevices();

  // Device operations
  void pairDevice(const QString &address);
  void unpairDevice(const QString &address);
  void connectDevice(const QString &address);
  void disconnectDevice(const QString &address);
  void trustDevice(const QString &address, bool trusted = true);
  void blockDevice(const QString &address, bool blocked = true);

  // Adapter control
  void setPowered(bool powered);
  bool isPowered() const;
  void setDiscoverable(bool discoverable);
  bool isDiscoverable() const;
  void setPairable(bool pairable);
  bool isPairable() const;

  // Data access
  QList<BluetoothDevice> getDevices() const;
  QList<BluetoothDevice> getDevicesByType(BluetoothDeviceType type) const;
  QList<BluetoothDevice> getPairedDevices() const;
  QList<BluetoothDevice> getConnectedDevices() const;
  BluetoothDevice getDevice(const QString &address) const;
  bool hasDevice(const QString &address) const;

  // Local adapter info
  QString getAdapterName() const;
  QString getAdapterAddress() const;

signals:
  void deviceDiscovered(const BluetoothDevice &device);
  void deviceUpdated(const BluetoothDevice &device);
  void deviceRemoved(const QString &address);
  void discoveryChanged(bool active);
  void pairingStarted(const QString &address);
  void pairingSucceeded(const QString &address);
  void pairingFailed(const QString &address, const QString &error);
  void connectionStateChanged(const QString &address, BluetoothConnectionState state);
  void adapterStateChanged(bool powered);
  void error(const QString &message);

private slots:
  void onInterfacesAdded(const QDBusObjectPath &path, const QVariantMap &interfaces);
  void onInterfacesRemoved(const QDBusObjectPath &path, const QStringList &interfaces);
  void onPropertiesChanged(const QString &interface, const QVariantMap &changed, const QStringList &invalidated);
  void onDevicePropertiesChanged(const QString &interface, const QVariantMap &changed, const QStringList &invalidated);
  void onDiscoveryTimeout();

private:
  QString adapterPath;
  QMap<QString, BluetoothDevice> devices;  // Key: MAC address
  QTimer discoveryTimer;
  bool scanning = false;
  
  // D-Bus helpers
  void initAdapter();
  void setupSignalHandlers();
  BluetoothDevice parseDevice(const QString &path, const QVariantMap &properties);
  BluetoothDeviceType classifyDevice(const QVariantMap &properties);
  BluetoothConnectionState parseConnectionState(const QVariantMap &properties);
  void updateDeviceProperty(const QString &address, const QString &property, const QVariant &value);
  
  // D-Bus calls
  QVariantMap getAdapterProperties();
  QVariantMap getDeviceProperties(const QString &devicePath);
  void callDeviceMethod(const QString &address, const QString &method);
};
```

### 4.2 Implementation Key Points

```cpp
// selfdrive/ui/qt/network/bluetooth_manager.cc (excerpt)

void BluetoothManager::start() {
  initAdapter();
  setupSignalHandlers();
  refreshDevices();
  startDiscovery();
  discoveryTimer.start(30000);  // Refresh every 30s
}

void BluetoothManager::pairDevice(const QString &address) {
  if (!devices.contains(address)) return;
  
  auto &device = devices[address];
  emit pairingStarted(address);
  
  // Create agent for PIN/passkey handling
  QDBusInterface deviceInterface(BLUEZ_SERVICE, device.devicePath, 
                                  BLUEZ_DEVICE_IFACE, QDBusConnection::systemBus());
  
  // Async pair call
  QDBusPendingCall call = deviceInterface.asyncCall("Pair");
  QDBusPendingCallWatcher *watcher = new QDBusPendingCallWatcher(call, this);
  
  connect(watcher, &QDBusPendingCallWatcher::finished, this, 
          [this, address](QDBusPendingCallWatcher *w) {
    QDBusPendingReply<> reply = *w;
    if (reply.isError()) {
      emit pairingFailed(address, reply.error().message());
    } else {
      // Auto-trust after successful pairing
      trustDevice(address, true);
      emit pairingSucceeded(address);
      // Auto-connect if it's a known device type
      connectDevice(address);
    }
    w->deleteLater();
  });
}

BluetoothDeviceType BluetoothManager::classifyDevice(const QVariantMap &properties) {
  QString name = properties.value("Name").toString().toLower();
  QStringList uuids;
  
  // Parse UUIDs
  QDBusArgument uuidsArg = properties.value("UUIDs").value<QDBusArgument>();
  uuidsArg.beginArray();
  while (!uuidsArg.atEnd()) {
    QString uuid;
    uuidsArg >> uuid;
    uuids.append(uuid.toLower());
  }
  uuidsArg.endArray();
  
  // Classify by name keywords
  if (name.contains("elm") || name.contains("obd") || name.contains("vgate")) {
    return BluetoothDeviceType::OBD_ADAPTER;
  }
  if (name.contains("here") || name.contains("tomtom") || name.contains("garmin")) {
    return BluetoothDeviceType::NAVIGATION;
  }
  if (name.contains("iphone") || name.contains("samsung") || name.contains("pixel")) {
    return BluetoothDeviceType::PHONE;
  }
  
  // Classify by UUIDs
  for (const QString &uuid : uuids) {
    if (uuid.contains("1101")) {  // SPP
      // SPP-only devices are likely OBD or navigation
      return BluetoothDeviceType::OBD_ADAPTER;
    }
    if (uuid.contains("111e")) {  // HFP
      return BluetoothDeviceType::PHONE;
    }
    if (uuid.contains("1108")) {  // A2DP
      return BluetoothDeviceType::HEADSET;
    }
  }
  
  return BluetoothDeviceType::OTHER;
}
```

---

## 5. GUI Components

### 5.1 Bluetooth Panel (Main Settings)

```cpp
// selfdrive/ui/qt/network/bluetooth_panel.h

#pragma once

#include <QFrame>
#include <QStackedLayout>
#include <QListWidget>

#include "selfdrive/ui/qt/network/bluetooth_manager.h"
#include "selfdrive/ui/qt/widgets/controls.h"

class BluetoothDeviceItem : public QFrame {
  Q_OBJECT
public:
  explicit BluetoothDeviceItem(const BluetoothDevice &device, QWidget *parent = nullptr);
  void updateDevice(const BluetoothDevice &device);
  
signals:
  void connectClicked(const QString &address);
  void disconnectClicked(const QString &address);
  void pairClicked(const QString &address);
  void unpairClicked(const QString &address);
  void forgetClicked(const QString &address);

private:
  BluetoothDevice device;
  QLabel *iconLabel;
  QLabel *nameLabel;
  QLabel *statusLabel;
  QPushButton *actionButton;
  QPushButton *menuButton;
};

class BluetoothPanel : public QFrame {
  Q_OBJECT

public:
  explicit BluetoothPanel(QWidget *parent = nullptr);
  
protected:
  void showEvent(QShowEvent *event) override;
  void hideEvent(QHideEvent *event) override;

private slots:
  void refreshDeviceList();
  void onDeviceClicked(const BluetoothDevice &device);
  void onPairingRequested(const QString &address);
  void onPairingFailed(const QString &address, const QString &error);
  void onConnectionStateChanged(const QString &address, BluetoothConnectionState state);
  void toggleBluetoothPower(bool enabled);
  void toggleDiscovery(bool active);

private:
  BluetoothManager *manager;
  
  // UI Elements
  ToggleControl *powerToggle;
  ToggleControl *discoveryToggle;
  ListWidget *deviceList;
  QLabel *statusLabel;
  QPushButton *scanButton;
  
  // State
  QMap<QString, BluetoothDeviceItem*> deviceItems;
  
  void setupUI();
  void updateStatus();
  void showPairingDialog(const QString &address);
  void showErrorDialog(const QString &title, const QString &message);
};
```

### 5.2 UI Layout (WiFi-Style)

```
┌────────────────────────────────────────────────────────────┐
│  Bluetooth                      [Back Button]              │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  🔵 Bluetooth Power                      [Toggle]  │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  🔍 Discoverable                         [Toggle]  │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  Paired Devices                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  📱 iPhone 13                    [Connected ✓]     │   │
│  │     Tap to disconnect                                  │
│  └────────────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────────────┐   │
│  │  🔧 ELM327 OBD                   [Paired]          │   │
│  │     Tap to connect                                     │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  Available Devices                  [🔄 Scan]              │
│  ┌────────────────────────────────────────────────────┐   │
│  │  📱 Samsung Galaxy S23           [Connect]         │   │
│  │     Signal: ▓▓▓▓▓▓▓░░░                               │
│  └────────────────────────────────────────────────────┘   │
│  ┌────────────────────────────────────────────────────┐   │
│  │  🗺️ HERE Navigator               [Pair]            │   │
│  │     Signal: ▓▓▓▓▓▓░░░░                               │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### 5.3 Settings Integration

```cpp
// In settings.cc - Add Bluetooth to network settings

SettingsWindow::SettingsWindow(QWidget *parent) : QFrame(parent) {
  // ... existing setup ...
  
  QList<QPair<QString, QWidget*>> panels = {
    {tr("Device"), device},
    {tr("Network"), networking},      // WiFi
    {tr("Bluetooth"), bluetooth},     // NEW - Bluetooth panel
    {tr("Toggles"), toggles},
    {tr("EOP"), eopPanel},
    {tr("Software"), software},
    {tr("Developer"), developer},
  };
  
  // ... rest of setup ...
}
```

---

## 6. Pairing Agent (Security)

### 6.1 Agent Implementation

```python
# system/bluetoothd/agent.py

import dbus
import dbus.service
from gi.repository import GLib

AGENT_INTERFACE = 'org.bluez.Agent1'
AGENT_PATH = '/org/bluez/EOPAgent'

class Rejected(dbus.DBusException):
    _dbus_error_name = 'org.bluez.Error.Rejected'

class Agent(dbus.service.Object):
    """BlueZ Agent for handling pairing requests"""
    
    def __init__(self, bus, path):
        super().__init__(bus, path)
        self.pending_requests = {}
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='os', out_signature='')
    def AuthorizeService(self, device, uuid):
        """Authorize a service connection"""
        print(f"AuthorizeService {device} {uuid}")
        # Auto-authorize known services
        if '1101' in uuid or '1108' in uuid:  # SPP or A2DP
            return
        raise Rejected('Service not authorized')
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='o', out_signature='s')
    def RequestPinCode(self, device):
        """Request PIN code (legacy pairing)"""
        print(f"RequestPinCode {device}")
        # For OBD adapters, use default PIN
        return '1234'
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='o', out_signature='u')
    def RequestPasskey(self, device):
        """Request passkey (numeric comparison)"""
        print(f"RequestPasskey {device}")
        # Return 0 to use default or UI will handle
        return dbus.UInt32(0)
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='oq', out_signature='')
    def DisplayPasskey(self, device, passkey, entered):
        """Display passkey to user"""
        print(f"DisplayPasskey {device} {passkey:06d} entered {entered}")
        # Emit signal to UI to display passkey
        self.PasskeyDisplay(device, f'{passkey:06d}')
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='os', out_signature='')
    def DisplayPinCode(self, device, pincode):
        """Display PIN code to user"""
        print(f"DisplayPinCode {device} {pincode}")
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='ou', out_signature='')
    def RequestConfirmation(self, device, passkey):
        """Request user confirmation of passkey"""
        print(f"RequestConfirmation {device} {passkey}")
        # Auto-confirm for trusted devices
        return
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='o', out_signature='')
    def RequestAuthorization(self, device):
        """Request authorization to pair"""
        print(f"RequestAuthorization {device}")
        return
    
    @dbus.service.method(AGENT_INTERFACE, in_signature='', out_signature='')
    def Cancel(self):
        """Cancel current request"""
        print('Cancel')
    
    # Signals
    @dbus.service.signal(AGENT_INTERFACE, signature='ss')
    def PasskeyDisplay(self, device, passkey):
        """Signal to UI to display passkey"""
        pass

def register_agent(bus):
    """Register agent with BlueZ"""
    manager = dbus.Interface(
        bus.get_object('org.bluez', '/org/bluez'),
        'org.bluez.AgentManager1'
    )
    
    agent = Agent(bus, AGENT_PATH)
    
    # Register with 'NoInputNoOutput' capability for headless operation
    # Or 'KeyboardDisplay' if we want UI prompts
    manager.RegisterAgent(AGENT_PATH, 'KeyboardDisplay')
    manager.RequestDefaultAgent(AGENT_PATH)
    
    return agent
```

---

## 7. EOP Parameters

```cpp
// common/params_keys.h

// Bluetooth settings
{"EOPBluetoothEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPBluetoothDiscoverable", {PERSISTENT, BOOL, "0"}},
{"EOPBluetoothPairable", {PERSISTENT, BOOL, "1"}},
{"EOPBluetoothAutoConnect", {PERSISTENT, BOOL, "1"}},

// Paired device list (JSON array)
{"EOPBluetoothPairedDevices", {PERSISTENT, STRING, "[]"}},

// Last connected device
{"EOPBluetoothLastDevice", {PERSISTENT, STRING, ""}},

// Device-specific settings (prefixed with MAC)
// {"EOPBT_AA_BB_CC_DD_EE_FF_AutoConnect", {PERSISTENT, BOOL, "1"}},
```

---

## 8. BSP Integration (LubanCat)

### 8.1 BlueZ Service Dependencies

```bash
# /lib/systemd/system/bluetoothd.service

[Unit]
Description=Bluetooth daemon
After=dbus.service

[Service]
Type=dbus
BusName=org.bluez
ExecStart=/usr/lib/bluetooth/bluetoothd --compat --noplugin=sap
NotifyAccess=main
CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_BIND_SERVICE
LimitNPROC=1

[Install]
WantedBy=multi-user.target
```

### 8.2 udev Rules for Bluetooth

```bash
# /etc/udev/rules.d/50-bluetooth.rules

# Auto-enable Bluetooth adapter when present
SUBSYSTEM=="bluetooth", ACTION=="add", TAG+="systemd", ENV{SYSTEMD_WANTS}="bluetooth.service"

# Set proper permissions for Bluetooth D-Bus
KERNEL=="hci[0-9]*", MODE="0666", GROUP="bluetooth"
```

---

## 9. Testing

### 9.1 Manual Testing Checklist

| Test | Expected Result |
|------|----------------|
| Toggle Bluetooth Power | Adapter turns on/off, LED changes |
| Scan for Devices | Device list populates with nearby devices |
| Pair OBD Adapter | Pairing succeeds, device shows "Paired" |
| Connect OBD | Connection succeeds, data flows |
| Reconnect on Boot | Auto-connects to trusted devices |
| Forget Device | Device removed from paired list |
| Incoming Pair | Pairing dialog shown, can accept/reject |
| Passkey Display | Passkey shown for numeric comparison |

### 9.2 Automated Tests

```python
# Test Bluetooth manager functionality
def test_bluetooth_discovery():
    manager = BluetoothManager()
    manager.start()
    
    # Wait for discovery
    time.sleep(5)
    
    devices = manager.getDevices()
    assert len(devices) > 0, "No devices discovered"
    
    manager.stop()

def test_device_pairing():
    manager = BluetoothManager()
    
    # Mock device
    device = BluetoothDevice()
    device.address = "AA:BB:CC:DD:EE:FF"
    device.name = "Test Device"
    
    # Test pairing flow
    manager.pairDevice(device.address)
    
    # Wait for pairing
    time.sleep(10)
    
    assert manager.getDevice(device.address).paired, "Pairing failed"
```

---

## 10. Security Considerations

| Concern | Mitigation |
|---------|------------|
| Unauthorized pairing | Only allow pairing when "Pairable" is enabled |
| Passkey sniffing | Use Secure Simple Pairing (SSP) when available |
| Connection hijacking | Bond and encrypt all connections |
| Trust misuse | Auto-trust only after successful pairing + connection |
| OBD security | Treat OBD as trusted only after user confirmation |

---

## 11. References

- [BlueZ D-Bus API](https://git.kernel.org/pub/scm/bluetooth/bluez.git/tree/doc)
- [WiFiManager implementation](selfdrive/ui/qt/network/wifi_manager.cc)
- [LubanCat Bluetooth Docs](https://doc.embedfire.com/linux/rk3588/quick_start/en/latest/)
- [Qt D-Bus Tutorial](https://doc.qt.io/qt-6/qtdbus-index.html)

---

## 12. Tracking Status

| Component | Status | Note |
|-----------|--------|------|
| BluetoothManager backend | ⏳ Design | D-Bus interface to BlueZ |
| BluetoothPanel GUI | ⏳ Design | WiFi-style settings panel |
| Device list widget | ⏳ Design | QListWidget with custom items |
| Pairing agent | ⏳ Design | PIN/passkey handling |
| OBD auto-detect | ⏳ Design | Name/UUID classification |
| BSP integration | ⏳ Design | systemd service |
| Security hardening | ⏳ Design | SSP, encryption |

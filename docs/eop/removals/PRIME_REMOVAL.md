# Design Document: Prime Removal (Comma Prime Independence)

> **Category:** Cloud Service Removal  
> **Impact:** UI, Device Registration, User Experience  
> **Replacement:** EOP Local-First Model + BLE Telemetry  

---

## 1. Objective

Remove all dependencies on Comma Prime subscription service (`connect.comma.ai`), replacing cloud-based features with local alternatives or BLE-based mobile app integration.

### Why Remove Prime?

| Prime Feature | EOP Replacement | Status |
|---------------|-----------------|--------|
| **Remote access** | BLE telemetry + mobile app | ✅ `bluetoothd` |
| **24/7 LTE** | Not needed (no cloud dependency) | N/A |
| **Drive storage** | Local DVR (`recordd`) + SD card | ✅ Implemented |
| **Remote snapshots** | BLE-triggered snapshots | ✅ `EOPRecordSnap` |
| **Navigation** | Phone-based NAV (HERE/Mapbox) | ✅ `NAVD` design |
| **Prime user widget** | EOP stats widget | ✅ `drive_stats.cc` |

---

## 2. Current Prime Dependencies

### 2.1 UI Components to Modify

```
selfdrive/ui/
├── lib/prime_state.py          # API polling for Prime status - REMOVE
├── widgets/prime.py            # Prime advertisement widget - REPLACE
├── widgets/drive_stats.cc      # Already using EOP stats ✅
└── layouts/home.py             # Prime widget placement - MODIFY
```

### 2.2 Backend Dependencies

```
Device Registration:
  registration.py → api_get("v2/pilotauth/") - KEEP (for dongle ID only)
  
Prime Status:
  prime_state.py → api_get("v1.1/devices/{dongle_id}") - REMOVE
  
Cloud Upload:
  uploader.py → api_get("v1.4/{dongle_id}/upload_url/") - CONDITIONAL
```

### 2.3 Parameters to Deprecate

| Parameter | Current Use | EOP Action |
|-----------|-------------|------------|
| `PrimeType` | Store subscription level | Deprecate (set to NONE) |
| `RecordFront` | Prime feature toggle | Rename to `EOPRecordFront` |
| `RecordFrontLock` | Fleet management | Deprecate |

---

## 3. Technical Architecture

### 3.1 Pre-Removal State

```
┌─────────────────────────────────────────────────────────────┐
│                    Prime Dependencies                        │
├─────────────────────────────────────────────────────────────┤
│  UI Layer                                                    │
│  ├── PrimeWidget (advertisement)                            │
│  ├── PrimeState (API polling thread)                        │
│  └── Pairing flow (connect.comma.ai)                        │
│                                                              │
│  Backend                                                     │
│  ├── registration.py → comma.ai (dongle ID)                 │
│  ├── prime_state.py → comma.ai (status polling)             │
│  └── uploader.py → comma.ai (if Prime enabled)              │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Post-Removal State

```
┌─────────────────────────────────────────────────────────────┐
│                   EOP Local-First Model                      │
├─────────────────────────────────────────────────────────────┤
│  UI Layer                                                    │
│  ├── DriveStats (trip statistics) ✅                        │
│  ├── SetupWidget (info panel) ✅                            │
│  └── ELM327 + Telemetry BLE status                          │
│                                                              │
│  Backend                                                     │
│  ├── registration.py → Local-only (dongle ID from persist)  │
│  ├── tripd.py → Local statistics (NEW)                      │
│  ├── bluetoothd.py → BLE services ✅                        │
│  └── uploader.py → Optional custom backend (if configured)  │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. Implementation Plan

### 4.1 Phase 1: UI Removal (Week 1)

**Files to Modify:**

```python
# selfdrive/ui/lib/prime_state.py → DEPRECATE
- Remove PrimeState class entirely
- Remove prime status polling thread
- Replace with simple "EOP Active" indicator

# selfdrive/ui/widgets/prime.py → REPLACE  
- Remove PrimeWidget
- Create EopInfoWidget (links to EOP panel)

# selfdrive/ui/layouts/home.py
- Replace PrimeUserWidget/PrimeAdWidget with DriveStats
- Already done in current drive_stats.cc ✅
```

### 4.2 Phase 2: Backend Simplification (Week 2)

**Registration Changes:**
```python
# system/athena/registration.py
# KEEP for dongle ID retrieval from /persist/
# REMOVE API registration fallback (lines 71-94)
# Devices without /persist/comma/dongle_id get UNREGISTERED_DONGLE_ID

def register(show_spinner=False) -> str | None:
    """Simplified registration - local only."""
    params = Params()
    
    # Try to read from persist (manufacturing data)
    dongle_id = None
    if Path(Paths.persist_root()+"/comma/dongle_id").is_file():
        with open(Paths.persist_root()+"/comma/dongle_id") as f:
            dongle_id = f.read().strip()
    
    if dongle_id is None:
        # Generate device-specific ID from serial
        serial = HARDWARE.get_serial()
        dongle_id = f"EOP-{serial[:16]}"
    
    params.put("DongleId", dongle_id)
    return dongle_id
```

### 4.3 Phase 3: Parameter Migration (Week 2)

```cpp
// common/params_keys.h

// DEPRECATED - Mark for removal
{"PrimeType", {PERSISTENT, INT, "0"}},  // Keep but ignore
{"RecordFront", {PERSISTENT, BOOL, "0"}},  // Migrate to EOPRecordFront

// NEW EOP Parameters
{"EOPRecordFront", {PERSISTENT, BOOL, "0"}},  // Independent of Prime
{"EOPCloudUploadEnabled", {PERSISTENT, BOOL, "0"}},  // Optional custom backend
{"EOPCloudUploadURL", {PERSISTENT, STRING, ""}},  // Custom backend URL
```

---

## 5. UI/UX Changes

### 5.1 Home Screen Layout

**Before (Stock OpenPilot):**
```
┌──────────────────┬──────────────────┐
│   Setup Widget   │  Prime Widget    │
│   (left panel)   │  (right panel)   │
│                  │  [Upgrade Now]   │
│                  │  or [Subscribed] │
└──────────────────┴──────────────────┘
```

**After (EOP):**
```
┌──────────────────┬──────────────────┐
│   DriveStats     │   SetupWidget    │
│   (Trip stats)   │  (Info + QR)     │
│  ALL TIME        │                  │
│  PAST WEEK       │  [Read Me]       │
│  TRIP A/B        │                  │
└──────────────────┴──────────────────┘
```

✅ **Already implemented** in `drive_stats.cc`

### 5.2 Settings Menu Changes

Remove from `SettingsWindow`:
- Pair device button/link
- Prime subscription status
- Comma Connect references

Replace with:
- BLE connection status
- Telemetry service toggle
- Local storage management

---

## 6. Feature Parity Matrix

| Prime Feature | EOP Equivalent | Implementation |
|---------------|----------------|----------------|
| **Remote Access** | BLE Telemetry | ✅ `bluetoothd/services/telemetry.py` |
| **Drive Storage** | Local DVR (2K) | ✅ `recordd` (5-min ring buffer) |
| **Snapshots** | BLE-triggered | ✅ `EOPRecordSnap` parameter |
| **Navigation** | Phone-based | ✅ `NAVD` design |
| **Device Pairing** | BLE Pairing | ✅ Standard BLE pairing |
| **OTA Updates** | Self-hosted | 🏗️ `updated` modifications needed |

---

## 7. Backward Compatibility

### 7.1 Existing Users

| Scenario | Behavior |
|----------|----------|
| User has Prime subscription | Ignored - EOP operates independently |
| User has paired device | BLE pairing replaces cloud pairing |
| User has uploaded drives | Retained on comma servers (not EOP's concern) |

### 7.2 Migration Path

1. **First Boot**: Prime status check is skipped
2. **UI**: Shows EOP branding instead of Prime status
3. **Pairing**: User pairs via BLE instead of comma connect
4. **Navigation**: User uses mobile app instead of built-in maps

---

## 8. Safety & Privacy

| Aspect | Prime | EOP |
|--------|-------|-----|
| **Data Location** | Cloud (comma.ai) | Local (SD card) |
| **Access Control** | Comma account | Physical BLE pairing |
| **Encryption** | TLS 1.3 | BLE encryption + optional app-level |
| **PII** | Email, location history | None (local-only) |

**Privacy Win**: No cloud dependency = no data exfiltration risk.

---

## 9. Testing Strategy

### 9.1 Unit Tests

```python
def test_prime_removal():
    """Verify Prime features are disabled."""
    # Prime state should always be NONE
    assert prime_state.get_type() == PrimeType.NONE
    
    # Prime widget should not render
    assert not ui.has_widget("PrimeWidget")
    
def test_local_dongle_id():
    """Verify local dongle ID generation."""
    dongle_id = register()
    assert dongle_id.startswith("EOP-")
```

### 9.2 Integration Tests

- Home screen displays DriveStats correctly
- Settings menu has no Prime references
- BLE pairing works without cloud

---

## 10. Related Documents

- [drive_stats.cc implementation](../../../selfdrive/ui/qt/widgets/drive_stats.cc)
- [BLUETOOTHD.md](../daemons/core/BLUETOOTHD.md) - BLE services
- [NAVD.md](../daemons/core/NAVD.md) - Phone-based navigation
- [RECORDD.md](../daemons/enhanced/RECORDD.md) - Local DVR

---

## 11. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| PrimeState removal | ⏳ Design | Remove API polling |
| PrimeWidget replacement | ✅ Done | DriveStats implemented |
| Registration simplification | ⏳ Design | Local-only dongle ID |
| Parameter migration | ⏳ Design | EOPRecordFront, etc. |
| Settings menu cleanup | ⏳ Design | Remove Prime references |
| BLE pairing flow | ✅ Done | Standard BLE in `bluetoothd` |
| Documentation update | ✅ Done | This document |

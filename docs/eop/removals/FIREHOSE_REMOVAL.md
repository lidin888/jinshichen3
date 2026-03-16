# Design Document: Firehose Removal (Data Upload Independence)

> **Category:** Cloud Service Removal  
> **Impact:** Logging, Storage Management, Optional Telemetry  
> **Replacement:** Local-First Logging + Optional BLE Telemetry  

---

## 1. Objective

Remove the "Firehose" data upload pipeline that automatically uploads drive logs, qlogs, and video to comma.ai servers. Replace with local storage management and optional user-controlled telemetry.

### What is Firehose?

```
┌─────────────────────────────────────────────────────────────┐
│                  Stock OpenPilot Pipeline                    │
├─────────────────────────────────────────────────────────────┤
│  loggerd → encoderd → writes logs to /data/media/           │
│       ↓                                                     │
│  uploader.py scans /data/media/                            │
│       ↓                                                     │
│  Uploads to comma.ai via athenad WebSocket                 │
│       ↓                                                     │
│  Comma servers store & analyze                            │
│       ↓                                                     │
│  Comma Connect app displays data                          │
└─────────────────────────────────────────────────────────────┘
```

**EOP replaces this with local storage + BLE telemetry.**

---

## 2. Current Firehose Architecture

### 2.1 Components to Modify/Remove

| Component | File | Current Function | EOP Action |
|-----------|------|------------------|------------|
| **athenad** | `system/athena/athenad.py` | WebSocket cloud connection | Remove/repurpose |
| **uploader** | `system/loggerd/uploader.py` | Upload to comma.ai | Make conditional |
| **registration** | `system/athena/registration.py` | Device auth with comma | Simplify |
| **deleter** | `system/loggerd/deleter.py` | Clean up uploaded files | Keep (local mgmt) |

### 2.2 Data Types Currently Uploaded

| Type | Size | Uploaded To | EOP Handling |
|------|------|-------------|--------------|
| rlogs | ~1GB/hour | comma.ai | Local-only, rotate |
| qlogs | ~100MB/hour | comma.ai | Local-only, rotate |
| qcam | ~200MB/hour | comma.ai | `recordd` local DVR |
| fcamera | ~4GB/hour | comma.ai (Prime) | Optional local |
| dcamera | ~1GB/hour | comma.ai (Prime) | Optional local |
| boot logs | ~10MB | comma.ai | Local-only |
| crash logs | Variable | comma.ai | Local + BLE notify |

---

## 3. Technical Architecture

### 3.1 Pre-Removal State

```
┌─────────────────────────────────────────────────────────────┐
│                   Firehose Pipeline                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐ │
│   │loggerd  │───→│encoderd │───→│/data/   │───→│uploader │ │
│   │(20Hz)   │    │(H.265)  │    │media/   │    │(scan)   │ │
│   └─────────┘    └─────────┘    └────┬────┘    └────┬────┘ │
│                                       │              │      │
│   ┌─────────┐    ┌─────────┐         │         ┌────┴────┐ │
│   │athenad  │←───│WebSocket│←────────┘         │comma.ai │ │
│   │(WS serv)│    │(wss://) │                   │servers  │ │
│   └─────────┘    └─────────┘                   └─────────┘ │
│                                                              │
│   Upload Triggers:                                           │
│   - Immediate: qlogs, qcam, boot, crash                     │
│   - On-demand: rlogs, fcamera (Prime only)                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Post-Removal State (EOP)

```
┌─────────────────────────────────────────────────────────────┐
│              EOP Local-First Logging                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   ┌─────────┐    ┌─────────┐    ┌───────────────────────┐  │
│   │loggerd  │───→│encoderd │───→│    /data/media/       │  │
│   │(20Hz)   │    │(RKMPP)  │    │    or /media/sd/      │  │
│   └─────────┘    └─────────┘    └───────────┬───────────┘  │
│                                             │               │
│   ┌─────────┐    ┌─────────┐               │               │
│   │deleter  │←───│(cleanup │←──────────────┘               │
│   │(rotate)│    │ policy) │                               │
│   └─────────┘    └─────────┘                               │
│                                                              │
│   ┌─────────────────────────────────────────────────────┐   │
│   │            Optional Telemetry (BLE)                 │   │
│   │  bluetoothd/services/telemetry.py → 2 Hz notify     │   │
│   │  Live: speed, engagement, alerts (JSON ~50 bytes)   │   │
│   └─────────────────────────────────────────────────────┘   │
│                                                              │
│   ┌─────────────────────────────────────────────────────┐   │
│   │            Optional Cloud Upload (User Config)      │   │
│   │  If EOPCloudUploadEnabled: POST to custom URL       │   │
│   │  User-controlled, opt-in only                       │   │
│   └─────────────────────────────────────────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. Implementation Plan

### 4.1 Phase 1: Remove athenad (Week 1)

**Current State:**
```python
# system/manager/process_config.py
procs = [
    # ... other processes
    # athenad is NOT in process_config (it's started separately)
]
```

**EOP Changes:**
```python
# Option 1: Completely remove athenad
# - Remove system/athena/ directory
# - Remove registration.py cloud dependency
# - Simplify to local-only

# Option 2: Repurpose athenad for optional custom backend
# - Keep WebSocket framework
# - Replace comma.ai endpoints with configurable URL
# - Add authentication options
```

**Recommendation:** Option 1 for Phase 1. Add Option 2 later if needed.

### 4.2 Phase 2: Modify uploader (Week 1-2)

**Current uploader.py logic:**
```python
class Uploader:
    def __init__(self, dongle_id: str, root: str):
        self.dongle_id = dongle_id
        self.api = Api(dongle_id)  # ← comma.ai API
        # ...
    
    def do_upload(self, key: str, fn: str):
        url_resp = self.api.get("v1.4/" + self.dongle_id + "/upload_url/")
        # Uploads to comma.ai
```

**EOP uploader.py logic:**
```python
class Uploader:
    def __init__(self, dongle_id: str, root: str):
        self.dongle_id = dongle_id
        self.params = Params()
        self.cloud_enabled = self.params.get_bool("EOPCloudUploadEnabled")
        self.cloud_url = self.params.get("EOPCloudUploadURL")
        # ...
    
    def do_upload(self, key: str, fn: str):
        if not self.cloud_enabled:
            return  # Skip upload, local-only
        
        # Optional: Upload to user-configured backend
        if self.cloud_url:
            self._upload_to_custom_backend(fn)
        
    def _upload_to_custom_backend(self, fn: str):
        """Upload to user-specified URL (optional feature)."""
        # POST file to EOPCloudUploadURL
        # User is responsible for their own backend
        pass
```

### 4.3 Phase 3: Storage Management (Week 2)

**Deleter Policy Changes:**

Current (Stock):
```python
# deleter.py - removes files after upload completes
if is_uploaded:
    os.unlink(fn)  # Delete after upload
```

EOP:
```python
# deleter.py - time-based rotation only
MAX_AGE_DAYS = 7  # Keep last 7 days locally
MAX_SIZE_GB = 100  # Or max 100GB

# No upload check needed - manage purely by age/size
```

**Storage Locations:**

| Type | Location | Management |
|------|----------|------------|
| qlogs | `/data/media/` | 7-day rotation |
| rlogs | Optional SD card | User-managed |
| DVR | `/media/sd/dvr/` | 5-min ring buffer |
| Snapshots | `/data/media/snap/` | Manual delete |

### 4.4 Phase 4: BLE Telemetry Enhancement (Week 3)

**Current telemetry.py:**
```python
# Pushes at 2 Hz: {"v": speed, "e": engaged, "a": accel, "s": alert}
```

**Enhanced for Firehose replacement:**
```python
# Add compressed trip summary
{
    "v": 14.5,      # vEgo m/s
    "e": 1,         # engaged
    "a": 0.2,       # aEgo m/s²
    "s": 0,         # alert status
    "d": 12345,     # trip distance (meters)
    "t": 3600,      # trip time (seconds)
    "r": 42         # route ID hash
}
```

---

## 5. Configuration

### 5.1 New Parameters

```cpp
// common/params_keys.h

// Upload Control
{"EOPCloudUploadEnabled", {PERSISTENT, BOOL, "0"}},
{"EOPCloudUploadURL", {PERSISTENT, STRING, ""}},
{"EOPCloudUploadToken", {PERSISTENT | DONT_LOG, STRING, ""}},

// Local Storage
{"EOPLocalRetentionDays", {PERSISTENT, INT, "7"}},
{"EOPLocalMaxSizeGB", {PERSISTENT, INT, "50"}},
{"EOPLogToSD", {PERSISTENT, BOOL, "1"}},

// Telemetry
{"EOPTelemetryEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPTelemetryRateHz", {PERSISTENT, INT, "2"}},
```

### 5.2 EOP Panel Integration

Add to `eop_panel.cc`:

```cpp
void EopPanel::add_storage_controls() {
    // Storage location
    addItem(new ParamControl("EOPLogToSD", 
        tr("Log to SD Card"),
        tr("Store drive logs on SD card instead of internal storage.")));
    
    // Retention
    addItem(new ParamSpinBoxControl("EOPLocalRetentionDays",
        tr("Log Retention (Days)"),
        tr("Number of days to keep logs locally."),
        "", 1, 30, 1, tr(" days")));
    
    // Cloud (optional)
    addItem(new ParamControl("EOPCloudUploadEnabled",
        tr("Enable Cloud Upload"),
        tr("Upload logs to custom backend (advanced users only).")));
}
```

---

## 6. Data Retention Comparison

| Aspect | Stock OpenPilot | EOP |
|--------|-----------------|-----|
| **Storage location** | Cloud (comma.ai) + Local | Local-only (default) |
| **Retention period** | Unlimited (cloud) | 7 days local (configurable) |
| **Access method** | Comma Connect app | BLE telemetry + file browser |
| **Privacy** | Data on comma servers | Data stays on device |
| **Bandwidth** | ~2GB/hour upload | Zero (default) |
| **Cost** | Prime subscription | Free |

---

## 7. User Workflows

### 7.1 Viewing Drive Data

**Stock OpenPilot:**
1. Drive completes
2. Wait for upload
3. Open Comma Connect app
4. View on phone

**EOP:**
1. Drive completes
2. BLE telemetry streams live data
3. Mobile app displays real-time stats
4. Historical data: Remove SD card or use file browser

### 7.2 Exporting Logs (Advanced Users)

**Option 1: Physical Access**
```bash
# Remove SD card, read on PC
/media/sd/dvr/          # Video recordings
/media/sd/logs/         # Drive logs (if configured)
```

**Option 2: SSH/ADB**
```bash
# While device is on WiFi
scp root@eop-device:/data/media/2026-03-16--12-34-56/*.bz2 ./
```

**Option 3: Custom Backend (Optional)**
```bash
# Configure EOPCloudUploadURL
# Logs upload to your own server
```

---

## 8. Migration Strategy

### 8.1 Existing Users

| Scenario | Handling |
|----------|----------|
| User has Prime + uploads | Upload stops immediately, local storage begins |
| User has drives in comma cloud | Unaffected (retained on comma servers) |
| User relies on Comma Connect | Switch to BLE telemetry mobile app |

### 8.2 First Boot Behavior

```python
def migrate_firehose_params():
    """One-time migration from Prime-centric to EOP-centric."""
    params = Params()
    
    # Disable cloud upload by default
    if params.get("EOPCloudUploadEnabled") == "":
        params.put_bool("EOPCloudUploadEnabled", False)
    
    # Enable local logging to SD if available
    if params.get("EOPLogToSD") == "":
        has_sd = os.path.ismount("/media/sd")
        params.put_bool("EOPLogToSD", has_sd)
    
    # Enable BLE telemetry
    if params.get("EOPTelemetryEnabled") == "":
        params.put_bool("EOPTelemetryEnabled", True)
```

---

## 9. Testing Strategy

### 9.1 Unit Tests

```python
def test_uploader_disabled_by_default():
    """Verify uploader is no-op when cloud disabled."""
    params.put_bool("EOPCloudUploadEnabled", False)
    uploader = Uploader("test-dongle", "/tmp/test")
    
    # Should not attempt upload
    result = uploader.do_upload("test", "/tmp/test")
    assert result is None

def test_deleter_rotation():
    """Verify deleter uses time-based rotation."""
    # Create old file
    old_file = "/tmp/test/2026-01-01--12-00-00/qlog.bz2"
    os.makedirs(os.path.dirname(old_file))
    Path(old_file).touch()
    
    # Run deleter
    deleter = Deleter()
    deleter.cleanup()
    
    # Old file should be removed
    assert not os.path.exists(old_file)
```

### 9.2 Integration Tests

- Storage fills up: Verify rotation works
- SD card removed: Graceful fallback to internal
- BLE telemetry: Verify 2 Hz push works

---

## 10. Security Considerations

| Threat | Mitigation |
|--------|------------|
| Data exfiltration | No cloud connection = no exfiltration vector |
| Unauthorized access | BLE pairing required for telemetry |
| Data loss | Local redundancy (SD card), user-managed backup |
| Privacy leak | No location data leaves device (unless user opts in) |

---

## 11. Related Documents

- [BLUETOOTHD.md](../daemons/core/BLUETOOTHD.md) - BLE telemetry
- [RECORDD.md](../daemons/enhanced/RECORDD.md) - Local DVR
- [TRIPD.md](../daemons/core/TRIPD.md) - Trip statistics
- [PRIME_REMOVAL.md](./PRIME_REMOVAL.md) - Related cloud removal

---

## 12. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| athenad removal | ⏳ Design | WebSocket cloud connection |
| uploader modification | ⏳ Design | Conditional upload only |
| deleter policy update | ⏳ Design | Time-based rotation |
| Parameter migration | ⏳ Design | EOPCloudUpload*, etc. |
| BLE telemetry enhancement | ⏳ Design | Add trip summary |
| Storage management UI | ⏳ Design | EOP panel integration |
| Migration script | ⏳ Design | First-boot param migration |
| Documentation | ✅ Done | This document |

---

## Appendix: Optional Cloud Backend API

For advanced users who want cloud storage, define simple API:

```
POST /upload
Headers:
  Authorization: Bearer {EOPCloudUploadToken}
  X-Dongle-ID: {dongle_id}
  X-File-Type: qlog|rlog|qcamera|fcamera
Body:
  (binary file content)

Response:
  200 OK: {"status": "uploaded", "bytes": 12345}
  401 Unauthorized: Invalid token
  413 Payload Too Large: File too big
```

**Note:** User is responsible for their own backend implementation.

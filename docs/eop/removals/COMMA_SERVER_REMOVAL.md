# Design Document: Complete Comma.ai Server Removal

> **Objective:** Remove ALL connections to comma.ai infrastructure  
> **Scope:** Cloud APIs, registration, prime, athena, uploader, stats  
> **Impact:** System-wide architectural changes  
> **Status:** CRITICAL - Must be completed for EOP independence  

---

## 1. Overview

This document provides a comprehensive audit and removal plan for all comma.ai server connections in the EOP codebase. This is a **hard requirement** for EOP to operate as a fully independent ADAS system.

### 1.1 Why Complete Removal?

| Aspect | Risk | Mitigation |
|--------|------|------------|
| **Privacy** | Data exfiltration to third parties | No connections = no data leaks |
| **Reliability** | Service downtime affects functionality | Local-only operation |
| **Independence** | Vendor lock-in | Full EOP control |
| **Security** | Compromised comma.ai infra | Air-gapped operation |

### 1.2 Affected Components Summary

```
┌─────────────────────────────────────────────────────────────────────┐
│                    COMMA.AI DEPENDENCIES AUDIT                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. ATHENA (WebSocket API)        ████████████████████  CRITICAL    │
│     - athena.comma.ai connection                                   │
│     - Remote procedure calls                                         │
│     - Device command & control                                       │
│                                                                      │
│  2. REGISTRATION                  ████████████████████  CRITICAL    │
│     - Dongle ID generation                                           │
│     - Device authentication                                          │
│     - pilotauth endpoint                                             │
│                                                                      │
│  3. UPLOADER/FIREHOSE             ████████████████████  CRITICAL    │
│     - Log upload to comma cloud                                      │
│     - qlog/rlog/qcamera upload                                       │
│                                                                      │
│  4. PRIME SUBSCRIPTION            ███████████████████░  HIGH        │
│     - Subscription status checking                                   │
│     - Feature gating                                                 │
│                                                                      │
│  5. STATS                         ████████████████░░░░  MEDIUM      │
│     - Usage statistics                                               │
│     - Performance metrics                                            │
│                                                                      │
│  6. SENTRY                        ██████████████░░░░░░  LOW         │
│     - Crash reporting                                                │
│     - Error tracking                                                 │
│                                                                      │
│  7. API HELPERS                   ████████████░░░░░░░░  LOW         │
│     - Common API base class                                          │
│     - Token management                                               │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Component-by-Component Removal

### 2.1 ATHENA (CRITICAL)

**Files to Remove/Modify:**
```
system/athena/
├── athenad.py              ← REMOVE ENTIRELY
├── manage_athenad.py       ← REMOVE ENTIRELY
├── registration.py         ← SIMPLIFY (local-only)
├── tests/
│   ├── test_athenad.py     ← REMOVE
│   ├── test_athenad_ping.py ← REMOVE
│   ├── test_registration.py ← SIMPLIFY
│   └── helpers.py          ← REMOVE
```

**Current Code Audit:**
```python
# system/athena/athenad.py - LINES TO REMOVE

ATHENA_HOST = os.getenv('ATHENA_HOST', 'wss://athena.comma.ai')
# ^^^ REMOVE: Hardcoded comma.ai endpoint

def ws_connect():
    # ...
    conn = websocket.create_connection(
        ATHENA_HOST,
        cookie="jwt=\"{}\"".format(api.get_token()),
        # ...
    )
    # ^^^ REMOVE: WebSocket connection to comma

dispatcher["echo"] = lambda s: s
dispatcher["upload"] = upload_file_to_azure
# ^^^ REMOVE: Remote command dispatcher
```

**Action:**
```bash
# Remove athena completely
rm -rf system/athena/

# Update process_config.py
# Remove: PythonProcess("athenad", ...)
```

### 2.2 REGISTRATION (CRITICAL)

**Current Behavior:**
```python
# system/athena/registration.py

def register():
    # 1. Get IMEI/serial
    # 2. POST to https://api.comma.ai/v2/pilotauth/
    # 3. Receive dongle_id
    # 4. Store locally
```

**EOP Replacement:**
```python
# system/hardware/registration.py (NEW)

def register_local():
    """
    Generate device ID locally without comma.ai
    """
    params = Params()
    
    # Try to read from persist (manufacturing data)
    dongle_id = None
    persist_path = Path(Paths.persist_root() + "/comma/dongle_id")
    if persist_path.exists():
        dongle_id = persist_path.read_text().strip()
    
    if not dongle_id:
        # Generate from hardware serial
        serial = HARDWARE.get_serial()
        # Hash to create unique ID
        import hashlib
        dongle_id = "EOP-" + hashlib.sha256(serial.encode()).hexdigest()[:16].upper()
    
    params.put("DongleId", dongle_id)
    return dongle_id
```

### 2.3 UPLOADER/FIREHOSE (CRITICAL)

**Files to Modify:**
```
system/loggerd/uploader.py    ← DISABLE cloud upload
system/loggerd/deleter.py     ← MODIFY retention logic
```

**Current Upload Logic:**
```python
# system/loggerd/uploader.py

class Uploader:
    def do_upload(self, key, fn):
        # 1. Get upload URL from comma.ai
        url_resp = self.api.get("v1.4/" + self.dongle_id + "/upload_url/")
        # 2. Upload to Azure Blob Storage
        # 3. Mark as uploaded
```

**EOP Replacement:**
```python
# system/loggerd/uploader.py (MODIFIED)

class Uploader:
    def __init__(self):
        self.params = Params()
        self.cloud_enabled = self.params.get_bool("EOPCloudUploadEnabled")
        self.cloud_url = self.params.get("EOPCloudUploadURL")
        
    def do_upload(self, key, fn):
        # EOP: Local-only by default
        if not self.cloud_enabled:
            return
            
        # Optional: Upload to user-configured backend
        if self.cloud_url:
            self._upload_to_custom(fn)
    
    def _upload_to_custom(self, fn):
        """Optional user-configured upload"""
        # POST to EOPCloudUploadURL
        pass
```

### 2.4 PRIME SUBSCRIPTION (HIGH)

**Files to Remove:**
```
selfdrive/ui/qt/prime_state.cc    ← REMOVE
selfdrive/ui/qt/prime_state.h     ← REMOVE
selfdrive/ui/lib/prime_state.py   ← REMOVE
selfdrive/ui/widgets/prime.py     ← REPLACE with EOP widget
```

**Current Prime Check:**
```python
# selfdrive/ui/lib/prime_state.py

class PrimeState:
    def fetch_prime_status(self):
        # GET https://api.comma.ai/v1.1/devices/{dongle_id}
        # Returns: {"prime_type": 1, "is_paired": true}
```

**EOP Replacement:**
```python
# selfdrive/ui/lib/eop_state.py (NEW)

class EOPState:
    """
    Local-only device state (replaces PrimeState)
    """
    def __init__(self):
        self.params = Params()
        # Always report as "active" - no cloud dependency
        
    def is_active(self):
        """EOP is always active, no subscription check"""
        return True
    
    def get_device_id(self):
        return self.params.get("DongleId")
```

### 2.5 STATS (MEDIUM)

**Files to Modify:**
```
system/statsd.py    ← DISABLE or make local-only
```

**Current Stats Upload:**
```python
# system/statsd.py

def report_stats():
    # Upload to comma.ai statistics endpoint
    requests.post("https://api.comma.ai/stats", json=stats)
```

**EOP Replacement:**
```python
# system/statsd.py (MODIFIED)

def report_stats():
    # EOP: Write to local file only
    stats_file = "/data/stats/eop_stats.json"
    with open(stats_file, "a") as f:
        json.dump(stats, f)
        f.write("\n")
    
    # Optional: User can export manually
```

### 2.6 SENTRY (LOW)

**Files to Modify:**
```
system/sentry.py    ← DISABLE or make optional
```

**Current Sentry:**
```python
# system/sentry.py
import sentry_sdk

sentry_sdk.init(
    dsn="https://...sentry.io/...",  # ← comma's Sentry
    # ...
)
```

**EOP Replacement:**
```python
# system/sentry.py (MODIFIED)

def init_sentry():
    # EOP: Disabled by default
    if not Params().get_bool("EOPSentryEnabled"):
        return
    
    # Optional: User can configure their own Sentry
    user_dsn = Params().get("EOPSentryDSN")
    if user_dsn:
        sentry_sdk.init(dsn=user_dsn)
```

### 2.7 API HELPERS (LOW)

**Files to Modify:**
```
common/api.py    ← SIMPLIFY (remove comma-specific)
```

**Current API Base:**
```python
# common/api.py

class Api:
    def __init__(self, dongle_id):
        self.dongle_id = dongle_id
        self.base_url = "https://api.comma.ai"
    
    def get_token(self):
        # Get JWT from comma.ai
        # Requires private key signing
```

**EOP Replacement:**
```python
# common/api.py (MODIFIED)

class Api:
    """
    Simplified API - local-only by default
    Optional custom backend support
    """
    def __init__(self, dongle_id):
        self.dongle_id = dongle_id
        self.base_url = Params().get("EOPCustomAPIURL", "")
    
    def get_token(self):
        # EOP: No cloud token needed
        return None
    
    def request(self, endpoint, **kwargs):
        # Only if custom backend configured
        if not self.base_url:
            return None
        return requests.get(f"{self.base_url}/{endpoint}", **kwargs)
```

---

## 3. Code Audit: Files with comma.ai References

### 3.1 Documentation (Low Priority)

| File | Reference | Action |
|------|-----------|--------|
| `docs/CARS.md` | comma.ai shop links | Keep for compatibility reference |
| `docs/how-to/connect-to-comma.md` | comma connect | Mark as deprecated |

### 3.2 Core System (CRITICAL)

| File | Lines | Reference | Action |
|------|-------|-----------|--------|
| `system/athena/athenad.py` | ~500 | `wss://athena.comma.ai` | **REMOVE FILE** |
| `system/athena/registration.py` | ~100 | `api.comma.ai/v2/pilotauth` | Simplify to local-only |
| `system/loggerd/uploader.py` | ~200 | `v1.4/{dongle_id}/upload_url` | Disable by default |
| `common/api.py` | ~100 | `api.comma.ai` | Simplify |
| `system/statsd.py` | ~100 | Stats upload | Make local-only |
| `system/sentry.py` | ~50 | Sentry DSN | Make optional |

### 3.3 UI Components (HIGH)

| File | Lines | Reference | Action |
|------|-------|-----------|--------|
| `selfdrive/ui/qt/prime_state.cc` | ~150 | Prime API | **REMOVE FILE** |
| `selfdrive/ui/lib/prime_state.py` | ~100 | Prime API | **REMOVE FILE** |
| `selfdrive/ui/widgets/prime.py` | ~80 | Prime widget | Replace with EOP |
| `selfdrive/ui/qt/api.cc` | ~100 | API calls | Simplify |

### 3.4 Tools (MEDIUM)

| File | Lines | Reference | Action |
|------|-------|-----------|--------|
| `tools/lib/route.py` | ~100 | Route download | Make optional |
| `tools/replay/api.cc` | ~80 | API for replay | Make optional |
| `tools/lib/logreader.py` | ~50 | Remote logs | Keep for existing routes |

---

## 4. Implementation Plan

### Phase 1: Disable Connections (Week 1)

1. **Environment Variables**
   ```bash
   # Add to launch_env.sh
   export ATHENA_HOST=""           # Disable athena
   export DISABLE_COMMA_CLOUD=1    # Global disable flag
   export EOP_LOCAL_MODE=1         # Force local-only
   ```

2. **Quick Patches**
   ```python
   # In athenad.py - add early return
   if os.getenv("EOP_LOCAL_MODE"):
       return  # Don't connect
   
   # In uploader.py - skip upload
   if not EOPCloudUploadEnabled:
       return
   ```

### Phase 2: Remove Code (Week 2-3)

1. **Delete athena directory**
   ```bash
   rm -rf system/athena/
   ```

2. **Simplify registration**
   ```python
   # New: system/hardware/registration.py
   def register():
       return generate_local_dongle_id()
   ```

3. **Replace Prime widgets**
   ```cpp
   // Replace PrimeWidget with EOPInfoWidget
   // Remove prime status checks
   ```

### Phase 3: Clean Up (Week 4)

1. **Remove tests**
   - Delete athena tests
   - Update test configurations

2. **Documentation**
   - Update AGENTS.md
   - Mark removed components

---

## 5. EOP Parameters

```cpp
// Add to common/params_keys.h

// Cloud independence
{"EOPCommaCloudDisabled", {PERSISTENT, BOOL, "1"}},  // Master kill switch
{"EOPLocalMode", {PERSISTENT, BOOL, "1"}},           // Local-only operation

// Optional user backends (opt-in)
{"EOPCloudUploadEnabled", {PERSISTENT, BOOL, "0"}},  // Default: OFF
{"EOPCloudUploadURL", {PERSISTENT, STRING, ""}},     // User's server
{"EOPCloudUploadToken", {PERSISTENT | DONT_LOG, STRING, ""}},

// Optional error reporting (opt-in)
{"EOPSentryEnabled", {PERSISTENT, BOOL, "0"}},       // Default: OFF
{"EOPSentryDSN", {PERSISTENT | DONT_LOG, STRING, ""}},

// Device identity
{"DongleId", {PERSISTENT, STRING, ""}},              // Local-generated
{"EOPDeviceUUID", {PERSISTENT, STRING, ""}},         // Backup identifier
```

---

## 6. Testing Checklist

### Network Isolation Test

```bash
# 1. Block all comma.ai traffic
iptables -A OUTPUT -d comma.ai -j DROP
iptables -A OUTPUT -d *.comma.ai -j DROP

# 2. Verify EOP still works
# - UI launches
# - Controls work
# - Recording works
# - No crashes

# 3. Check logs for connection attempts
grep -r "comma.ai" /data/log/
# Should show only "Connection failed" or no output
```

### Functionality Test

| Feature | Test | Expected |
|---------|------|----------|
| Boot | Cold boot | No hang waiting for comma |
| UI | Launch | No Prime status checks |
| Driving | Engage openpilot | Works normally |
| Recording | Drive for 10 min | Local logs only |
| Settings | Open settings | No Prime options |
| SSH | Connect via SSH | Works (local) |

---

## 7. Verification Commands

```bash
# Check no comma processes running
ps aux | grep -i comma
# Should only show: comma personality (driving model), not comma servers

# Check network connections
netstat -tunap | grep -E "(comma|athena)"
# Should be empty

# Check logs for errors
grep -i "comma\|athena\|prime" /data/log/*.log
# Should be minimal/no errors

# Verify dongle ID is local
cat /data/params/d/DongleId
# Should start with "EOP-" or be locally generated
```

---

## 8. Rollback Plan

If issues arise:

```bash
# Quick restore of athena (if needed)
git checkout system/athena/

# Re-enable cloud (if needed)
paramsd put EOPCommaCloudDisabled 0
paramsd put EOPLocalMode 0
```

---

## 9. References

- [PRIME_REMOVAL.md](./PRIME_REMOVAL.md)
- [FIREHOSE_REMOVAL.md](./FIREHOSE_REMOVAL.md)
- [BlueZ D-Bus API](https://git.kernel.org/pub/scm/bluetooth/bluez.git/tree/doc)

---

## 10. Tracking Status

| Component | Status | Priority | Assignee |
|-----------|--------|----------|----------|
| Athena removal | ⏳ Design | CRITICAL | TBD |
| Registration simplification | ⏳ Design | CRITICAL | TBD |
| Uploader disable | ⏳ Design | CRITICAL | TBD |
| Prime state removal | ⏳ Design | HIGH | TBD |
| Stats local-only | ⏳ Design | MEDIUM | TBD |
| Sentry optional | ⏳ Design | LOW | TBD |
| API helpers cleanup | ⏳ Design | LOW | TBD |
| Network isolation test | ⏳ Design | CRITICAL | TBD |

---

## Appendix: Complete File Removal List

```
# Directories to REMOVE
system/athena/                    # Entire athena subsystem

# Files to REMOVE
selfdrive/ui/qt/prime_state.cc
selfdrive/ui/qt/prime_state.h
selfdrive/ui/lib/prime_state.py
selfdrive/ui/widgets/prime.py     # Replace with EOP version
system/athena/tests/*             # All athena tests

# Files to MAJORLY MODIFY
system/athena/registration.py     # Simplify to local-only
system/loggerd/uploader.py        # Disable cloud
system/statsd.py                  # Local-only
system/sentry.py                  # Optional
common/api.py                     # Remove comma-specific
```

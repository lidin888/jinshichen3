"""RK3576 RTK GPS HAL — u-blox ZED-F9P-04B (UART7) + RTCM corrections (UART2).

The RK3576 (RPDZKJ RongPin) premium platform uses the u-blox ZED-F9P-04B
multi-band RTK GNSS module for centimeter-level positioning accuracy,
replacing the basic single-band GPS used on the RK3588 base platform.

ZED-F9P-04B key specs:
  - Multi-constellation: GPS L1/L2, GLONASS L1/L2, Galileo E1/E5b,
                         BeiDou B1I/B2I, QZSS L1/L2
  - RTK Fixed accuracy:  1 cm + 1 ppm horizontal, 2 cm vertical
  - RTK Float accuracy:  ~50 cm (acquiring convergence)
  - No-RTK accuracy:     2.5 m CEP
  - Update rate:         up to 20 Hz navigation, 25 Hz RTK
  - Serial baud factory: 38400 → configured to 115200 on first open
  - Protocol:            NMEA 0183 + UBX (u-blox proprietary binary)
  - RTCM input:          RTCM 3.3 for rover corrections
  - Moving base support: Yes (for heading applications)

Baud negotiation on open():
  1. Open port at 38400 (factory baud)
  2. Send UBX-CFG-PRT to switch module to 115200
  3. Wait 100 ms for module to apply the change
  4. Reopen port at 115200 (operating baud)
  If the port opens at 115200 directly and receives valid NMEA, step 1–2
  are skipped (module was already configured by a previous boot).

RTK correction modes:
  - Rover: receives RTCM3.3 from NTRIP caster or local base station
  - GGA quality code 4 = RTK Fixed  (≤2 cm)
  - GGA quality code 5 = RTK Float  (≤50 cm, converging)

Hardware connections (RPDZKJ RK3576-B V12):
  UART7 (/dev/ttyS7) — ZED-F9P NMEA + UBX command port
  UART2 (/dev/ttyS2) — RTCM3.3 correction injection (NTRIP client feed)

Usage:
  from openpilot.common.hardware.rk3576.gps import RTKGPSReader
  gps = RTKGPSReader()
  gps.open()            # baud negotiation happens here
  data = gps.read()     # RTKGPSData with rtk_fixed / rtk_float
  gps.inject_correction(rtcm_bytes)  # feed RTCM from NTRIP
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import serial

from openpilot.common.hardware.rk3588.gps import GPSReader, GPSUartConfig
from openpilot.common.hardware.hal.gps import GPSData, GPSFixType, GPSInfo, GPSSystem


# ============================================================================
# RTK Fix Types — extend GPSData with ZED-F9P RTK-specific state
# ============================================================================

@dataclass
class RTKGPSData(GPSData):
  """Extended GPSData with u-blox ZED-F9P RTK status fields.

  Attributes:
    rtk_fixed:       GGA quality 4 — RTK Fixed (≤2 cm horizontal accuracy)
    rtk_float:       GGA quality 5 — RTK Float (≤50 cm, still converging)
    age_of_diff_s:   Age of last received RTCM correction in seconds
    base_station_id: DGPS / RTK base station identifier
  """
  rtk_fixed: bool = False
  rtk_float: bool = False
  age_of_diff_s: float = 0.0
  base_station_id: str = ""


# ============================================================================
# ZED-F9P-04B UART Configuration
# ============================================================================

# ZED-F9P-04B ships at 38400 baud; typically configured to 115200 at boot.
# At 115200 baud the module can sustain 20 Hz NMEA output without overflow.
F9P_BAUD = 115200

F9P_UART_CFG = GPSUartConfig(
  gps_port="/dev/ttyS7",   # UART7 — ZED-F9P NMEA/UBX port
  rtk_port="/dev/ttyS2",   # UART2 — RTCM3.3 injection
  gps_baud=F9P_BAUD,
  rtk_baud=115200,
  timeout=1.0,
)

# UBX command to set baud rate to 115200 on port 1 (UART1)
# Sent if module is still on factory 38400 baud
UBX_CFG_PRT_115200 = bytes([
  0xB5, 0x62, 0x06, 0x00, 0x14, 0x00,
  0x01, 0x00, 0x00, 0x00, 0xD0, 0x08, 0x00, 0x00,
  0x00, 0xC2, 0x01, 0x00, 0x23, 0x00, 0x23, 0x00,
  0x00, 0x00, 0x00, 0x00,
  0xC0, 0x7E,  # checksum
])


# ============================================================================
# RK3576 RTK GPS HAL — u-blox ZED-F9P-04B
# ============================================================================

class RTKGPSReader(GPSReader):
  """RK3576 RTK GPS HAL for u-blox ZED-F9P-04B.

  Extends the RK3588 GPSReader with:
    - 115200 baud default (ZED-F9P configured baud)
    - RTKGPSData accumulated state (rtk_fixed / rtk_float / age_of_diff)
    - GGA parsing for RTK quality codes 4 (Fixed) and 5 (Float)
    - GPSInfo advertising full multi-band dual-frequency RTK capability
  """

  _F9P_FACTORY_BAUD = 38400  # ZED-F9P ships at this baud

  def __init__(self, hardware=None):
    super().__init__(hardware)
    # Override UART config for ZED-F9P-04B
    self._uart_cfg = F9P_UART_CFG
    # Replace base GPSData state with RTK-extended state
    self._gps_state = RTKGPSData()

  # ========================================================================
  # Baud Negotiation
  # ========================================================================

  def _negotiate_baud(self) -> None:
    """Raise ZED-F9P from factory 38400 baud to 115200 if needed.

    Strategy:
      1. Open at 115200 and try to read an NMEA sentence (100 ms timeout).
         If we get a '$'-prefixed line the module is already at 115200 — done.
      2. Otherwise open at 38400, send UBX-CFG-PRT to switch to 115200,
         close, wait 100 ms, then reopen at 115200.
    """
    port = self._uart_cfg.gps_port

    # Step 1 — probe at 115200
    try:
      probe = serial.Serial(port, F9P_BAUD, timeout=0.1)
      line = probe.readline().decode('ascii', errors='ignore')
      probe.close()
      if line.startswith('$'):
        return  # Already at 115200
    except (serial.SerialException, OSError):
      pass

    # Step 2 — send UBX-CFG-PRT at factory baud then reopen at 115200
    try:
      factory = serial.Serial(port, self._F9P_FACTORY_BAUD, timeout=0.5)
      factory.write(UBX_CFG_PRT_115200)
      factory.flush()
      factory.close()
      time.sleep(0.1)  # module needs ~50-100 ms to apply the change
    except (serial.SerialException, OSError):
      pass  # Already at 115200 or port unavailable — open() will catch it

  # ========================================================================
  # Override open() / initialize() to negotiate baud first
  # ========================================================================

  def open(self) -> None:
    """Open GPS serial port, negotiating baud from 38400 to 115200 if needed."""
    self._negotiate_baud()
    super().open()

  def initialize(self) -> None:
    """Initialize GPS subsystem (HAL path), negotiating baud first."""
    self._negotiate_baud()
    super().initialize()

  def get_info(self) -> GPSInfo:
    """ZED-F9P-04B — dual-frequency multi-band RTK GNSS."""
    return GPSInfo(
      name="RK3576 RTK GPS (u-blox ZED-F9P-04B, UART7)",
      supports_rtk=True,
      max_update_rate=20,
      supported_systems=[
        GPSSystem.GPS,
        GPSSystem.GLONASS,
        GPSSystem.GALILEO,
        GPSSystem.BEIDOU,
        GPSSystem.QZSS,
        GPSSystem.SBAS,
      ],
      has_internal_antenna=False,      # ZED-F9P requires external antenna
      supports_external_antenna=True,
    )

  def _parse_gga(self, parts: list[str]) -> None:
    """GGA parser with ZED-F9P RTK quality code handling.

    Calls base GGA parser (lat/lon/alt/HDOP/satellites/fix_type) then
    overlays RTK-specific state on the RTKGPSData instance.

    GGA quality codes relevant to ZED-F9P:
      0 = No fix
      1 = GPS (SPS, L1 only in single-band mode)
      2 = DGPS / SBAS
      4 = RTK Fixed   ← centimeter-level, RTCM corrections active
      5 = RTK Float   ← decimeter-level, corrections received, converging
      6 = Estimated / Dead Reckoning
    """
    # Let base class fill lat/lon/alt/HDOP/satellites/fix_type
    super()._parse_gga(parts)

    if not isinstance(self._gps_state, RTKGPSData):
      return

    if len(parts) < 10:
      return

    quality = int(parts[6]) if parts[6] else 0

    # RTK status flags
    self._gps_state.rtk_fixed = (quality == 4)
    self._gps_state.rtk_float = (quality == 5)

    # ZED-F9P reports very tight HDOP in RTK Fixed mode; keep fix_type FIX_3D
    # (already set by base class for quality codes 1,2,4,5)

    # Age of differential corrections (GGA field 13, seconds)
    if len(parts) > 13 and parts[13]:
      try:
        self._gps_state.age_of_diff_s = float(parts[13])
      except ValueError:
        pass

    # Base station ID (GGA field 14)
    if len(parts) > 14 and parts[14]:
      self._gps_state.base_station_id = parts[14].strip()


# ============================================================================
# Backward Compatibility Alias
# ============================================================================

RK3576GPS = RTKGPSReader

__all__ = ['RTKGPSReader', 'RTKGPSData', 'RK3576GPS', 'F9P_UART_CFG', 'F9P_BAUD', 'UBX_CFG_PRT_115200']

"""
EOP Telemetry GATT Service

Pushes live openpilot data to connected mobile app via BLE notify at 2 Hz.

Payload: compact JSON ~50 bytes
  {"v": 14.5, "e": 1, "a": 0.2, "s": 0}
  v = vEgo m/s, e = engaged 0/1, a = aEgo m/s², s = alertStatus 0/1/2

Service UUID : 12345678-1234-5678-1234-56789abcdef0
Characteristic: 12345678-1234-5678-1234-56789abcdef1  [notify, read]
"""

import json
import logging

import dbus
from gi.repository import GLib

import cereal.messaging as messaging
from ..ble_manager import GattService, GattCharacteristic, GATT_CHRC_IFACE

logger = logging.getLogger(__name__)

EOP_TELEMETRY_SERVICE_UUID = '12345678-1234-5678-1234-56789abcdef0'
EOP_TELEMETRY_CHAR_UUID    = '12345678-1234-5678-1234-56789abcdef1'

# Push interval in milliseconds
PUSH_INTERVAL_MS = 500  # 2 Hz


class TelemetryService(GattService):
  def __init__(self, bus, index):
    super().__init__(bus, index, EOP_TELEMETRY_SERVICE_UUID, True)
    self._char = TelemetryCharacteristic(bus, 0, self)
    self.add_characteristic(self._char)

    # Cereal subscribers (non-blocking)
    self._sm = messaging.SubMaster(['controlsState', 'carState'])

    # Start periodic push
    GLib.timeout_add(PUSH_INTERVAL_MS, self._push_tick)
    logger.info("TelemetryService started (2 Hz BLE push)")

  def _push_tick(self) -> bool:
    """Called by GLib mainloop every 500ms. Returns True to keep timer alive."""
    try:
      self._sm.update(0)  # non-blocking poll
      payload = self._build_payload()
      self._char.notify(payload)
    except Exception as e:
      logger.debug("telemetry push error: %s", e)
    return True  # keep GLib timer running

  def _build_payload(self) -> str:
    v_ego = 0.0
    a_ego = 0.0
    engaged = 0
    alert = 0

    if self._sm.valid.get('carState', False):
      cs = self._sm['carState']
      v_ego = round(float(cs.vEgo), 2)
      a_ego = round(float(cs.aEgo), 2)

    if self._sm.valid.get('controlsState', False):
      ctrl = self._sm['controlsState']
      engaged = 1 if ctrl.enabled else 0
      # alertStatus: 0=none, 1=normal, 2=critical
      alert = int(ctrl.alertStatus)

    return json.dumps({"v": v_ego, "e": engaged, "a": a_ego, "s": alert}, separators=(',', ':'))


class TelemetryCharacteristic(GattCharacteristic):
  def __init__(self, bus, index, service):
    super().__init__(bus, index, EOP_TELEMETRY_CHAR_UUID, ['notify', 'read'], service)
    self._notifying = False
    self._last_payload = '{"v":0,"e":0,"a":0,"s":0}'

  def StartNotify(self):
    self._notifying = True
    logger.info("Telemetry notify started")

  def StopNotify(self):
    self._notifying = False
    logger.info("Telemetry notify stopped")

  def ReadValue(self, options):
    return [dbus.Byte(c) for c in self._last_payload.encode('utf-8')]

  def notify(self, payload: str) -> None:
    self._last_payload = payload
    if self._notifying:
      value = [dbus.Byte(c) for c in payload.encode('utf-8')]
      self.PropertiesChanged(GATT_CHRC_IFACE, {'Value': value}, [])

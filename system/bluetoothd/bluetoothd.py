#!/usr/bin/env python3
import dbus
import dbus.mainloop.glib
from gi.repository import GLib
import logging
import sys

from .ble_manager import GattApplication, Advertisement, BLUEZ_SERVICE_NAME, GATT_MANAGER_IFACE, LE_ADVERTISING_MANAGER_IFACE, DBUS_OM_IFACE
from .services.elm327 import ELM327Service
from .services.telemetry import TelemetryService

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("bluetoothd")


class BluetoothD:
  def __init__(self):
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    self.bus = dbus.SystemBus()
    self.mainloop = GLib.MainLoop()

    self.adapter = self._find_adapter()
    if not self.adapter:
      raise RuntimeError('Bluetooth adapter not found')

    self.app = GattApplication(self.bus)
    self.adv = Advertisement(self.bus, 0, 'peripheral', name='EnhancedOpenPilot-BLE')

    self._setup_services()

  def _find_adapter(self):
    remote_om = dbus.Interface(self.bus.get_object(BLUEZ_SERVICE_NAME, '/'), DBUS_OM_IFACE)
    objects = remote_om.GetManagedObjects()
    for o, props in objects.items():
      if GATT_MANAGER_IFACE in props.keys():
        return o
    return None

  def _setup_services(self):
    elm_service = ELM327Service(self.bus, 0)
    self.app.add_service(elm_service)
    self.adv.service_uuids.append(elm_service.uuid)

    telemetry_service = TelemetryService(self.bus, 1)
    self.app.add_service(telemetry_service)
    self.adv.service_uuids.append(telemetry_service.uuid)

  def _register_callback(self):
    logger.info('GATT application and advertisement registered')

  def _register_error(self, error):
    logger.error(f'Failed to register: {error}')
    self.mainloop.quit()

  def run(self):
    service_manager = dbus.Interface(self.bus.get_object(BLUEZ_SERVICE_NAME, self.adapter), GATT_MANAGER_IFACE)
    ad_manager = dbus.Interface(self.bus.get_object(BLUEZ_SERVICE_NAME, self.adapter), LE_ADVERTISING_MANAGER_IFACE)

    service_manager.RegisterApplication(self.app.get_path(), {}, reply_handler=self._register_callback, error_handler=self._register_error)
    ad_manager.RegisterAdvertisement(self.adv.get_path(), {}, reply_handler=self._register_callback, error_handler=self._register_error)

    logger.info('Bluetooth daemon started - Multiple services ready')
    try:
      self.mainloop.run()
    except KeyboardInterrupt:
      self.mainloop.quit()


def main():
  try:
    daemon = BluetoothD()
    daemon.run()
  except RuntimeError as e:
    logger.error(str(e))
    sys.exit(1)


if __name__ == '__main__':
  main()

import dbus
import logging

from ..ble_manager import GattService, GattCharacteristic, GATT_CHRC_IFACE
from openpilot.selfdrive.elm327d.elm327d import ELM327SocketCANBridge

logger = logging.getLogger(__name__)

# Nordic UART Service (NUS) UUIDs - ELM327 emulation over BLE
# BlueZ normalizes UUIDs to lowercase
UART_SERVICE_UUID = '6e400001-b5a3-f393-e0a9-e50e24dcca9e'
UART_RX_CHAR_UUID = '6e400002-b5a3-f393-e0a9-e50e24dcca9e'
UART_TX_CHAR_UUID = '6e400003-b5a3-f393-e0a9-e50e24dcca9e'


class ELM327Service(GattService):
  def __init__(self, bus, index):
    super().__init__(bus, index, UART_SERVICE_UUID, True)
    self.bridge = ELM327SocketCANBridge()
    self.tx_char = TxCharacteristic(bus, 0, self)
    self.add_characteristic(self.tx_char)
    self.add_characteristic(RxCharacteristic(bus, 1, self, self.tx_char, self.bridge))


class TxCharacteristic(GattCharacteristic):
  def __init__(self, bus, index, service):
    super().__init__(bus, index, UART_TX_CHAR_UUID, ['notify'], service)
    self.notifying = False

  def StartNotify(self):
    self.notifying = True

  def StopNotify(self):
    self.notifying = False

  def send_data(self, data: str) -> None:
    if self.notifying:
      value = [dbus.Byte(c) for c in data.encode('utf-8')]
      self.PropertiesChanged(GATT_CHRC_IFACE, {'Value': value}, [])


class RxCharacteristic(GattCharacteristic):
  def __init__(self, bus, index, service, tx_char: TxCharacteristic, bridge: ELM327SocketCANBridge):
    super().__init__(bus, index, UART_RX_CHAR_UUID, ['write', 'write-without-response'], service)
    self.tx_char = tx_char
    self.bridge = bridge

  def WriteValue(self, value, options):
    cmd = ''.join(chr(b) for b in value).strip()
    if not cmd:
      return
    logger.debug(f'BLE RX: {cmd!r}')
    response = self.bridge.process_elm_command(cmd)
    self.tx_char.send_data(response + '\r\n>')

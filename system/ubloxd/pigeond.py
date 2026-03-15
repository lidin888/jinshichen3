#!/usr/bin/env python3
"""Pigeon GNSS Daemon for U-blox NEO-M8U (UDR).

Handles dynamic baud rate negotiation, AssistNow A-GPS injections,
and high-rate HNR/ESF message configuration for RK3588.
"""
from __future__ import annotations

import sys
import time
import signal
import struct
import requests
import urllib.parse
from datetime import datetime, UTC

from cereal import messaging
from openpilot.common.time_helpers import system_time_valid
from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog
from openpilot.system.hardware import HARDWARE, RK3588
from openpilot.common.hardware.hal.gpio import GPIOConfig, GPIODirection

# U-blox Protocol Constants
UBLOX_ACK = b"\xb5\x62\x05\x01\x02\x00"
UBLOX_NACK = b"\xb5\x62\x05\x00\x02\x00"
UBLOX_SOS_ACK = b"\xb5\x62\x09\x14\x08\x00\x02\x00\x00\x00\x01\x00\x00\x00"
UBLOX_SOS_NACK = b"\xb5\x62\x09\x14\x08\x00\x02\x00\x00\x00\x00\x00\x00\x00"
UBLOX_BACKUP_RESTORE_MSG = b"\xb5\x62\x09\x14\x08\x00\x03"
UBLOX_ASSIST_ACK = b"\xb5\x62\x13\x60\x08\x00"


class TTYPigeon:
  """Low-level serial wrapper for UBX protocol."""
  def __init__(self):
    self.gps_hal = HARDWARE.get_gps_hal()
    self.gps_hal.initialize()
    self.gps_hal.set_baud(9600)

  def send(self, dat: bytes) -> None:
    self.gps_hal._gps_serial.write(dat)

  def receive(self) -> bytes:
    dat = b''
    while len(dat) < 0x1000:
      d = self.gps_hal._gps_serial.read(0x40)
      dat += d
      if len(d) == 0:
        break
    return dat

  def set_baud(self, baud: int) -> None:
    self.gps_hal.set_baud(baud)

  def wait_for_ack(self, ack: bytes = UBLOX_ACK, nack: bytes = UBLOX_NACK, timeout: float = 0.5) -> bool:
    dat = b''
    st = time.monotonic()
    while True:
      dat += self.receive()
      if ack in dat:
        return True
      elif nack in dat:
        return False
      elif time.monotonic() - st > timeout:
        raise TimeoutError('No response from ublox')
      time.sleep(0.001)

  def send_with_ack(self, dat: bytes, ack: bytes = UBLOX_ACK, nack: bytes = UBLOX_NACK) -> None:
    self.send(dat)
    self.wait_for_ack(ack, nack)


class PigeonD:
  """Pigeon GNSS Daemon - Standard EOP Class Wrapper."""

  def __init__(self):
    self.params = Params()
    self.pm = messaging.PubMaster(['ubloxRaw'])
    self.pigeon: TTYPigeon | None = None
    self.running = False
    self._pin_mapping = None
    try:
      self._pin_mapping = HARDWARE.get_pin_mapping()
    except Exception:
      pass

  def set_power(self, enabled: bool) -> None:
    """Manage GPS hardware power via HAL GPIO."""
    if self._pin_mapping is None:
      return

    try:
      gpio = HARDWARE.get_gpio_hal()
      config = GPIOConfig(direction=GPIODirection.OUTPUT)
      
      for pin_name in ['UBLOX_SAFEBOOT_N', 'GNSS_PWR_EN', 'UBLOX_RST_N']:
        try:
          pin = self._pin_mapping.get_pin_number(pin_name)
          gpio.init(pin, config)
          # PWR and RST follow 'enabled', SAFEBOOT always True
          val = enabled if pin_name != 'UBLOX_SAFEBOOT_N' else True
          gpio.set(pin, val)
        except (AttributeError, ValueError):
          continue
    except Exception as e:
      cloudlog.warning(f"PigeonD: GPIO control failed: {e}")

  def _init_baudrate(self):
    """Dynamic baud rate negotiation."""
    self.pigeon.set_baud(9600)
    # $PUBX,41,1,0007,0003,115200,0*1E\r\n
    self.pigeon.send(b"\x24\x50\x55\x42\x58\x2C\x34\x31\x2C\x31\x2C\x30\x30\x30\x37\x2C\x30\x30\x30\x33\x2C\x31\x31\x35\x32\x30\x30\x2C\x30\x2A\x31\x45\x0D\x0A")
    time.sleep(0.1)
    self.pigeon.set_baud(115200)

  def _configure_ublox(self) -> bool:
    """Apply M8U specific configuration."""
    for _ in range(10):
      try:
        # CFG-MSG rates
        for msg in [
          b"\xb5\x62\x06\x01\x03\x00\x01\x07\x01\x13\x51", # NAV-PVT
          b"\xb5\x62\x06\x01\x03\x00\x02\x15\x01\x22\x70", # NAV-ATT
          b"\xb5\x62\x06\x01\x03\x00\x01\x35\x01\x41\xAD", # NAV-SAT
          b"\xB5\x62\x06\x01\x03\x00\x01\x37\x01\x43\xB1", # NAV-HNR (10Hz)
          b"\xB5\x62\x06\x01\x03\x00\x10\x10\x01\x2B\x2F", # ESF-STATUS
        ]:
          self.pigeon.send_with_ack(msg)

        # CFG-RATE: 100ms (10Hz)
        self.pigeon.send_with_ack(b"\xB5\x62\x06\x08\x06\x00\x64\x00\x01\x00\x00\x00\x79\x10")
        
        # AssistNow Injection
        if system_time_valid():
          self._inject_time()
        
        return True
      except TimeoutError:
        continue
    return False

  def _inject_time(self):
    t = datetime.now(UTC).replace(tzinfo=None)
    msg = b"\xB5\x62\x13\x40\x18\x00" + struct.pack("<BBBBHBBBBBxIHxxI",
      0x10, 0, 0, 0x80, t.year, t.month, t.day, t.hour, t.minute, t.second, 0, 30, 0)
    
    # Add checksum
    A = B = 0
    for b in msg[2:]:
      A = (A + b) % 256
      B = (B + A) % 256
    self.pigeon.send_with_ack(msg + bytes([A, B]), ack=UBLOX_ASSIST_ACK)

  def run(self):
    """Main daemon loop."""
    self.set_power(False)
    time.sleep(0.1)
    self.set_power(True)
    time.sleep(0.5)

    self.pigeon = TTYPigeon()
    self._init_baudrate()
    if not self._configure_ublox():
      cloudlog.error("PigeonD: configuration failed")
      return

    self.running = True
    last_almanac = time.monotonic()

    while self.running:
      dat = self.pigeon.receive()
      if len(dat) > 0:
        if dat[0] == 0x00:
          self._init_baudrate()
          continue

        msg = messaging.new_message('ubloxRaw', len(dat), valid=True)
        msg.ubloxRaw = dat[:]
        self.pm.send('ubloxRaw', msg)

        if (time.monotonic() - last_almanac) > 300:
          # Save almanac
          self.pigeon.send(b"\xB5\x62\x09\x14\x04\x00\x00\x00\x00\x00\x21\xEC")
          last_almanac = time.monotonic()
      else:
        time.sleep(0.001)

  def stop(self):
    self.running = False
    if self.pigeon:
      # Controlled stop
      self.pigeon.send(b"\xB5\x62\x06\x04\x04\x00\x00\x00\x08\x00\x16\x74")
    self.set_power(False)


def main():
  assert RK3588, "RK3588 required"
  daemon = PigeonD()
  
  def handler(sig, frame):
    daemon.stop()
    sys.exit(0)
  
  signal.signal(signal.SIGINT, handler)
  daemon.run()

if __name__ == "__main__":
  main()

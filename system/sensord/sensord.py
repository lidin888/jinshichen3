#!/usr/bin/env python3
"""Sensord Daemon for RK3588.

Polls IMU (LSM6DS3) and Thermal sensors.
Optimized for A55 little cores.
"""
from __future__ import annotations

import time
import threading

import cereal.messaging as messaging
from cereal.services import SERVICE_LIST
from openpilot.common.realtime import config_realtime_process, Ratekeeper, LITTLE_CORES
from openpilot.common.swaglog import cloudlog

from openpilot.system.hardware import HARDWARE
from openpilot.system.sensord.sensors.i2c_sensor import Sensor


class SensorD:
  """Main sensor polling daemon wrapper."""

  def __init__(self):
    self.exit_event = threading.Event()
    self.threads: list[threading.Thread] = []
    self.sensors_cfg = HARDWARE.get_sensors()

  def _polling_loop(self, sensor: Sensor, service: str) -> None:
    """Dedicated thread for each sensor to maintain target Hz."""
    pm = messaging.PubMaster([service])
    rk = Ratekeeper(SERVICE_LIST[service].frequency, print_delay_threshold=None)
    
    while not self.exit_event.is_set():
      try:
        # Support both standard and polling-aware methods
        if hasattr(sensor, 'get_event_polling'):
          evt = sensor.get_event_polling()
        else:
          evt = sensor.get_event()

        if not sensor.is_data_valid():
          continue

        msg = messaging.new_message(service, valid=True)
        setattr(msg, service, evt)
        pm.send(service, msg)
      except Sensor.DataNotReady:
        continue
      except Exception:
        cloudlog.exception(f"SensorD: error in {service} loop")
      rk.keep_time()

  def run(self):
    """Start all sensor threads."""
    if not self.sensors_cfg:
      cloudlog.warning("SensorD: no sensors found in HAL")
      return

    # Reset and Init all sensors
    for sensor, service, _ in self.sensors_cfg:
      try:
        sensor.reset()
        sensor.init()
        t = threading.Thread(target=self._polling_loop, args=(sensor, service), daemon=True, name=f"poll_{service}")
        self.threads.append(t)
      except Exception:
        cloudlog.exception(f"SensorD: failed to init {service}")

    for t in self.threads:
      t.start()

    try:
      while any(t.is_alive() for t in self.threads):
        time.sleep(1)
    except KeyboardInterrupt:
      self.stop()

  def stop(self):
    """Graceful shutdown."""
    self.exit_event.set()
    for t in self.threads:
      if t.is_alive():
        t.join(timeout=1.0)
    
    for sensor, _, _ in self.sensors_cfg:
      try:
        sensor.shutdown()
      except Exception:
        pass


def main() -> None:
  # Run on little cores (A55) for energy efficiency
  config_realtime_process(LITTLE_CORES, 1)
  
  daemon = SensorD()
  daemon.run()


if __name__ == "__main__":
  main()

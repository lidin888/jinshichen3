#!/usr/bin/env python3
"""
beepd.py - GPIO Beeper Daemon

Provides driver feedback via the onboard GPIO-controlled piezo beeper.
Triggers on engage, disengage, and driver attention alerts.

Hardware: GPIO pin 42 (LubanCat5 BTB buzzer line)
Reference: DragonPilot beepd + NagasPilot np_beep_controller
"""

import time

import cereal.messaging as messaging
from cereal import car
from openpilot.common.params import Params
from openpilot.common.realtime import Ratekeeper
from openpilot.common.swaglog import cloudlog

# GPIO pin for the piezo beeper on LubanCat5 BTB
BEEP_GPIO_PIN = 42

# Beep pattern: list of (on_seconds, off_seconds) cycles
PATTERN_ENGAGE    = [(0.08, 0.0)]                     # single short beep
PATTERN_DISENGAGE = [(0.08, 0.06), (0.08, 0.0)]      # two short beeps
PATTERN_WARN      = [(0.15, 0.08), (0.15, 0.0)]      # two medium beeps

AudibleAlert = car.CarControl.HUDControl.AudibleAlert

UPDATE_HZ = 20


class GPIOBeeper:
  """Low-level beeper using the RK3588 character-device GPIO API."""

  def __init__(self, pin: int):
    self._pin = pin
    self._gpio = None
    self._available = False
    self._try_init()

  def _try_init(self):
    try:
      from openpilot.common.hardware.rk3588.gpio import GPIOManager
      self._gpio = GPIOManager()
      self._gpio.initialize()
      self._gpio.setup(self._pin, output=True)
      self._gpio.output(self._pin, False)
      self._available = True
      cloudlog.info(f"BeepD: GPIO {self._pin} initialised")
    except Exception as e:
      cloudlog.warning(f"BeepD: GPIO init failed ({e}), using console fallback")

  def play(self, pattern: list):
    """Execute a beep pattern synchronously (blocking for pattern duration)."""
    if self._available and self._gpio is not None:
      self._gpio_play(pattern)
    else:
      self._console_play(pattern)

  def _gpio_play(self, pattern):
    try:
      for on_s, off_s in pattern:
        self._gpio.output(self._pin, True)
        time.sleep(on_s)
        self._gpio.output(self._pin, False)
        if off_s > 0:
          time.sleep(off_s)
    except Exception as e:
      cloudlog.warning(f"BeepD: GPIO play error: {e}")

  def _console_play(self, pattern):
    for _ in pattern:
      print("\a", end="", flush=True)

  def close(self):
    if self._gpio is not None:
      try:
        self._gpio.output(self._pin, False)
        self._gpio.close(self._pin)
      except Exception:
        pass


class BeepD:
  """
  Beeper daemon.

  Subscribes to selfdriveState and carControl, emits beep patterns on:
  - Engagement   → PATTERN_ENGAGE
  - Disengagement → PATTERN_DISENGAGE
  - Driver attention / immediate warning → PATTERN_WARN
  """

  def __init__(self):
    self.params = Params()
    self.beeper = GPIOBeeper(BEEP_GPIO_PIN)

    self.prev_enabled = False
    self.prev_alert = AudibleAlert.none

  def _should_warn(self, alert) -> bool:
    return alert in (
      AudibleAlert.warningSoft,
      AudibleAlert.warningImmediate,
      AudibleAlert.promptDistracted,
    )

  def update(self, sm):
    if not self.params.get_bool("EOPDeviceBeep"):
      return

    ss = sm["selfdriveState"]
    cc = sm["carControl"]

    enabled = ss.enabled
    alert   = cc.hudControl.audibleAlert

    # Engage / disengage edge detection
    if enabled and not self.prev_enabled:
      self.beeper.play(PATTERN_ENGAGE)
    elif not enabled and self.prev_enabled:
      self.beeper.play(PATTERN_DISENGAGE)
    elif self._should_warn(alert) and not self._should_warn(self.prev_alert):
      self.beeper.play(PATTERN_WARN)

    self.prev_enabled = enabled
    self.prev_alert   = alert

  def run(self):
    sm = messaging.SubMaster(["selfdriveState", "carControl"])
    rk = Ratekeeper(UPDATE_HZ, print_delay_threshold=None)

    cloudlog.info("BeepD started")
    try:
      while True:
        sm.update(100)
        self.update(sm)
        rk.keep_time()
    finally:
      self.beeper.close()


def main():
  BeepD().run()


if __name__ == "__main__":
  main()

import operator

from cereal import car
from openpilot.common.params import Params
from openpilot.system.manager.process import PythonProcess, NativeProcess, DaemonProcess

def driverview(started: bool, params: Params, CP: car.CarParams) -> bool:
  return started or params.get_bool("IsDriverViewEnabled")

def notcar(started: bool, params: Params, CP: car.CarParams) -> bool:
  return started and CP.notCar

def iscar(started: bool, params: Params, CP: car.CarParams) -> bool:
  return started and not CP.notCar

def logging(started: bool, params: Params, CP: car.CarParams) -> bool:
  run = (not CP.notCar) or not params.get_bool("DisableLogging")
  return started and run

def always_run(started: bool, params: Params, CP: car.CarParams) -> bool:
  return True

def only_onroad(started: bool, params: Params, CP: car.CarParams) -> bool:
  return started

def only_offroad(started: bool, params: Params, CP: car.CarParams) -> bool:
  return not started

def or_(*fns):
  return lambda *args: operator.or_(*(fn(*args) for fn in fns))

def and_(*fns):
  return lambda *args: operator.and_(*(fn(*args) for fn in fns))

# Optional condition functions — defined before procs so inline references work cleanly
def not_joystick(started: bool, params: Params, CP: car.CarParams) -> bool:
  return not params.get_bool("JoystickDebugMode")

def joystick(started: bool, params: Params, CP: car.CarParams) -> bool:
  return params.get_bool("JoystickDebugMode")

procs = [
  # Foundational Daemons
  PythonProcess("logmessaged", "system.logmessaged", always_run),
  PythonProcess("hardwared", "system.hardware.hardwared", always_run),  # File: system/hardware/hardwared.py
  PythonProcess("statsd", "system.statsd", always_run),
  PythonProcess("tombstoned", "system.tombstoned", always_run),
  PythonProcess("timed", "system.timed", always_run),

  # I/O Daemons
  PythonProcess("camerad", "system.v4l2d.v4l2d", driverview),
  PythonProcess("sensord", "system.sensord.sensord", only_onroad),
  PythonProcess("socketd", "system.socketd.socketd", always_run),
  PythonProcess("pigeond", "system.ubloxd.pigeond", always_run),
  PythonProcess("ntripd", "system.ubloxd.ntripd", always_run),  # RK3576 RTK corrections
  PythonProcess("bluetoothd", "system.bluetoothd.bluetoothd", always_run),
  PythonProcess("navd", "system.navd.navd", always_run),

  # UI and Sound
  NativeProcess("ui", "selfdrive/ui", ["./ui"], always_run, watchdog_max_dt=5),
  PythonProcess("beepd", "system.beepd.beepd", always_run),
  PythonProcess("soundd", "selfdrive.ui.soundd", only_onroad),
  PythonProcess("feedbackd", "selfdrive.ui.feedback.feedbackd", only_onroad),

  # Map and Navigation
  PythonProcess("mapd", "system.mapd.mapd", always_run),

  # ADAS Pipeline
  PythonProcess("modeld", "selfdrive.modeld.modeld", only_onroad),
  PythonProcess("gridd", "selfdrive.gridd.gridd", only_onroad),
  PythonProcess("pathd", "selfdrive.pathd.pathd", only_onroad),
  PythonProcess("recordd", "selfdrive.recordd.recordd", always_run),
  PythonProcess("tripd", "selfdrive.tripd.tripd", only_onroad),

  # Control Loop
  PythonProcess("controlsd", "selfdrive.controls.controlsd", and_(not_joystick, iscar)),
  PythonProcess("selfdrived", "selfdrive.selfdrived.selfdrived", only_onroad),
  PythonProcess("card", "selfdrive.car.card", only_onroad),
  PythonProcess("radard", "selfdrive.controls.radard", only_onroad),
  PythonProcess("plannerd", "selfdrive.controls.plannerd", always_run),
  PythonProcess("calibrationd", "selfdrive.locationd.calibrationd", only_onroad),
  PythonProcess("locationd", "selfdrive.locationd.locationd", only_onroad),
  PythonProcess("torqued", "selfdrive.locationd.torqued", only_onroad),
  PythonProcess("paramsd", "selfdrive.locationd.paramsd", only_onroad),

  # Logging and Updates
  NativeProcess("loggerd", "system/loggerd", ["./loggerd"], logging),
  NativeProcess("encoderd", "system/loggerd", ["./encoderd"], only_onroad),
  NativeProcess("logcatd", "system/logcatd", ["./logcatd"], only_onroad),
  NativeProcess("proclogd", "system/proclogd", ["./proclogd"], only_onroad),
  PythonProcess("deleter", "system.loggerd.deleter", always_run),
  PythonProcess("uploader", "system.loggerd.uploader", always_run),
  PythonProcess("updated", "system.updated.updated", only_offroad),

  # Debug / Optional
  PythonProcess("joystickd", "tools.joystick.joystickd", joystick),
]

managed_processes = {p.name: p for p in procs}

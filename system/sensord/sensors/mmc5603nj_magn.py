import time
from cereal import log
from openpilot.system.sensord.sensors.i2c_sensor import Sensor

class MMC5603NJ_Magn(Sensor):
  """MMC5603NJ Magnetometer - 3-axis magnetic sensor.
  
  Used for absolute heading estimation. 
  Note: Mounting is vertical on LubanCat-5 BTB, axes are remapped.
  """

  MMC5603NJ_I2C_ADDR = 0x30

  # Registers
  REG_OUT_X_L = 0x00
  REG_OUT_Y_L = 0x02
  REG_OUT_Z_L = 0x04
  REG_STATUS  = 0x06
  REG_INTERNAL_CTRL0 = 0x08
  REG_INTERNAL_CTRL1 = 0x09
  REG_INTERNAL_CTRL2 = 0x0A
  REG_PRODUCT_ID = 0x39

  def __init__(self, bus: int = 0):
    super().__init__(bus, polling_mode=True)
    self.min_read_interval = 1.0 / 50.0  # 50Hz ODR

  @property
  def device_address(self) -> int:
    return self.MMC5603NJ_I2C_ADDR

  def reset(self):
    """Software reset MMC5603NJ."""
    self.write(self.REG_INTERNAL_CTRL0, 0x10) # Set Reset bit
    time.sleep(0.02)

  def init(self):
    """Initialize magnetometer with 50Hz ODR and continuous mode."""
    self.verify_chip_id(self.REG_PRODUCT_ID, [0x10])
    
    # 1. SET/RESET to clear magnetic offset
    self.write(self.REG_INTERNAL_CTRL0, 0x08) # Refill capacitor
    time.sleep(0.01)
    self.write(self.REG_INTERNAL_CTRL0, 0x01) # SET
    time.sleep(0.001)
    
    # 2. Configure ODR and Continuous Mode
    # Internal Ctrl 2: set ODR to 50Hz (0x03) and enable continuous mode (0x10)
    self.write(self.REG_INTERNAL_CTRL2, 0x13) 
    
    # 3. Enable Auto-Set/Reset
    self.write(self.REG_INTERNAL_CTRL0, 0x20) # Auto_SR_en

  def get_event(self, ts: int | None = None) -> log.SensorEventData:
    """Read magnetic data and remap for vertical mounting."""
    # Check data ready (Status Reg Bit 0)
    status = self.read(self.REG_STATUS, 1)[0]
    if not (status & 0x01):
      raise self.DataNotReady

    # Read 6 bytes (X, Y, Z - 16-bit each)
    b = self.read(self.REG_OUT_X_L, 6)
    
    # Scaling: MMC5603NJ is 1024 LSB/mG or 0.0009765625 mG/LSB
    # Converting to micro-Tesla (uT): 1 mG = 0.1 uT
    scale = 0.1 / 1024.0
    
    # Raw values (little endian)
    raw_x = self.parse_16bit(b[0], b[1])
    raw_y = self.parse_16bit(b[2], b[3])
    raw_z = self.parse_16bit(b[4], b[5])
    
    x = raw_x * scale
    y = raw_y * scale
    z = raw_z * scale

    # ----------------------------------------------------------------------
    # AXIS REMAPPING FOR VERTICAL MOUNTING
    # Assuming board is vertical (connector pointing down or up)
    # Target: Standard automotive frame (X forward, Y left, Z up)
    # ----------------------------------------------------------------------
    # Current mapping: [y, -x, z] (matching LSM6DS3 pattern)
    mapped_v = [y, -x, z]

    event = log.SensorEventData.new_message()
    event.timestamp = ts or int(time.time_ns())
    event.version = 1
    event.sensor = 2  # SENSOR_MAGNETOMETER
    event.type = 2    # SENSOR_TYPE_MAGNETIC_FIELD
    event.source = log.SensorEventData.SensorSource.mmc5603nj
    
    m = event.init('magnetometer')
    m.v = mapped_v
    m.status = 1
    return event

  def shutdown(self):
    """Disable continuous mode."""
    self.write(self.REG_INTERNAL_CTRL2, 0x00)

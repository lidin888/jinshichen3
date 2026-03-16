"""
NAVD - Navigation Daemon

Provides turn-by-turn navigation data via BLE from mobile device
to EOP pipeline. Supports HERE, Mapbox, and other navigation SDKs.
"""

from openpilot.system.navd.navd import NavD, main

__all__ = ['NavD', 'main']

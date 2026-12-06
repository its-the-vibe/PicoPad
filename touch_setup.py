"""Example micropython-touch configuration for the desktop bridge."""

import os

from drivers.desktop_bridge import BridgeDisplay as SSD, BridgeTouch

directory = os.getenv("TOUCH_BRIDGE_DIR", ".")
ssd = SSD(480, 320, directory + "/frame.bin")
tpad = BridgeTouch(ssd.width, ssd.height, directory + "/touch.json")

from gui.core.tgui import Display

display = Display(ssd, tpad)

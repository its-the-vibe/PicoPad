# check.py Set up touch panel

# Released under the MIT License (MIT). See LICENSE.
# Copyright (c) 2024 Peter Hinch

# The touch driver returns x and y values. The first stage of setup is to determine
# whether x or y corresponds to the long axis of the display. This cannot be determined
# programmatically. The user supplies portrait/lanscape status and the code figures
# out horizontal and vertical axes.

import touch_setup  # Create a display instance
import time
from gui.core.tgui import Screen, ssd
from gui.widgets import Button, CloseButton, Label
from gui.core.writer import CWriter
import gui.fonts.font10 as font
from gui.core.colors import *
import bootstrap
import gc
import sys

bootstrap.bootstrap()

wri = CWriter(ssd, font, GREEN, BLACK, verbose=False)

import network_requests
quote = network_requests.thought_for_the_day()
#print(quote)

tube_status = network_requests.tube_status()

weather = network_requests.weather()
gc.collect()

from xmas_tree_screen import XmasTreeScreen
from pixel_tree_screen import PixelTreeScreen
from system_screen import SystemScreen
from system_hardware import PicoSystem, DesktopSystem

system = PicoSystem() if sys.platform == "rp2" else DesktopSystem()

# Defining a button in this way enables it to be re-used on
# multiple Screen instances. Note that a Screen class is
# passed, not an instance.
def navbutton(wri, row, col, cls_screen, text=""):
    def nav(button):
        Screen.change(cls_screen, Screen.REPLACE)  # Callback

    Button(wri, row, col, callback=nav, text=text, height=300, width=220, fgcolor=BLACK)


def closebutton(wri):
    CloseButton(wri, bgcolor=BLACK)

def wrap_labels(wri, row, col, text, max_chars=52, height=None):
    """Create one label per word-wrapped line, splitting oversized words."""
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")

    result = []
    line = ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > max_chars:
            result.append(Label(wri, row + len(result) * (height or wri.height), col, line))
            line = ""
        while len(word) > max_chars:
            result.append(Label(wri, row + len(result) * (height or wri.height), col, word[:max_chars]))
            word = word[max_chars:]
        line = line + " " + word if line else word
    if line:
        result.append(Label(wri, row + len(result) * (height or wri.height), col, line))
    return result

def menubutton(wri, row, col, cls_screen, text="", screen_args=()):
    def fwd(button):
        Screen.change(cls_screen, args=screen_args)  # Callback

    Button(wri, row, col, callback=fwd, text=text, height=50, width=80)
class MenuScreen(Screen):
    def __init__(self):
        super().__init__()
        start_row = 20
        start_col = 20
        spacing = 240
        menubutton(wri, start_row, start_col, QuoteScreen, text=" Morning Dash ")
        menubutton(wri, start_row, start_col + spacing, XmasMenuScreen, text=" Xmas ")
        menubutton(wri, start_row + 70, start_col, SystemScreen, text=" System ",
                   screen_args=(wri, system))
        closebutton(wri)

class XmasMenuScreen(Screen):
    def __init__(self):
        super().__init__()
        menubutton(wri, 20, 20, XmasTreeScreen, text=" Classic Tree ", screen_args=(wri,))
        menubutton(wri, 20, 260, PixelTreeScreen, text=" Pixel Tree ", screen_args=(wri,))
        closebutton(wri)

class QuoteScreen(Screen):
    def __init__(self):
        super().__init__()
        navbutton(wri, 10, 10, WeatherScreen)
        navbutton(wri, 10, 250, TubeScreen)
        row = 20
        col = 20
        Label(wri, row, col, "Quote for the day:")
        max_chars = 50
        wrap_labels(wri, row + 20, col, quote, max_chars, height=20)
        # wrap_labels(wri, 200, col,
        #        "123456789012345678901234567890123456789012345678901234567890", max_chars, height=20)
        closebutton(wri)
    
class TubeScreen(Screen):
    def __init__(self):        
        super().__init__()        
        navbutton(wri, 10, 10, QuoteScreen)
        navbutton(wri, 10, 250, WeatherScreen)
        col = 20
        row = 20
        Label(wri, row, col, "Tube Status")
        gc.collect()
        for line in tube_status:
            Label(wri, row + 20 + tube_status.index(line) * 18, col, f"{line['name']}: {line['lineStatuses'][0]['statusSeverityDescription']}")
        
        closebutton(wri)

class WeatherScreen(Screen):
    def __init__(self):
        super().__init__()
        self.weather = weather
        if self.weather is not None:
            weather_desc = self.weather['current_condition'][0]['weatherDesc'][0]['value']
            temp_C = self.weather['current_condition'][0]['temp_C']
            max_temp_C = self.weather['weather'][0]['maxtempC']
            min_temp_C = self.weather['weather'][0]['mintempC']
            sunrise = self.weather['weather'][0]['astronomy'][0]['sunrise']
            sunset = self.weather['weather'][0]['astronomy'][0]['sunset']

        navbutton(wri, 10, 10, TubeScreen)
        navbutton(wri, 10, 250, QuoteScreen)

        col = 20
        row = 20
        Label(wri, row, col, "Weather:")
        if self.weather is None:
            Label(wri, row + 20, col, "Weather data not available.")
        else:
            Label(wri, row + 20, col, f"Description: {weather_desc}")
            Label(wri, row + 40, col, f"Temperature: {temp_C}°C")
            Label(wri, row + 60, col, f"Max Temp: {max_temp_C}°C")
            Label(wri, row + 80, col, f"Min Temp: {min_temp_C}°C")
            Label(wri, row + 100, col, f"Sunrise: {sunrise}")
            Label(wri, row + 120, col, f"Sunset: {sunset}")

        closebutton(wri)

def main():
    Screen.change(MenuScreen)

main()
bootstrap.shutdown()
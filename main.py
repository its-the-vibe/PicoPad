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
import asyncio
import random

bootstrap.bootstrap()

wri = CWriter(ssd, font, GREEN, BLACK, verbose=False)

import network_requests
quote = network_requests.thought_for_the_day()
#print(quote)

tube_status = network_requests.tube_status()

weather = network_requests.weather()
gc.collect()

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

def menubutton(wri, row, col, cls_screen, text=""):
    def fwd(button):
        Screen.change(cls_screen)  # Callback

    Button(wri, row, col, callback=fwd, text=text, height=50, width=80)
class MenuScreen(Screen):
    def __init__(self):
        super().__init__()
        start_row = 20
        start_col = 20
        spacing = 240
        menubutton(wri, start_row, start_col, QuoteScreen, text=" Morning Dash ")
        menubutton(wri, start_row, start_col + spacing, XmasTreeScreen, text=" Xmas Tree ")
        closebutton(wri)

class XmasTreeScreen(Screen):
    def __init__(self):
        super().__init__()
        closebutton(wri)

    def _point(self, x, y):
        if ssd.width > ssd.height:
            return y, ssd.height - 1 - x
        return ssd.width - 1 - x, ssd.height - 1 - y

    def _line(self, x1, y1, x2, y2, color):
        x1, y1 = self._point(x1, y1)
        x2, y2 = self._point(x2, y2)
        ssd.line(x1, y1, x2, y2, color)

    def _ornament(self, index):
        x, y, dim, bright = self.ornaments[index]
        x, y = self._point(x, y)
        color = bright if self.lit[index] else dim
        ssd.ellipse(x, y, self.radius, self.radius, color, True)
        if self.lit[index]:
            ssd.pixel(x, y, WHITE)

    def after_open(self):
        width = min(ssd.width, ssd.height)
        height = max(ssd.width, ssd.height)
        cx = width // 2
        self.radius = max(2, width // 80)
        self.lit = [False] * 12
        colors = ((LIGHTRED, RED), (GREY, YELLOW), (DARKBLUE, CYAN), (GREY, MAGENTA))
        positions = (
            (50, 25), (45, 34), (57, 39), (38, 45),
            (51, 49), (64, 54), (32, 60), (45, 63),
            (59, 67), (71, 72), (39, 77), (56, 80),
        )
        self.ornaments = [
            (width * x // 100, height * y // 100) + colors[i % len(colors)]
            for i, (x, y) in enumerate(positions)
        ]

        # Draw trunk and overlapping branches in portrait coordinates.
        for y in range(height * 83 // 100, height * 94 // 100):
            self._line(cx - width // 20, y, cx + width // 20, y, GREY)
        for top, bottom, half_width, color in (
            (44, 86, 43, DARKGREEN),
            (28, 70, 34, LIGHTGREEN),
            (15, 52, 25, GREEN),
        ):
            start = height * top // 100
            end = height * bottom // 100
            for y in range(start, end):
                half = (y - start) * (width * half_width // 100) // (end - start)
                self._line(cx - half, y, cx + half, y, color)

        star_y = height * 12 // 100
        star_radius = max(4, width // 25)
        self._line(cx - star_radius, star_y, cx + star_radius, star_y, YELLOW)
        self._line(cx, star_y - star_radius, cx, star_y + star_radius, YELLOW)
        diagonal = star_radius * 2 // 3
        self._line(cx - diagonal, star_y - diagonal, cx + diagonal, star_y + diagonal, YELLOW)
        self._line(cx - diagonal, star_y + diagonal, cx + diagonal, star_y - diagonal, YELLOW)
        for i in range(len(self.ornaments)):
            self._ornament(i)
        self.reg_task(self.sparkle(), True)

    async def sparkle(self):
        while True:
            await asyncio.sleep_ms(250)
            index = random.randrange(len(self.ornaments))
            async with Screen.rfsh_lock:
                self.lit[index] = not self.lit[index]
                self._ornament(index)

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
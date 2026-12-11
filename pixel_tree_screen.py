import asyncio
import random

from gui.core.tgui import Screen, ssd
from gui.core.colors import BLACK, WHITE
from gui.widgets import CloseButton, Pad


ART = (
    "Y",
    "YYY",
    "YYYYY",
    "YYY",
    "Y",
    "GGG",
    "GGgGG",
    "GGgGG",
    "GGgGGGG",
    "GGRgGGG",
    "GGgGGGBGG",
    "GGGGgGGGG",
    "gggGGgGGggg",
    "GGGGgGGGG",
    "GGgGGYGGGGG",
    "GGBgGGGGgGG",
    "GGGGgGGGGgGGG",
    "GGGGgGRGGgGGG",
    "ggggGGgGGGggggg",
    "GGgGGGGgGGGGG",
    "GGgGGBGgGGYGGGG",
    "GGGGgGGGGgGGGGG",
    "GGRGGgGGGGgGGGGGG",
    "GGGGGgGGGBGgGGGGG",
    "gggggGGGGgGGGGggggg",
    "GGGGgGGGGgGGGGgGG",
    "GGBGgGGYGGgGGRGGGGG",
    "GGGGGgGGGGGgGGGGGGG",
    "ggggggggggggggggggggg",
    "ttttt",
    "ttttt",
    "ttttt",
    "RRRWRR.ttttt.BBYBBB",
    "WWWWWW.ttttt.YYYYYY",
    "RRRWRR.ttttt.BBYBBB",
    "RRRWRR.......BBYBBB",
)

class PixelTreeScreen(Screen):
    def __init__(self, wri):
        super().__init__()
        self.close_button = CloseButton(wri, bgcolor=BLACK)
        self.palette = {
            "G": ssd.rgb(0, 144, 64),
            "g": ssd.rgb(0, 72, 48),
            "t": ssd.rgb(120, 72, 32),
            "R": ssd.rgb(224, 40, 56),
            "Y": ssd.rgb(248, 200, 32),
            "B": ssd.rgb(48, 152, 240),
            "W": WHITE,
        }
        self.light_colors = (self.palette["R"], self.palette["Y"], self.palette["B"], WHITE)
        self.pattern = 0
        self.phase = 0
        width = min(ssd.width, ssd.height)
        height = max(ssd.width, ssd.height)
        self.columns = max(len(row) for row in ART)
        self.scale = min(width // (self.columns + 2), height // (len(ART) + 6))
        self.left = (width - self.columns * self.scale) // 2
        self.top = (height - len(ART) * self.scale) // 2
        tree_y = self.top + 5 * self.scale
        tree_height = 24 * self.scale
        tree_width = self.columns * self.scale
        if ssd.width > ssd.height:
            row, col, pad_width, pad_height = ssd.height - self.left - tree_width, tree_y, tree_height, tree_width
        else:
            row, col = ssd.height - tree_y - tree_height, ssd.width - self.left - tree_width
            pad_width, pad_height = tree_width, tree_height
        self.tree_pad = Pad(wri, row, col, width=pad_width, height=pad_height,
                            callback=self._change_pattern)

    def _change_pattern(self, pad):
        x, y = pad.col + pad.rc, pad.row + pad.rr
        if ssd.width > ssd.height:
            x, y = ssd.height - 1 - y, x
        else:
            x, y = ssd.width - 1 - x, ssd.height - 1 - y
        col = (x - self.left) // self.scale
        row = (y - self.top) // self.scale
        if not 5 <= row < 29:
            return
        text = ART[row]
        col -= (self.columns - len(text)) // 2
        if not 0 <= col < len(text) or text[col] not in "GgRYB":
            return
        self.pattern = 1 - self.pattern
        self.phase = 0
        self._draw_lights()

    def _draw_lights(self):
        for i, (x, y, color) in enumerate(self.lights):
            self._block(x, y, WHITE if self.pattern and i % 2 == self.phase else color)

    def _block(self, x, y, color):
        x = self.left + x * self.scale
        y = self.top + y * self.scale
        if ssd.width > ssd.height:
            ssd.fill_rect(y, ssd.height - x - self.scale, self.scale, self.scale, color)
        else:
            ssd.fill_rect(ssd.width - x - self.scale, ssd.height - y - self.scale,
                          self.scale, self.scale, color)

    def _snow_rect(self, col, row):
        size = max(2, self.scale // 3)
        x = self.left + col * self.scale + (self.scale - size) // 2
        y = self.top + row * self.scale + (self.scale - size) // 2
        if ssd.width > ssd.height:
            return y, ssd.height - x - size, size
        return ssd.width - x - size, ssd.height - y - size, size

    def _snow_clear_of_button(self, x, y, size):
        button = self.close_button
        return (x + size <= button.col or x >= button.col + button.width or
                y + size <= button.row or y >= button.row + button.height)

    def _snow_step(self):
        for col, row, visible in self.snow:
            if visible:
                x, y, size = self._snow_rect(col, row)
                if self._snow_clear_of_button(x, y, size) and ssd.pixel(x, y) == WHITE:
                    ssd.fill_rect(x, y, size, size, self.sky)

        updated = []
        for col, row, _ in self.snow:
            row = (row + 1) % len(ART)
            x, y, size = self._snow_rect(col, row)
            visible = self._snow_clear_of_button(x, y, size) and ssd.pixel(x, y) == self.sky
            if visible:
                ssd.fill_rect(x, y, size, size, WHITE)
            updated.append((col, row, visible))
        self.snow = updated

    def after_open(self):
        width = min(ssd.width, ssd.height)
        height = max(ssd.width, ssd.height)
        self.lights = []
        self.sky = ssd.rgb(0, 8, 32)
        ssd.fill(self.sky)
        snow_y = self.top + len(ART) * self.scale
        snow = ssd.rgb(200, 224, 240)
        if ssd.width > ssd.height:
            ssd.fill_rect(snow_y, 0, height - snow_y, width, snow)
        else:
            ssd.fill_rect(0, 0, width, height - snow_y, snow)
        for col in (0, 1, 6, 7, 13, 14, 19, 20):
            self._block(col, len(ART) - 1, snow)
        for row, text in enumerate(ART):
            start = (self.columns - len(text)) // 2
            for col, pixel in enumerate(text):
                if pixel != ".":
                    self._block(start + col, row, self.palette[pixel])
                    if pixel in "RYB" and 5 <= row < 29:
                        self.lights.append((start + col, row, self.palette[pixel]))
        if self.pattern:
            self._draw_lights()
        self.close_button.show()
        self.snow = [((i * 5 + 1) % self.columns, (i * 11) % len(ART), False)
                     for i in range(12)]
        self.reg_task(self.blink(), True)

    async def blink(self):
        snow_wait = 200
        while True:
            light_wait = 500 if self.pattern else 150 + random.randrange(651)
            while light_wait:
                delay = min(light_wait, snow_wait)
                await asyncio.sleep_ms(delay)
                light_wait -= delay
                snow_wait -= delay
                async with Screen.rfsh_lock:
                    if not snow_wait:
                        self._snow_step()
                        snow_wait = 200
                    if not light_wait:
                        if self.pattern:
                            self.phase = 1 - self.phase
                            self._draw_lights()
                        else:
                            index = random.randrange(len(self.lights))
                            x, y, previous = self.lights[index]
                            color_index = random.randrange(len(self.light_colors) - 1)
                            if color_index >= self.light_colors.index(previous):
                                color_index += 1
                            color = self.light_colors[color_index]
                            self._block(x, y, color)
                            self.lights[index] = (x, y, color)

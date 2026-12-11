import asyncio

from gui.core.tgui import Screen, ssd
from gui.core.colors import BLACK, WHITE
from gui.widgets import CloseButton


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

    def _block(self, x, y, color):
        x = self.left + x * self.scale
        y = self.top + y * self.scale
        if ssd.width > ssd.height:
            ssd.fill_rect(y, ssd.height - x - self.scale, self.scale, self.scale, color)
        else:
            ssd.fill_rect(ssd.width - x - self.scale, ssd.height - y - self.scale,
                          self.scale, self.scale, color)

    def after_open(self):
        width = min(ssd.width, ssd.height)
        height = max(ssd.width, ssd.height)
        columns = max(len(row) for row in ART)
        self.scale = min(width // (columns + 2), height // (len(ART) + 6))
        self.left = (width - columns * self.scale) // 2
        self.top = (height - len(ART) * self.scale) // 2
        self.lights = []
        ssd.fill(ssd.rgb(0, 8, 32))
        for row, text in enumerate(ART):
            start = (columns - len(text)) // 2
            for col, pixel in enumerate(text):
                if pixel != ".":
                    self._block(start + col, row, self.palette[pixel])
                    if pixel in "RYB" and 5 <= row < 29:
                        self.lights.append((start + col, row, self.palette[pixel]))
        self.close_button.show()
        self.reg_task(self.blink(), True)

    async def blink(self):
        phase = 0
        while True:
            await asyncio.sleep_ms(500)
            async with Screen.rfsh_lock:
                for i, (x, y, color) in enumerate(self.lights):
                    self._block(x, y, WHITE if i % 2 == phase else color)
                phase = 1 - phase

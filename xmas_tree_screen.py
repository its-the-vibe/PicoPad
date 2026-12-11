import asyncio
import random

from gui.core.tgui import Screen, ssd
from gui.core.colors import (
    BLACK, CYAN, DARKBLUE, DARKGREEN, GREEN, GREY, LIGHTGREEN, LIGHTRED,
    MAGENTA, RED, WHITE, YELLOW,
)
from gui.widgets import CloseButton


class XmasTreeScreen(Screen):
    def __init__(self, wri):
        super().__init__()
        CloseButton(wri, bgcolor=BLACK)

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

import asyncio
import random

from gui.core.tgui import Screen, ssd
from gui.core.colors import (
    BLACK, BLUE, CYAN, DARKBLUE, DARKGREEN, GREEN, GREY, LIGHTGREEN, LIGHTRED,
    MAGENTA, RED, WHITE, YELLOW,
)
from gui.widgets import CloseButton


class XmasTreeScreen(Screen):
    def __init__(self, wri):
        super().__init__()
        self.close_button = CloseButton(wri, bgcolor=BLACK)

    def _point(self, x, y):
        if ssd.width > ssd.height:
            return y, ssd.height - 1 - x
        return ssd.width - 1 - x, ssd.height - 1 - y

    def _line(self, x1, y1, x2, y2, color):
        x1, y1 = self._point(x1, y1)
        x2, y2 = self._point(x2, y2)
        ssd.line(x1, y1, x2, y2, color)

    def _fill_rect(self, x, y, width, height, color):
        x1, y1 = self._point(x, y)
        x2, y2 = self._point(x + width - 1, y + height - 1)
        ssd.fill_rect(min(x1, x2), min(y1, y2), abs(x2 - x1) + 1, abs(y2 - y1) + 1, color)

    def _present(self, x, y, width, height, color, ribbon):
        self._fill_rect(x, y, width, height, color)
        ribbon_width = max(1, width // 12)
        ribbon_height = max(1, height // 12)
        cx = x + width // 2
        self._fill_rect(cx - ribbon_width // 2, y, ribbon_width, height, ribbon)
        self._fill_rect(x, y + height // 2, width, ribbon_height, ribbon)
        bow_width = width // 5
        bow_height = height // 6
        self._line(cx, y, cx - bow_width, y - bow_height, ribbon)
        self._line(cx - bow_width, y - bow_height, cx - bow_width, y, ribbon)
        self._line(cx, y, cx + bow_width, y - bow_height, ribbon)
        self._line(cx + bow_width, y - bow_height, cx + bow_width, y, ribbon)

    def _ornament(self, index):
        x, y, dim, bright = self.ornaments[index]
        x, y = self._point(x, y)
        color = bright if self.lit[index] else dim
        ssd.ellipse(x, y, self.radius, self.radius, color, True)
        if self.lit[index]:
            ssd.pixel(x, y, WHITE)

    def _sky_color(self, y):
        return ssd.rgb(0, 4 + 16 * y // (self.sky_height - 1),
                       32 + 48 * y // (self.sky_height - 1))

    def _snow_step(self):
        for x, y, visible in self.snow:
            if visible:
                for dy in range(2):
                    for dx in range(2):
                        px, py = self._point(x + dx, y + dy)
                        if ssd.pixel(px, py) == WHITE:
                            ssd.pixel(px, py, self._sky_color(y + dy))

        updated = []
        for x, y, _ in self.snow:
            y = (y + 3) % (self.sky_height - 1)
            visible = True
            for dy in range(2):
                for dx in range(2):
                    px, py = self._point(x + dx, y + dy)
                    if ssd.pixel(px, py) != self._sky_color(y + dy):
                        visible = False
            if visible:
                for dy in range(2):
                    for dx in range(2):
                        px, py = self._point(x + dx, y + dy)
                        ssd.pixel(px, py, WHITE)
            updated.append((x, y, visible))
        self.snow = updated

    def after_open(self):
        width = min(ssd.width, ssd.height)
        height = max(ssd.width, ssd.height)
        self.sky_height = height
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

        for y in range(height):
            self._line(0, y, width - 1, y, self._sky_color(y))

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
        for x, y, box_width, box_height, color, ribbon in (
            (17, 89, 19, 8, RED, WHITE),
            (40, 88, 19, 9, BLUE, YELLOW),
            (63, 90, 19, 7, YELLOW, RED),
        ):
            self._present(width * x // 100, height * y // 100,
                          width * box_width // 100, height * box_height // 100, color, ribbon)
        self.close_button.show()
        self.snow = [((19 + i * 73) % (width - 1), (11 + i * 113) % (height - 1), False)
                     for i in range(20)]
        self._snow_step()
        self.reg_task(self.sparkle(), True)

    async def sparkle(self):
        while True:
            await asyncio.sleep_ms(250)
            index = random.randrange(len(self.ornaments))
            async with Screen.rfsh_lock:
                self.lit[index] = not self.lit[index]
                self._ornament(index)
                self._snow_step()

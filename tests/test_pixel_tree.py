import asyncio
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

from test_xmas_tree import FakeDisplay, FakeScreen


class PixelTreeTest(unittest.TestCase):
    def make_screen(self, width, height):
        display = FakeDisplay(width, height)
        tgui = types.ModuleType("gui.core.tgui")
        tgui.Screen, tgui.ssd = FakeScreen, display
        colors = types.ModuleType("gui.core.colors")
        colors.BLACK, colors.WHITE = 0, 0xFFFFFF
        widgets = types.ModuleType("gui.widgets")

        class CloseButton:
            def __init__(self, writer, bgcolor):
                self.shown = False
                self.row, self.col, self.width, self.height = 4, display.width - 34, 30, 30

            def show(self):
                self.shown = True

        widgets.CloseButton = CloseButton

        class Pad:
            def __init__(self, writer, row, col, *, width, height, callback):
                self.row, self.col, self.width, self.height = row, col, width, height
                self.callback = callback

            def tap(self, row, col):
                if self.row <= row <= self.row + self.height and self.col <= col <= self.col + self.width:
                    self.rr, self.rc = row - self.row, col - self.col
                    self.callback(self)
                    return True
                return False

        widgets.Pad = Pad
        modules = {
            "gui": types.ModuleType("gui"),
            "gui.core": types.ModuleType("gui.core"),
            "gui.core.tgui": tgui,
            "gui.core.colors": colors,
            "gui.widgets": widgets,
        }
        source = Path(__file__).resolve().parents[1] / "pixel_tree_screen.py"
        spec = importlib.util.spec_from_file_location("pixel_tree_screen", source)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(module)
        return module.PixelTreeScreen(object()), display, module

    def test_draws_portrait_art_in_both_orientations(self):
        portrait, direct, _ = self.make_screen(320, 480)
        landscape, rotated, _ = self.make_screen(480, 320)
        portrait.after_open()
        landscape.after_open()
        self.assertTrue(portrait.close_button.shown)
        self.assertTrue(landscape.close_button.shown)
        self.assertTrue(portrait.registered)
        self.assertGreater(len(portrait.lights), 4)
        self.assertEqual(len(direct.calls), len(rotated.calls))
        for original, transformed in zip(direct.calls, rotated.calls):
            if original[0] == "fill_rect":
                _, x, y, width, height, color = original
                self.assertEqual(transformed, ("fill_rect", 480 - y - height, x, height, width, color))
                self.assertTrue(0 <= x and x + width <= 320)
                self.assertTrue(0 <= y and y + height <= 480)
        self.assertGreaterEqual(len(set(direct.pixels)), 9)

    def test_snow_stays_behind_tree_without_stars(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, module = self.make_screen(*dimensions)
                screen.after_open()
                columns = max(len(row) for row in module.ART)

                def block_color(x, y):
                    x = screen.left + x * screen.scale
                    y = screen.top + y * screen.scale
                    if display.width > display.height:
                        return display.pixel(y, display.height - 1 - x)
                    return display.pixel(display.width - 1 - x, display.height - 1 - y)

                for x, y in ((2, 1), (18, 1), (3, 5), (17, 7), (1, 12), (19, 13), (1, 19), (19, 19)):
                    self.assertEqual(block_color(x, y), display.rgb(0, 8, 32))
                self.assertEqual(block_color(columns // 2, 5), screen.palette["G"])
                self.assertEqual(block_color(0, len(module.ART) - 1), display.rgb(200, 224, 240))
                self.assertEqual(block_color(2, len(module.ART) - 1), screen.palette["R"])

    def test_tapping_tree_toggles_pattern_but_sky_does_not(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, _ = self.make_screen(*dimensions)
                screen.after_open()
                before = list(screen.lights)

                def tap_block(x, y):
                    x = screen.left + x * screen.scale + screen.scale // 2
                    y = screen.top + y * screen.scale + screen.scale // 2
                    if display.width > display.height:
                        col, row = y, display.height - 1 - x
                    else:
                        col, row = display.width - 1 - x, display.height - 1 - y
                    return screen.tree_pad.tap(row, col)

                self.assertTrue(tap_block(0, 5))
                self.assertEqual(screen.pattern, 0)
                self.assertTrue(tap_block(screen.columns // 2, 5))
                self.assertEqual(screen.pattern, 1)
                self.assertEqual(screen.lights, before)
                self.assertEqual(len(display.calls[-len(before):]), len(before))
                self.assertEqual(display.calls[-len(before)][-1], 0xFFFFFF)
                self.assertTrue(tap_block(screen.columns // 2, 5))
                self.assertEqual(screen.pattern, 0)
                self.assertEqual(display.calls[-len(before)][-1], before[0][2])
                self.assertFalse(tap_block(screen.columns // 2, 32))
                self.assertEqual(screen.pattern, 0)

    def test_snow_moves_wraps_and_avoids_tree_and_close_button(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, module = self.make_screen(*dimensions)
                screen.after_open()
                screen.snow = [(0, 0, False), (screen.columns // 2, 4, False),
                               (1, len(module.ART) - 1, False), (2, 5, False)]
                x, y, size = screen._snow_rect(2, 6)
                screen.close_button.col, screen.close_button.row = x, y
                display.fill_rect(x, y, size, size, module.WHITE)
                screen._snow_step()
                first = screen._snow_rect(0, 1)
                self.assertEqual(display.pixel(*first[:2]), module.WHITE)
                self.assertFalse(screen.snow[1][2])
                self.assertEqual(screen.snow[2][1], 0)
                self.assertFalse(screen.snow[3][2])
                self.assertEqual(display.pixel(x, y), module.WHITE)
                screen._snow_step()
                self.assertEqual(display.pixel(*first[:2]), screen.sky)
                self.assertEqual(display.pixel(*screen._snow_rect(0, 2)[:2]), module.WHITE)
                self.assertEqual(display.pixel(x, y), module.WHITE)

    def test_alternating_pattern_flips_light_groups_under_lock(self):
        screen, display, module = self.make_screen(480, 320)
        screen.after_open()
        screen.pattern = 1
        screen.phase = 0
        before = list(screen.lights)
        display.calls.clear()

        class StopAnimation(Exception):
            pass

        class Clock:
            elapsed = 0

            async def sleep_ms(self, milliseconds):
                if self.elapsed >= 1000:
                    raise StopAnimation()
                self.elapsed += milliseconds

        module.asyncio = Clock()
        snow_times = []
        def snow_step():
            self.assertTrue(FakeScreen.rfsh_lock.held)
            snow_times.append(module.asyncio.elapsed)

        screen._snow_step = snow_step
        original = screen._block

        def draw(x, y, color):
            self.assertTrue(FakeScreen.rfsh_lock.held)
            original(x, y, color)

        screen._block = draw
        with self.assertRaises(StopAnimation):
            asyncio.run(screen.blink())
        count = len(before)
        self.assertEqual(len(display.calls), count * 2)
        self.assertEqual(display.calls[0][-1], before[0][2])
        self.assertEqual(display.calls[1][-1], module.WHITE)
        self.assertEqual(display.calls[count][-1], module.WHITE)
        self.assertEqual(display.calls[count + 1][-1], before[1][2])
        self.assertEqual(screen.lights, before)
        self.assertEqual(snow_times, [200, 400, 600, 800, 1000])

    def test_lights_change_color_at_random_intervals_under_lock(self):
        screen, display, module = self.make_screen(480, 320)
        screen.after_open()
        display.calls.clear()

        class StopAnimation(Exception):
            pass

        class Clock:
            delays = []

            async def sleep_ms(self, milliseconds):
                if sum(self.delays) >= 950:
                    raise StopAnimation()
                self.delays.append(milliseconds)

        class Random:
            values = iter((0, 0, 0, 650, 1, 1, 0))

            def randrange(self, upper):
                value = next(self.values)
                self.assert_range(value, upper)
                return value

            @staticmethod
            def assert_range(value, upper):
                assert 0 <= value < upper

        clock = Clock()
        module.asyncio = clock
        module.random = Random()
        snow_times = []
        screen._snow_step = lambda: snow_times.append(sum(clock.delays))
        before = list(screen.lights)
        original = screen._block

        def draw(x, y, color):
            self.assertTrue(FakeScreen.rfsh_lock.held)
            original(x, y, color)

        screen._block = draw
        with self.assertRaises(StopAnimation):
            asyncio.run(screen.blink())
        self.assertEqual(snow_times, [200, 400, 600, 800])
        self.assertEqual(sum(clock.delays), 950)
        self.assertEqual(len(display.calls), 2)
        for i in (0, 1):
            self.assertNotEqual(screen.lights[i][2], before[i][2])
            self.assertEqual(display.calls[i][-1], screen.lights[i][2])
            self.assertIn(screen.lights[i][2], screen.light_colors)
        self.assertEqual(screen.lights[2:], before[2:])


if __name__ == "__main__":
    unittest.main()

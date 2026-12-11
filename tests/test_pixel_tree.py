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

            def show(self):
                self.shown = True

        widgets.CloseButton = CloseButton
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
        self.assertEqual(len(set(direct.pixels)), 8)

    def test_blink_alternates_and_holds_refresh_lock(self):
        screen, display, module = self.make_screen(480, 320)
        screen.after_open()
        display.calls.clear()

        class StopAnimation(Exception):
            pass

        class Clock:
            count = 0

            async def sleep_ms(self, milliseconds):
                self.count += 1
                if self.count > 2:
                    raise StopAnimation()

        module.asyncio = Clock()
        original = screen._block

        def draw(x, y, color):
            self.assertTrue(FakeScreen.rfsh_lock.held)
            original(x, y, color)

        screen._block = draw
        with self.assertRaises(StopAnimation):
            asyncio.run(screen.blink())
        count = len(screen.lights)
        self.assertEqual(len(display.calls), count * 2)
        self.assertEqual(display.calls[0][-1], module.WHITE)
        self.assertEqual(display.calls[count][-1], screen.lights[0][2])
        self.assertEqual(display.calls[count + 1][-1], module.WHITE)


if __name__ == "__main__":
    unittest.main()

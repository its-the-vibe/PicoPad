import ast
import asyncio
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


class FakeDisplay:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.calls = []

    def line(self, x1, y1, x2, y2, color):
        self.calls.append(("line", x1, y1, x2, y2, color))

    def ellipse(self, x, y, rx, ry, color, fill):
        self.calls.append(("ellipse", x, y, rx, ry, color, fill))

    def pixel(self, x, y, color):
        self.calls.append(("pixel", x, y, color))

    def fill_rect(self, x, y, width, height, color):
        self.calls.append(("fill_rect", x, y, width, height, color))


class FakeLock:
    async def __aenter__(self):
        self.held = True

    async def __aexit__(self, *args):
        self.held = False


class FakeScreen:
    rfsh_lock = FakeLock()

    def reg_task(self, coro, on_change=False):
        self.registered = on_change
        coro.close()


class XmasTreeTest(unittest.TestCase):
    def make_screen(self, width, height):
        source = Path(__file__).resolve().parents[1] / "xmas_tree_screen.py"
        display = FakeDisplay(width, height)
        tgui = types.ModuleType("gui.core.tgui")
        tgui.Screen, tgui.ssd = FakeScreen, display
        colors = types.ModuleType("gui.core.colors")
        widgets = types.ModuleType("gui.widgets")
        close_calls = []
        widgets.CloseButton = lambda writer, **kwargs: close_calls.append((writer, kwargs))
        modules = {
            "gui": types.ModuleType("gui"),
            "gui.core": types.ModuleType("gui.core"),
            "gui.core.tgui": tgui,
            "gui.core.colors": colors,
            "gui.widgets": widgets,
        }
        for i, name in enumerate(("BLACK", "BLUE", "LIGHTRED", "RED", "GREY", "YELLOW", "DARKBLUE",
                                  "CYAN", "MAGENTA", "DARKGREEN", "LIGHTGREEN", "GREEN", "WHITE")):
            setattr(colors, name, i)
        spec = importlib.util.spec_from_file_location("xmas_tree_screen", source)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(module)
        writer = object()
        screen = module.XmasTreeScreen(writer)
        self.assertEqual(close_calls, [(writer, {"bgcolor": colors.BLACK})])
        return screen, display, vars(module)

    def test_menu_passes_writer_to_tree_and_opens_quote_without_arguments(self):
        source = Path(__file__).resolve().parents[1] / "main.py"
        tree = ast.parse(source.read_text())
        nodes = [node for node in tree.body if getattr(node, "name", None) in ("menubutton", "MenuScreen")]
        buttons = []
        changes = []

        class MenuBase:
            @staticmethod
            def change(screen, **kwargs):
                changes.append((screen, kwargs))

        def button(*args, **kwargs):
            buttons.append(kwargs["callback"])

        writer = object()
        quote, xmas = object(), object()
        namespace = {
            "Screen": MenuBase, "Button": button, "wri": writer,
            "QuoteScreen": quote, "XmasTreeScreen": xmas, "closebutton": lambda writer: None,
        }
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), namespace)
        namespace["MenuScreen"]()
        for callback in buttons:
            callback(None)
        self.assertEqual(changes, [(quote, {"args": ()}), (xmas, {"args": (writer,)})])

    def test_portrait_layout_rotates_into_landscape_framebuffer(self):
        portrait, direct, _ = self.make_screen(320, 480)
        landscape, rotated, _ = self.make_screen(480, 320)
        portrait.after_open()
        landscape.after_open()
        self.assertTrue(portrait.registered)
        self.assertTrue(landscape.registered)
        self.assertEqual(portrait._point(0, 0), (319, 479))
        self.assertEqual(portrait._point(319, 479), (0, 0))
        self.assertEqual(landscape._point(0, 0), (0, 319))
        self.assertEqual(landscape._point(319, 479), (479, 0))
        self.assertEqual(len(direct.calls), len(rotated.calls))
        for original, transformed in zip(direct.calls, rotated.calls):
            kind = original[0]
            if kind == "line":
                _, x1, y1, x2, y2, color = original
                self.assertEqual(transformed, (kind, 479 - y1, x1, 479 - y2, x2, color))
            elif kind == "fill_rect":
                _, x, y, width, height, color = original
                self.assertEqual(transformed, (kind, 480 - y - height, x, height, width, color))
            else:
                self.assertEqual(transformed[:3], (kind, 479 - original[2], original[1]))
                self.assertEqual(transformed[3:], original[3:])
        for call in direct.calls:
            if call[0] == "line":
                self.assertTrue(0 <= call[1] < 320 and 0 <= call[3] < 320)
                self.assertTrue(0 <= call[2] < 480 and 0 <= call[4] < 480)
            elif call[0] == "ellipse":
                self.assertTrue(call[3] <= call[1] < 320 - call[3])
                self.assertTrue(call[4] <= call[2] < 480 - call[4])
            elif call[0] == "fill_rect":
                self.assertTrue(0 <= call[1] and call[1] + call[3] <= 320)
                self.assertTrue(0 <= call[2] and call[2] + call[4] <= 480)

    def test_presents_have_colored_boxes_and_crossed_ribbons(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, colors = self.make_screen(*dimensions)
                screen.after_open()

                def rectangle_color(x, y):
                    x, y = screen._point(x, y)
                    for kind, left, top, width, height, color in reversed(
                        [call for call in display.calls if call[0] == "fill_rect"]
                    ):
                        if left <= x < left + width and top <= y < top + height:
                            return color
                    return None

                for x, y, width, height, box, ribbon in (
                    (54, 427, 60, 38, "RED", "WHITE"),
                    (128, 422, 60, 43, "BLUE", "YELLOW"),
                    (201, 432, 60, 33, "YELLOW", "RED"),
                ):
                    self.assertEqual(rectangle_color(x + 4, y + 4), colors[box])
                    self.assertEqual(rectangle_color(x + width // 2, y + 4), colors[ribbon])
                    self.assertEqual(rectangle_color(x + 4, y + height // 2), colors[ribbon])

    def test_sparkle_toggles_and_locks_framebuffer(self):
        screen, display, namespace = self.make_screen(480, 320)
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

        class Random:
            def randrange(self, upper):
                return 0

        namespace["asyncio"] = Clock()
        namespace["random"] = Random()
        original = screen._ornament

        def draw(index):
            self.assertTrue(FakeScreen.rfsh_lock.held)
            original(index)

        screen._ornament = draw
        with self.assertRaises(StopAnimation):
            asyncio.run(screen.sparkle())
        self.assertFalse(screen.lit[0])
        self.assertEqual([call[0] for call in display.calls], ["ellipse", "pixel", "ellipse"])


if __name__ == "__main__":
    unittest.main()

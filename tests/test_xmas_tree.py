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
        self.pixels = [0] * (width * height)

    @staticmethod
    def rgb(red, green, blue):
        return (red << 16) | (green << 8) | blue

    def line(self, x1, y1, x2, y2, color):
        self.calls.append(("line", x1, y1, x2, y2, color))
        dx, dy = abs(x2 - x1), -abs(y2 - y1)
        sx, sy = (1 if x1 < x2 else -1), (1 if y1 < y2 else -1)
        error = dx + dy
        while True:
            self.pixels[y1 * self.width + x1] = color
            if x1 == x2 and y1 == y2:
                break
            twice = 2 * error
            if twice >= dy:
                error += dy
                x1 += sx
            if twice <= dx:
                error += dx
                y1 += sy

    def ellipse(self, x, y, rx, ry, color, fill):
        self.calls.append(("ellipse", x, y, rx, ry, color, fill))
        for dy in range(-ry, ry + 1):
            for dx in range(-rx, rx + 1):
                if dx * dx * ry * ry + dy * dy * rx * rx <= rx * rx * ry * ry:
                    self.pixels[(y + dy) * self.width + x + dx] = color

    def pixel(self, x, y, color=None):
        if color is None:
            return self.pixels[y * self.width + x]
        self.calls.append(("pixel", x, y, color))
        self.pixels[y * self.width + x] = color

    def fill_rect(self, x, y, width, height, color):
        self.calls.append(("fill_rect", x, y, width, height, color))
        for row in range(y, y + height):
            self.pixels[row * self.width + x:row * self.width + x + width] = [color] * width

    def fill(self, color):
        self.calls.append(("fill", color))
        self.pixels[:] = [color] * len(self.pixels)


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
        class CloseButton:
            def __init__(self, writer, **kwargs):
                close_calls.append((writer, kwargs))
                self.shown = False

            def show(self):
                self.shown = True

        widgets.CloseButton = CloseButton
        pads = []

        class Pad:
            def __init__(self, writer, row, col, *, width, height, callback, args=()):
                self.row, self.col, self.width, self.height = row, col, width, height
                self.callback, self.args = callback, args
                pads.append(self)

            def tap(self, row, col):
                if self.row <= row <= self.row + self.height and self.col <= col <= self.col + self.width:
                    self.rr, self.rc = row - self.row, col - self.col
                    self.callback(self, *self.args)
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
        for i, name in enumerate(("BLACK", "BLUE", "LIGHTRED", "RED", "GREY", "YELLOW", "DARKBLUE",
                                  "CYAN", "MAGENTA", "DARKGREEN", "LIGHTGREEN", "GREEN", "WHITE")):
            setattr(colors, name, i)
        spec = importlib.util.spec_from_file_location("xmas_tree_screen", source)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(module)
        class Random:
            count = 0

            def randrange(self, upper):
                value = self.count % upper
                self.count += 1
                return value

        module.random = Random()
        module.test_pads = pads
        writer = object()
        screen = module.XmasTreeScreen(writer)
        self.assertEqual(close_calls, [(writer, {"bgcolor": colors.BLACK})])
        return screen, display, vars(module)

    def test_menu_routes_to_xmas_submenu_and_both_trees(self):
        source = Path(__file__).resolve().parents[1] / "main.py"
        tree = ast.parse(source.read_text())
        nodes = [node for node in tree.body if getattr(node, "name", None)
                 in ("menubutton", "MenuScreen", "XmasMenuScreen")]
        buttons = []
        changes = []
        closes = []

        class MenuBase:
            @staticmethod
            def change(screen, **kwargs):
                changes.append((screen, kwargs))

        def button(*args, **kwargs):
            buttons.append(kwargs["callback"])

        writer = object()
        quote, xmas, pixel, system_screen, system = (object() for _ in range(5))
        namespace = {
            "Screen": MenuBase, "Button": button, "wri": writer,
            "QuoteScreen": quote, "XmasTreeScreen": xmas, "PixelTreeScreen": pixel,
            "SystemScreen": system_screen, "system": system,
            "closebutton": lambda writer: closes.append(writer),
        }
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), namespace)
        namespace["MenuScreen"]()
        self.assertEqual(len(buttons), 3)
        for callback in buttons:
            callback(None)
        self.assertEqual(changes, [(quote, {"args": ()}),
                                   (namespace["XmasMenuScreen"], {"args": ()}),
                                   (system_screen, {"args": (writer, system)})])
        buttons.clear()
        changes.clear()
        namespace["XmasMenuScreen"]()
        self.assertEqual(len(buttons), 2)
        for callback in buttons:
            callback(None)
        self.assertEqual(changes, [(xmas, {"args": (writer,)}),
                                   (pixel, {"args": (writer,)})])
        self.assertEqual(closes, [writer, writer])

    def test_portrait_layout_rotates_into_landscape_framebuffer(self):
        portrait, direct, _ = self.make_screen(320, 480)
        landscape, rotated, _ = self.make_screen(480, 320)
        portrait.after_open()
        landscape.after_open()
        self.assertTrue(portrait.registered)
        self.assertTrue(landscape.registered)
        self.assertTrue(portrait.close_button.shown)
        self.assertTrue(landscape.close_button.shown)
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

    def test_tapping_each_present_changes_only_its_color_in_both_orientations(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, namespace = self.make_screen(*dimensions)
                screen.after_open()
                self.assertEqual([present[4] for present in screen.presents], [0, 1, 2])
                pads = namespace["test_pads"]
                self.assertEqual(len(pads), 4)
                for index, (x, y, width, height, _) in enumerate(screen.presents):
                    before = [present[4] for present in screen.presents]
                    col, row = screen._point(x + 4, y + 4)
                    self.assertTrue(pads[index].tap(row, col))
                    after = [present[4] for present in screen.presents]
                    self.assertNotEqual(before[index], after[index])
                    self.assertEqual(before[:index] + before[index + 1:],
                                     after[:index] + after[index + 1:])
                    self.assertEqual(display.pixel(col, row), namespace["PRESENT_COLORS"][after[index]][0])
                    self.assertFalse(pads[index].tap(0, 0))
                screen.after_open()
                self.assertEqual([present[4] for present in screen.presents], after)
                self.assertEqual(len(pads), 4)

    def test_tapping_visible_branch_changes_only_that_tier(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, namespace = self.make_screen(*dimensions)
                screen.after_open()
                screen.lit[0] = True
                screen._ornament(0)
                points = [(160, 375), (160, 290), (160, 150)]
                ornaments = [display.pixel(*screen._point(x, y)) for x, y, _, _ in screen.ornaments]
                present = display.pixel(*screen._point(58, 431))
                snow = list(screen.snow)
                colors = list(screen.branch_colors)
                for index, (x, y) in enumerate(points):
                    col, row = screen._point(x, y)
                    self.assertTrue(screen.tree_pad.tap(row, col))
                    self.assertNotEqual(screen.branch_colors[index], colors[index])
                    self.assertEqual(display.pixel(col, row), screen.branch_colors[index])
                    self.assertEqual(screen.branch_colors[:index] + screen.branch_colors[index + 1:],
                                     colors[:index] + colors[index + 1:])
                    self.assertEqual([display.pixel(*screen._point(px, py))
                                      for px, py, _, _ in screen.ornaments], ornaments)
                    self.assertEqual(display.pixel(*screen._point(58, 431)), present)
                    self.assertEqual(screen.snow, snow)
                    colors = list(screen.branch_colors)
                col, row = screen._point(30, 150)
                self.assertTrue(screen.tree_pad.tap(row, col))
                self.assertEqual(screen.branch_colors, colors)
                screen.after_open()
                self.assertEqual(screen.branch_colors, colors)
                self.assertEqual(len(namespace["test_pads"]), 4)

    def test_branch_cycles_through_intermediate_green(self):
        screen, display, namespace = self.make_screen(480, 320)
        screen.after_open()
        col, row = screen._point(160, 375)
        initial = screen.branch_colors[0]
        self.assertEqual(initial, namespace["LIGHTGREEN"])
        screen.tree_pad.tap(row, col)
        intermediate = screen.branch_colors[0]
        self.assertEqual(intermediate, display.rgb(0, 176, 0))
        self.assertEqual(display.pixel(col, row), intermediate)
        screen.tree_pad.tap(row, col)
        self.assertEqual(screen.branch_colors[0], namespace["GREEN"])
        screen.tree_pad.tap(row, col)
        screen.tree_pad.tap(row, col)
        self.assertEqual(screen.branch_colors[0], initial)

    def test_snow_moves_restores_gradient_and_avoids_obstacles(self):
        for dimensions in ((320, 480), (480, 320)):
            with self.subTest(dimensions=dimensions):
                screen, display, colors = self.make_screen(*dimensions)
                screen.after_open()
                screen.snow = [(10, 10, False), (20, 20, False), (30, 478, False)]
                obstacle = screen._point(20, 23)
                display.pixel(*obstacle, colors["RED"])
                screen._snow_step()
                self.assertNotEqual(screen._sky_color(0), screen._sky_color(479))
                self.assertEqual(display.pixel(*screen._point(10, 13)), colors["WHITE"])
                self.assertEqual(display.pixel(*obstacle), colors["RED"])
                self.assertFalse(screen.snow[1][2])
                self.assertEqual(screen.snow[2][1], 2)
                screen._snow_step()
                self.assertEqual(display.pixel(*screen._point(10, 13)), screen._sky_color(13))
                self.assertEqual(display.pixel(*screen._point(10, 16)), colors["WHITE"])
                self.assertEqual(display.pixel(*obstacle), colors["RED"])

    def test_sparkle_toggles_and_locks_framebuffer(self):
        screen, display, namespace = self.make_screen(480, 320)
        screen.after_open()
        screen.snow = []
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

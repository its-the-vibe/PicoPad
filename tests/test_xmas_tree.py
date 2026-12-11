import ast
import asyncio
from pathlib import Path
import unittest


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
        source = Path(__file__).resolve().parents[1] / "main.py"
        tree = ast.parse(source.read_text())
        node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "XmasTreeScreen")
        display = FakeDisplay(width, height)
        namespace = {
            "Screen": FakeScreen,
            "ssd": display,
            "closebutton": lambda writer: None,
            "wri": object(),
            "asyncio": asyncio,
            "random": None,
        }
        for i, name in enumerate(("LIGHTRED", "RED", "GREY", "YELLOW", "DARKBLUE",
                                  "CYAN", "MAGENTA", "DARKGREEN", "LIGHTGREEN", "GREEN", "WHITE")):
            namespace[name] = i
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), "exec"), namespace)
        return namespace["XmasTreeScreen"](), display, namespace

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

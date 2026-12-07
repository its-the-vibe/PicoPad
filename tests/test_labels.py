import ast
from pathlib import Path
import unittest


class LabelsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1] / "main.py"
        tree = ast.parse(source.read_text())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "labels")
        module = ast.Module(body=[function], type_ignores=[])
        namespace = {"Label": lambda writer, row, col, text: (writer, row, col, text)}
        exec(compile(module, str(source), "exec"), namespace)
        cls.labels = staticmethod(namespace["labels"])

    def setUp(self):
        self.writer = type("Writer", (), {"height": 17})()

    def test_wraps_words_and_returns_positioned_labels(self):
        result = self.labels(self.writer, 10, 5, "one two three four", 7)
        self.assertEqual(result, [
            (self.writer, 10, 5, "one two"),
            (self.writer, 27, 5, "three"),
            (self.writer, 44, 5, "four"),
        ])

    def test_splits_long_words_without_losing_text(self):
        result = self.labels(self.writer, 0, 0, "hi abcdefghij x", 4)
        self.assertEqual([label[3] for label in result], ["hi", "abcd", "efgh", "ij x"])

    def test_exact_width_and_whitespace(self):
        result = self.labels(self.writer, 0, 0, "  four \n five  ", 4)
        self.assertEqual([label[3] for label in result], ["four", "five"])
        self.assertEqual(self.labels(self.writer, 0, 0, " \n ", 4), [])

    def test_rejects_nonpositive_width(self):
        for width in (0, -1):
            with self.subTest(width=width), self.assertRaises(ValueError):
                self.labels(self.writer, 0, 0, "text", width)


if __name__ == "__main__":
    unittest.main()

"""Made-up clicks never show these two faults, so the rules are checked here and the real mouse in scripts/check_clicks.py."""
from pathlib import Path
import re
import unittest

from hush.app import part_of_window

QML = Path(__file__).resolve().parent.parent / "hush" / "qml"


class PressTests(unittest.TestCase):
    def test_nothing_opens_while_the_button_is_still_down(self):
        """A panel opened on the press sees the same click as one outside itself and closes at once."""
        for file in QML.glob("*.qml"):
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                for body in re.findall(r"onPressed\w*\s*:\s*(\{.*|[^;}]*)", line):
                    self.assertNotRegex(body, r"\.(open|popup)\(", f"{file.name}:{number}")

    def test_edges_resize_and_the_rest_belongs_to_hush(self):
        ask = lambda x, y, edge=8: part_of_window(x, y, 100, 50, 900, 650, edge)
        self.assertEqual([ask(101, 300), ask(899, 300), ask(500, 51), ask(101, 51), ask(899, 51), ask(500, 649), ask(101, 649), ask(899, 649)],
                         [10, 11, 12, 13, 14, 15, 16, 17])
        self.assertEqual([ask(500, 300), ask(500, 64), ask(100, 50, 0)], [1, 1, 1])


if __name__ == "__main__":
    unittest.main()

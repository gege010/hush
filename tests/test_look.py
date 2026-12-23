import json
from pathlib import Path
import re
import unittest

QML = Path(__file__).parent.parent / "hush" / "qml"


def light(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(a, b):
    a, b = sorted((light(a), light(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


class RoomTests(unittest.TestCase):
    def test_every_room_is_readable_by_day_and_night(self):
        rooms = json.loads(re.search(r"ROOMS = (\{.*\})", (QML / "rooms.js").read_text(encoding="utf-8"), re.S)[1])
        self.assertGreaterEqual(len(rooms), 6)
        for name, looks in rooms.items():
            for time, c in looks.items():
                for text in ("ink", "soft", "lamp"):
                    for ground in ("paper", "room", "lift"):
                        self.assertGreaterEqual(contrast(c[text], c[ground]), 4.5, f"{name} {time}: {text} on {ground}")
                self.assertGreaterEqual(contrast(c["lamp"], "#10141a" if time == "dark" else "#ffffff"), 4.5, f"{name} {time}: button text")

    def test_colors_live_in_the_theme(self):
        allowed = {"Theme.qml", "Dialogue.qml", "Sheet.qml", "Command.qml", "Btn.qml", "Toggle.qml", "WinBtn.qml"}          # shadows, scrims and white on red
        for path in QML.glob("*.qml"):
            if path.name not in allowed:
                self.assertEqual(re.findall(r'"#[0-9a-fA-F]{6,8}"', path.read_text(encoding="utf-8")), [], path.name)

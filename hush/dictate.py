"""Shortcuts that work from any app, and speaking into any app: the words are typed where the cursor is (Windows)."""
import ctypes
import sys
import threading

# Other apps may already own a shortcut, so the first free one is used.
HOTKEYS = (("Ctrl+Alt+Space", 0x0002 | 0x0001), ("Ctrl+Alt+Shift+Space", 0x0002 | 0x0001 | 0x0004), ("Ctrl+Win+Shift+Space", 0x0002 | 0x0008 | 0x0004))
# Three keys together, because Ctrl+Alt with a letter types accents on many keyboards.
RECORD, OFF_RECORD, HUSH_BACK = ((f"Ctrl+Alt+Shift+{letter}", 0x0002 | 0x0001 | 0x0004, ord(letter)) for letter in "ROH")


class Hotkey(threading.Thread):
    """One shortcut. choices: [(name, modifiers, key)], the first free one is used."""

    def __init__(self, on_press, choices=tuple((*keys, 0x20) for keys in HOTKEYS)):
        super().__init__(daemon=True)
        self.on_press, self.choices, self.ready, self.ok, self.thread_id = on_press, choices, threading.Event(), False, None
        self.name = choices[0][0]

    def run(self):
        from ctypes import wintypes as w
        user = ctypes.windll.user32
        self.thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        for name, keys, key in self.choices:
            if user.RegisterHotKey(None, 1, 0x4000 | keys, key):
                self.ok, self.name = True, name
                break
        self.ready.set()
        message = w.MSG()
        while self.ok and user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == 0x0312:
                self.on_press()
        if self.ok:
            user.UnregisterHotKey(None, 1)

    def stop(self):
        if self.thread_id:
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, 0x0012, 0, 0)


def supported():
    return sys.platform == "win32"


def type_text(text):
    """Send characters to the focused window as if typed. Returns how many key events were accepted."""
    from ctypes import wintypes as w

    class Key(ctypes.Structure):
        _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]

    class Union(ctypes.Union):
        _fields_ = [("key", Key), ("pad", ctypes.c_byte * 32)]

    class Input(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", Union)]
    raw = text.encode("utf-16-le")
    units = [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]
    events = (Input * (len(units) * 2))()
    for i, unit in enumerate(units):
        for j, flags in enumerate((0x0004, 0x0004 | 0x0002)):
            events[i * 2 + j].type = 1
            events[i * 2 + j].u.key = Key(0, unit, flags, 0, 0)
    return ctypes.windll.user32.SendInput(len(events), events, ctypes.sizeof(Input))

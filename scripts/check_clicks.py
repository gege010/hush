"""Click everything with the real mouse in a real window, with sample data only. Windows only.
python scripts/check_clicks.py PAGE...      home meetings bin tasks ask record meeting:0-2 settings:0-5 frame
touch/PAGE clicks what is not a button: lines, names, cards, sliders.
Reports a press that does not arrive exactly once, a panel that opens and closes by itself, and a button that changes nothing."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys
import tempfile
import threading
import time

asked = sys.argv[1:] or ["home"]
root = Path(__file__).resolve().parent
os.environ["LOOK"] = os.environ.get("LOOK", "line=bars")
sys.argv = ["screens.py", os.environ.get("TEMP", "."), os.environ.get("MODE", "dark"), os.environ.get("LANG_", "id")]
os.environ["HUSH_MODELS"] = tempfile.mkdtemp()          # this clicks Delete as well, so never the shared models
source = (root / "screens.py").read_text(encoding="utf-8")
exec(compile(source[:source.index("steps = []")], str(root / "screens.py"), "exec"))
from unittest.mock import patch
from PySide6.QtCore import QEvent, QObject, QPointF, Qt
from PySide6.QtQuick import QQuickItem
from hush import catalog, net


def refuse(*a, **k):
    raise OSError("no network in this check")


net.open_url = catalog.install = refuse
assert paths.models_dir() == Path(os.environ["HUSH_MODELS"]) and str(paths.library_dir()).startswith(home), "this must not see anything real"
from hush import system
system.autostart = lambda on=None: False          # writes to the registry
for model in ("whisper-small", "parakeet-v3"):          # looks installed, holds nothing
    (paths.models_dir() / model).mkdir(parents=True)
    (paths.models_dir() / model / ".ready").write_text("ok")
import hush.backend as backend
backend.QDesktopServices = type("Quiet", (), {"openUrl": staticmethod(lambda url: True)})


def silent(rec, mic=None, speaker=None):          # a recording without a microphone
    rec.began = time.monotonic() - rec.first
    rec.writer = threading.Thread(target=rec._drain, daemon=True)
    rec.writer.start()
    rec._track("mic", 16000, 1)


audio.Recorder.start = silent
user = ctypes.windll.user32
user.WindowFromPoint.argtypes, user.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND


class Mouse(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("data", wintypes.DWORD), ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("mouse", Mouse)]


def send(flags):
    one = Input(0, Mouse(0, 0, 0, flags, 0, 0))
    user.SendInput(1, ctypes.byref(one), ctypes.sizeof(one))


def ours(x, y):
    owner = wintypes.DWORD()
    user.GetWindowThreadProcessId(wintypes.HWND(user.WindowFromPoint(wintypes.POINT(x, y))), ctypes.byref(owner))
    return owner.value == os.getpid()          # never click in a window of somebody else


def spin(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.002)


class Presses(QObject):
    """Counts what reaches the window. A button hides a second press, a line or a panel does not."""
    count = 0
    def eventFilter(self, item, event):
        self.count += item is window and event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick)
        return False


presses = Presses()
app.installEventFilter(presses)


def click(item):
    before = presses.count
    done_ = press(item)
    spin(0.03)
    if done_ and presses.count - before != 1:
        problems.append(f"{presses.count - before} PRESSES FROM ONE CLICK at {kind(item)}")
    return done_


def press(item):
    spot, ratio, screen_ = window.mapToGlobal(item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()), window.devicePixelRatio(), window.screen().geometry().topLeft()
    x, y = round(screen_.x() + (spot.x() - screen_.x()) * ratio), round(screen_.y() + (spot.y() - screen_.y()) * ratio)
    user.SetCursorPos(x - 2, y); send(1); spin(0.03)
    user.SetCursorPos(x, y); send(1); spin(0.09)
    where = wintypes.POINT()
    user.GetCursorPos(ctypes.byref(where))
    if (where.x, where.y) != (x, y) or not ours(x, y):
        return False
    send(2); spin(0.05); send(4)
    return True


def items():
    left = [window.contentItem()]
    while left:
        item = left.pop()
        if item.isVisible() and item.opacity() > 0.05:
            yield item
            left += item.childItems()


def kind(item):
    return item.metaObject().className().split("_QML")[0]


def buttons(inside=None):
    found = []
    for item in items():
        meta = item.metaObject()
        if meta.indexOfSignal("clicked()") < 0 or not item.isEnabled() or item.width() < 4:
            continue
        spot = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        if not (0 < spot.x() < window.width() and 0 < spot.y() < window.height()):
            continue
        up, clipped = item.parentItem(), False
        chain = []
        while up:
            chain.append(up)
            if up.clip() and not up.contains(up.mapFromScene(spot)):
                clipped = True
            up = up.parentItem()
        if clipped or inside is not None and inside not in chain:
            continue
        found.append((round(spot.y()), round(spot.x()), kind(item), str(item.property("text") or item.property("tip") or item.property("shown") or "")[:34], item))
    return sorted(found, key=lambda f: f[:4])




def popups():
    """Menus and dialogs belong to the item that declares them, also inside lists, so every item is asked."""
    left, found = [window.contentItem()], {}
    while left:
        item = left.pop()
        left += item.childItems()
        for child in item.children():
            if child.metaObject().indexOfProperty("closePolicy") >= 0:
                found[id(child)] = child
    for child in window.findChildren(QObject):
        if child.metaObject().indexOfProperty("closePolicy") >= 0:
            found[id(child)] = child
    return list(found.values())


go = lambda *a: QMetaObject.invokeMethod(window, "go", *(Q_ARG("QVariant", v) for v in (*a, "")[:2]))


def touchable():
    """What answers a press without being a button: lines, names, cards and sliders."""
    found = []
    for item in items():
        handlers = [c.metaObject().className() for c in item.children()]
        area = kind(item) == "QQuickMouseArea" and item.isEnabled() and item.height() < window.height() - 100 and item.height() != 44
        if not area and "QQuickTapHandler" not in handlers:
            continue
        spot, up, seen = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)), item.parentItem(), True
        while up:
            seen = seen and (not up.clip() or up.contains(up.mapFromScene(spot)))
            up = up.parentItem()
        if seen and 0 < spot.x() < window.width() and 44 < spot.y() < window.height():
            found.append((round(spot.y()), round(spot.x()), kind(item), "", item))
    return sorted(found, key=lambda f: f[:4])


def same(key, rows_):
    """The button that was listed, although something above it may have moved it a little."""
    near = [b for b in rows_ if b[2:4] == key[2:]]
    return min(near, key=lambda b: abs(b[0] - key[0]) + abs(b[1] - key[1]), default=None)


def visit(page):
    name, _, extra = page.partition(":")
    for popup in popups():
        if alive(popup):
            QMetaObject.invokeMethod(popup, "close")
    if hush.rec and name != "record":
        hush.finish(True)
    hush.stopWork()
    for waiting in list(hush.waiting):
        hush.leaveQueue(waiting)
    end = time.monotonic() + 3
    while (hush.job or not hush.jobs.empty()) and time.monotonic() < end:
        spin(0.02)
    hush.clearChat()
    for key, value in FIXED.items():
        if hush.setting(key) != value:
            hush.set(key, value)
    if name in ("meetings", "bin"):
        hush.set("shelf", True)
    if hush.rec and hush.rec.off_record:
        hush.toggleOffRecord()
    if hush.rec and hush.rec.paused:
        hush.togglePause()
    if name == "record":
        hush.rec or hush.record("Uji", "")
        go("record")
    elif name == "meeting":
        hush.lib.set_segments(uid, rows); hush.lib.update(uid, notes=NOTES, binned="", duration=160, state="ready")
        hush.changed.emit(); hush.open(uid)
        view = next(i for i in window.findChildren(QQuickItem) if kind(i) == "MeetingView")
        for key, value in FRESH.items():
            view.setProperty(key, value)
        view.setProperty("panel", int(extra or 0))
        extra = ""
    elif name == "bin":
        if not hush.lib.list(binned=True):
            hush.lib.update(hush.lib.new("Dibuang"), binned="2026-12-20 10:00:00"); hush.changed.emit()
        go("meetings", "::bin")
    elif name == "settings":
        go("settings")
    else:
        go("home" if name == "frame" else name)
    spin(0.12)
    if extra:
        strips = [i for i in items() if kind(i) == "Tabs"]
        for strip in strips[:1]:
            QMetaObject.invokeMethod(strip, "picked", Q_ARG(int, int(extra)))
    spin(0.25)


def native():
    """The file dialog of Windows, when one is open."""
    found = []

    def look(handle, _):
        owner, name = wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        user.GetWindowThreadProcessId(wintypes.HWND(handle), ctypes.byref(owner))
        user.GetClassNameW(wintypes.HWND(handle), name, 64)
        if owner.value == os.getpid() and name.value == "#32770" and user.IsWindowVisible(wintypes.HWND(handle)):
            found.append(handle)
        return True
    user.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(look), 0)
    return found


def alive(popup, name="visible"):
    try:
        return bool(popup.property(name))
    except RuntimeError:          # a list made its rows anew
        return False


problems, done = [], set()
FIXED = {k: hush.setting(k) for k in ("ui_language", "language", "template", "keep_audio", "audio_days")}          # a language picked by a click would rename every button
FRESH = {"aside": True, "finding": False, "editing": False, "playing": False}


def state():
    return window.grabWindow()


def differs(a, b):
    a, b = a.convertToFormat(a.Format.Format_RGB32), b.convertToFormat(b.Format.Format_RGB32)
    if a.size() != b.size():
        return 1.0
    x, y = (np.frombuffer(i.constBits(), np.uint8).reshape(i.height(), i.bytesPerLine())[:, : i.width() * 4].astype(int) for i in (a, b))
    return float((np.abs(x - y).max(axis=1) > 12).mean()) if len(x) else 0.0


links_wanted = lambda text: text in [hush._text[k] for k in ("import", "import_file", "choose_folder", "backup_make", "export") if k in hush._text]


def try_one(page, entry, trail=""):
    top, left, what, text, item = entry
    name = f"{page}{trail} > {what} '{text}' at {left},{top}"
    count, flips = [], []
    links = []
    item.clicked.connect(lambda *a: count.append(1))
    watched = [(p, alive(p)) for p in popups()]
    for popup, _ in watched:
        popup.visibleChanged.connect(lambda p=popup: flips.append((round(time.monotonic(), 2), id(p), alive(p))))
    if what == "WinBtn" and text == hush._text["close"]:
        return print("skip ", name, "(ends this check; packaging/try_setup.ps1 closes the window for real)")
    before = state()
    if not click(item):
        return problems.append("NOT REACHED " + name)
    spin(0.38)
    if what == "WinBtn":
        print("ok   ", name, f"clicked {len(count)}, window {window.visibility().name}, visible {window.isVisible()}")
        window.showMaximized(); window.raise_(); window.requestActivate(); spin(0.8)
        return None if len(count) == 1 else problems.append(f"PRESSED {len(count)} TIMES {name}")
    end = time.monotonic() + 1.5
    while links_wanted(text) and not native() and time.monotonic() < end:
        spin(0.05)
    if native():
        for handle in native():
            user.PostMessageW(wintypes.HWND(handle), 0x0010, 0, 0)          # close it again
        spin(0.7)
        print("ok   ", name, "Windows dialog", "" if not native() else "STILL OPEN", flush=True)
        window.requestActivate()
        return
    if links_wanted(text):
        problems.append(f"NO DIALOG {name}")
    after = state()
    opened = [p for p, was in watched if alive(p) and not was]
    shut = {f[1] for f in flips if f[2]} & {f[1] for f in flips if not f[2]}
    if len(count) != 1:
        problems.append(f"PRESSED {len(count)} TIMES {name}")
    if shut and not opened and len([f for f in flips if f[2]]) >= 1 and flips[-1][2] is False and what not in ("MenuRow",):
        problems.append(f"FLICKER {name} {flips}")
    if differs(before, after) < 0.002 and what != "NavRow":
        problems.append(f"NOTHING SEEN {name}")
    print("ok   ", name, "opened" if opened else "", flush=True)
    return opened


window.setFlag(Qt.WindowType.WindowStaysOnTopHint, True)
window.showMaximized() if os.environ.get("FULL", "1") == "1" else window.show()
window.raise_(); window.requestActivate(); spin(1.2)
limit = time.monotonic() + float(os.environ.get("SECONDS", "52"))
for page in [a[6:] for a in asked if a.startswith("touch/")]:
    visit(page)
    for key in [b[:4] for b in touchable()][:int(os.environ.get("MOST", "14"))]:
        if time.monotonic() > limit:
            problems.append(f"OUT OF TIME at touch/{page} {key}"); break
        visit(page)
        if page.startswith("tasks"):
            hush.lib.set_segments(uid, rows); hush.lib.update(uid, notes=NOTES); hush.changed.emit(); spin(0.2)
        if not touchable():
            problems.append(f"MISSED touch/{page} {key}"); continue
        item = min(touchable(), key=lambda b: abs(b[0] - key[0]) + abs(b[1] - key[1]))[4]
        name = f"{page} > touch {key[2]} at {key[1]},{key[0]}, {item.width():.0f}x{item.height():.0f}"
        before = {id(p) for p in popups() if alive(p)}
        first = state()
        if not click(item):
            problems.append("NOT REACHED " + name); continue
        spin(0.4)
        opened = [p for p in popups() if alive(p) and id(p) not in before]
        change = differs(first, state())
        print("ok   ", name, "opened" if opened else "", f"{change:.3f}", flush=True)
        if change < 0.0005:
            problems.append("NOTHING SEEN " + name)
for page in [a for a in asked if not a.startswith("touch/")]:
    visit(page)
    lead = 0 if page == "frame" else side_edge if (side_edge := 64 if window.property("slim") else 218) else 0
    wanted = [b[:4] for b in buttons() if page == "frame" or (b[1] > lead and b[0] > 44)]
    if page == "frame":
        wanted = [w for w in wanted if w[1] < 218 or w[0] <= 44]
    for key in wanted:
        if key[2:] in done and key[3] and page != "frame":
            continue
        done.add(key[2:])
        if time.monotonic() > limit:
            problems.append(f"OUT OF TIME at {page} {key}"); break
        visit(page)
        entry = same(key, buttons())
        if not entry:
            problems.append(f"MISSED {page} {key}"); continue
        opened = try_one(page, entry)
        for popup in opened or ():
            inner = [b[:4] for b in buttons(popup.property("contentItem"))]
            for sub in inner:
                if sub[2:] in done and sub[3] and sub[2] != "Btn" or time.monotonic() > limit:
                    continue
                done.add(sub[2:])
                if not alive(popup):
                    visit(page)
                    again = same(key, buttons())
                    if not again or not click(again[4]):
                        problems.append(f"MISSED {page} > {key[3]} > {sub[3]}")
                        continue
                    spin(0.38)
                popup = next((p for p in popups() if alive(p)), None)
                part = popup and same(sub, buttons(popup.property("contentItem")))
                if part:
                    try_one(page, part, f" > {key[3]}")
                else:
                    problems.append(f"MISSED {page} > {key[3]} > {sub[3]}")
print("\n" + ("\n".join(problems) or "Everything answered."), flush=True)
os._exit(bool(problems))

"""Starts the window."""
import os
from pathlib import Path
import sys


def part_of_window(x, y, left, top, right, bottom, edge):
    """The answer Windows expects: 10 to 17 for an edge or a corner that resizes, 1 for the inside."""
    across = 1 if x < left + edge else 2 if x >= right - edge else 0
    down = 3 if y < top + edge else 6 if y >= bottom - edge else 0
    return 9 + across + down if across or down else 1


def native_frame(window, backend):
    """Hush draws its own title bar (see Main.qml). Give the window back what Windows removes with the old one:
    snapping, minimising from the taskbar, the system menu and round corners."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes
    user, handle = ctypes.windll.user32, wintypes.HWND(int(window.winId()))
    user.GetWindowLongPtrW.restype = user.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    user.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    style = user.GetWindowLongPtrW(handle, -16)
    user.SetWindowLongPtrW(handle, -16, style | 0x00010000 | 0x00020000 | 0x00080000)          # maximise, minimise, system menu
    user.SetWindowPos(handle, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
    corner = ctypes.c_int(2)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 33, ctypes.byref(corner), 4)
    from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QTimer
    user.IsZoomed.argtypes = user.GetDpiForWindow.argtypes = [wintypes.HWND]

    class OnePress(QAbstractNativeEventFilter):
        """Windows asks which part of the window is under the pointer. With a frame of its own Qt uses that question to send
        a press as well, so every click arrives twice: panels close again and lines stay pressed. Hush answers instead."""
        def nativeEventFilter(self, kind, message):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message != 0x0084 or msg.hWnd != handle.value:          # WM_NCHITTEST
                return False, 0
            box = wintypes.RECT()
            user.GetWindowRect(handle, ctypes.byref(box))
            x, y = ctypes.c_short(msg.lParam & 0xFFFF).value, ctypes.c_short(msg.lParam >> 16 & 0xFFFF).value
            dpi = user.GetDpiForWindow(handle)
            edge = 0 if user.IsZoomed(handle) else user.GetSystemMetricsForDpi(32, dpi) + user.GetSystemMetricsForDpi(92, dpi)
            return True, part_of_window(x, y, box.left, box.top, box.right, box.bottom, edge)
    window.one_press = OnePress()          # Qt does not keep it
    QCoreApplication.instance().installNativeEventFilter(window.one_press)

    def outer():
        box = wintypes.RECT()
        user.GetWindowRect(handle, ctypes.byref(box))
        return [box.left, box.top, box.right - box.left, box.bottom - box.top]

    def settle():
        """Qt adds a few pixels on every start, so the last size is put back exactly as Windows measured it."""
        kept = backend.kept_place()
        if len(kept.get("outer", [])) == 4 and window.property("aim") and not window.property("wasFull"):
            user.SetWindowPos(handle, None, *kept["outer"], 0x0004 | 0x0010)
    backend.outer = outer
    QTimer.singleShot(0, window, settle)


def build(root=None, background=True, quiet=False):
    """Returns (app, engine, backend). Tests call this too."""
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon
    from PySide6.QtQml import QQmlApplicationEngine
    from . import paths, system
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    app.setOrganizationName("Hush")
    app.setApplicationName("Hush")
    app.setWindowIcon(QIcon(str(paths.assets("hush.ico" if sys.platform == "win32" else "hush.svg"))))
    QFontDatabase.addApplicationFont(str(paths.assets("instrumentsans.ttf")))
    app.setFont(QFont("Instrument Sans"))
    from .backend import Backend
    backend = Backend(root, background)
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("hush", backend)
    from .hardware import less_motion
    engine.rootContext().setContextProperty("lessMotion", less_motion())
    engine.rootContext().setContextProperty("trayIcon", QUrl.fromLocalFile(str(paths.assets("hush.ico" if sys.platform == "win32" else "hush.svg"))))
    engine.rootContext().setContextProperty("startQuiet", quiet and backend.setting("background"))
    from . import __version__
    engine.rootContext().setContextProperty("appVersion", __version__)
    engine.load(QUrl.fromLocalFile(str(paths.resource("qml", "Main.qml"))))
    if not engine.rootObjects():
        raise SystemExit("The interface could not be loaded.")
    window = engine.rootObjects()[0]
    native_frame(window, backend)

    def curtain():
        on = backend.setting("private_screen")
        if on != curtain.on:
            curtain.on = on
            system.hide_from_screens(app.allWindows(), on)
    curtain.on = False
    backend.settingsChanged.connect(curtain)
    curtain()
    app.aboutToQuit.connect(backend.shutdown)
    return app, engine, backend


def main():
    if "--share" in sys.argv:
        from .share import main as share
        return share(sys.argv[sys.argv.index("--share") + 1:])
    if "--check" in sys.argv:
        from .selfcheck import run
        return run(*sys.argv[sys.argv.index("--check") + 1:][:2])
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Hush.Hush")
    from PySide6.QtGui import QGuiApplication
    from . import system
    first = QGuiApplication(sys.argv[:1])
    if "--quit" in sys.argv:
        return system.quit_running()
    link = next((uid for a in sys.argv[1:] if (uid := system.linked(a))), "")
    order = next((a[2:].encode() for a in sys.argv[1:] if a in ("--record", "--finish")), b"")
    if system.knock(order or (b"open " + link.encode() if link else b"show")) is not None:          # two copies must not share one library
        return 0
    if order == b"finish":          # nothing is running, so nothing is being recorded
        return 0
    system.keep_log()
    first.setQuitOnLastWindowClosed(False)          # Main.qml decides: closing may only hide the window
    app, engine, backend = build(quiet="--quiet" in sys.argv)

    def answer(word):
        if word == b"quit":
            if backend.rec:
                return b"recording"
            from PySide6.QtCore import QTimer
            QTimer.singleShot(50, lambda: first.exit(0))          # quit() would ask the window, which only hides
        elif word == b"record":          # for a key on the desk or a script. A link on a web page cannot do this
            backend.on_main(lambda: backend.record("", ""))
        elif word == b"finish":
            backend.on_main(lambda: backend.finish(True))
        elif word != b"alive":
            if word.startswith(b"open "):
                backend.follow(word[5:].decode("ascii", "ignore"))
            backend.shown.emit()
        return b"ok"
    door = system.open_door(answer)
    window = engine.rootObjects()[0]
    if link:
        backend.follow(link)
    if order == b"record":
        backend.on_main(lambda: backend.record("", ""))
    first.commitDataRequest.connect(lambda _: window.setProperty("leaving", True))          # Windows is signing out
    code = first.exec()
    door.close()
    backend.shutdown()
    del engine
    return code

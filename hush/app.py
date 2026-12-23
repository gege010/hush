"""Starts the window."""
import os
from pathlib import Path
import sys


def native_frame(window):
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


def build(root=None, background=True):
    """Returns (app, engine, backend). Tests call this too."""
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon
    from PySide6.QtQml import QQmlApplicationEngine
    from . import paths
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
    from . import __version__
    engine.rootContext().setContextProperty("appVersion", __version__)
    engine.load(QUrl.fromLocalFile(str(paths.resource("qml", "Main.qml"))))
    if not engine.rootObjects():
        raise SystemExit("The interface could not be loaded.")
    window = engine.rootObjects()[0]

    native_frame(window)
    app.aboutToQuit.connect(backend.shutdown)
    return app, engine, backend


def _door_name():
    import hashlib
    from . import paths
    return "hush-" + hashlib.sha256(str(paths.library_dir()).encode()).hexdigest()[:16]


def show_running():
    """Two copies must not share one library. A second start only brings the first window forward."""
    from PySide6.QtNetwork import QLocalSocket
    socket = QLocalSocket()
    socket.connectToServer(_door_name())
    found = socket.waitForConnected(300)
    socket.close()
    return found


def listen_for_second_start(show):
    from PySide6.QtNetwork import QLocalServer
    door = QLocalServer()
    QLocalServer.removeServer(_door_name())          # left behind by a crash on macOS and Linux
    door.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    door.newConnection.connect(lambda: (door.nextPendingConnection().close(), show()))
    door.listen(_door_name())
    return door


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
    first = QGuiApplication(sys.argv[:1])
    if show_running():
        return 0
    app, engine, backend = build()
    window = engine.rootObjects()[0]
    door = listen_for_second_start(lambda: (window.show(), window.raise_(), window.requestActivate()))
    code = first.exec()
    door.close()
    del engine
    return code

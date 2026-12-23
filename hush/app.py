"""Starts the window."""
import os
from pathlib import Path
import sys


def paint_title_bar(window, dark):
    """Windows 11: make the title bar the colour of the page beneath it."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes
    set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
    set_attribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    paper = 0x262B20 if dark else 0xFBFCFB          # 0x00BBGGRR
    for attribute, value in ((20, int(dark)), (35, paper)):
        ctypes.c_uint(value)
        number = ctypes.c_uint(value)
        set_attribute(int(window.winId()), attribute, ctypes.byref(number), 4)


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
    engine.rootContext().setContextProperty("appIcon", QUrl.fromLocalFile(str(paths.assets("hush.svg"))))
    from .hardware import less_motion
    engine.rootContext().setContextProperty("lessMotion", less_motion())
    engine.load(QUrl.fromLocalFile(str(paths.resource("qml", "Main.qml"))))
    if not engine.rootObjects():
        raise SystemExit("The interface could not be loaded.")
    window = engine.rootObjects()[0]

    def repaint():
        from PySide6.QtCore import Qt
        mode = backend.setting("appearance")
        paint_title_bar(window, mode == "dark" or mode == "system" and app.styleHints().colorScheme() == Qt.ColorScheme.Dark)
    repaint()
    backend.settingsChanged.connect(repaint)
    app.styleHints().colorSchemeChanged.connect(repaint)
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

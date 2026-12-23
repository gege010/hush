# -*- mode: python ; coding: utf-8 -*-
"""python -m PyInstaller --noconfirm Hush.spec"""
import re
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

windows, mac = sys.platform == "win32", sys.platform == "darwin"
a = Analysis(
    ["hush/__main__.py"], pathex=["."],
    datas=[("hush/qml", "hush/qml"), ("assets", "assets"), ("extension", "extension"), ("LICENSE", ".")] + collect_data_files("faster_whisper"),
    binaries=collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("sherpa_onnx"),
    hiddenimports=["faster_whisper", "tokenizers", "av", "PySide6.QtQuick", "PySide6.QtMultimedia", "PySide6.QtSvg"],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWidgets", "torch", "tensorflow", "matplotlib", "PIL", "mcp", "hf_xet"])

# The QML hook brings every Qt module it can find. Hush draws with Qt Quick only.
unused = re.compile(r"WebEngine|WebView|WebChannel|Quick3D|Qt63D|Charts|DataVis|Graphs|Pdf|VirtualKeyboard|Location|Positioning|Sensors|Scxml|StateMachine"
                    r"|RemoteObjects|TextToSpeech|SpatialAudio|Bluetooth|Nfc|SerialPort|Designer|Quick3DPhysics|Test\b|QuickTest|Timeline|Particles|Lottie"
                    r"|FluentWinUI3|Fusion|Imagine|Material|Universal|qmltooling|translations|opengl32sw|QtSql|sqldrivers|qmlls|Httpserver|Help", re.I)


def keep(entry):
    name = entry[0].replace("\\", "/")
    return not (name.startswith("PySide6/") and unused.search(name))


a.binaries = [e for e in a.binaries if keep(e)]
a.datas = [e for e in a.datas if keep(e)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Hush", console=False, upx=False,
          icon="assets/hush.ico" if windows else None)
bundle = COLLECT(exe, a.binaries, a.datas, name="Hush", upx=False)
if mac:
    app = BUNDLE(bundle, name="Hush.app", icon="assets/hush.icns", bundle_identifier="org.hush.studio",
                 info_plist={"NSMicrophoneUsageDescription": "Hush records the microphone you choose, only while you are recording.",
                             "NSHighResolutionCapable": True})

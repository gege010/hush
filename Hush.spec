# -*- mode: python ; coding: utf-8 -*-
"""python -m PyInstaller --noconfirm Hush.spec"""
from pathlib import Path
import re
import subprocess
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

windows, mac = sys.platform == "win32", sys.platform == "darwin"
version = re.search(r'__version__ = "(.+?)"', Path("hush/__init__.py").read_text())[1]
Path("build").mkdir(exist_ok=True)
subprocess.run([sys.executable, "scripts/licences.py", "build/licences.txt"], check=True)

a = Analysis(
    ["hush/__main__.py"], pathex=["."],
    datas=[("hush/qml", "hush/qml"), ("assets", "assets"), ("build/licences.txt", "assets"), ("extension", "extension"), ("LICENSE", ".")] + collect_data_files("faster_whisper"),
    binaries=collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("sherpa_onnx"),
    hiddenimports=["faster_whisper", "tokenizers", "PySide6.QtQuick", "PySide6.QtMultimedia", "PySide6.QtSvg", "PySide6.QtNetwork"],
    # speech.py puts empty modules in place of av and huggingface_hub: Hush decodes with Qt and downloads through net.py.
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWidgets", "torch", "tensorflow", "matplotlib", "PIL", "mcp", "av", "huggingface_hub", "hf_xet", "pydantic",
              "pydantic_core", "yaml", "win32com", "pythoncom", "pywintypes", "sympy", "onnxruntime.quantization", "onnxruntime.transformers", "onnxruntime.tools", "numpy.f2py", "numpy.testing"])

# The QML hook brings every Qt module it can find. Hush draws with Qt Quick only.
unused = re.compile(r"WebEngine|WebView|WebChannel|Quick3D|Qt63D|Charts|DataVis|Graphs|Pdf|VirtualKeyboard|Location|Positioning|Sensors|Scxml|StateMachine"
                    r"|RemoteObjects|TextToSpeech|SpatialAudio|Bluetooth|Nfc|SerialPort|Designer|Quick3DPhysics|Test\b|QuickTest|Timeline|Particles|Lottie"
                    r"|FluentWinUI3|Fusion|Imagine|Material|Universal|qmltooling|translations|opengl32sw|QtSql|sqldrivers|qmlls|Httpserver|Help"
                    r"|StyleKit|assetdownloader|wavefrontmesh|sharedimage|LocalStorage|VectorImage|CanvasPainter|Quick3DUtils|Qt5Compat|Qt6?ShaderTools|MultimediaWidgets|OpenGLWidgets", re.I)


def keep(entry):
    name = entry[0].replace("\\", "/")
    if re.match(r"onnxruntime/capi/onnxruntime\.|onnxruntime\.dll|sherpa_onnx/lib/(lib)?sherpa-onnx-c(xx)?-api|lib(crypto|ssl)-3-x64", name):
        return False          # second copies, and interfaces for other languages
    return not (name.startswith("PySide6/") and unused.search(name))


a.binaries = [e for e in a.binaries if keep(e)]
a.datas = [e for e in a.datas if keep(e)]

about = None
if windows:          # what Explorer and Task Manager show
    from PyInstaller.utils.win32.versioninfo import FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo
    numbers = tuple(int(n) for n in version.split(".")) + (0,)
    words = {"CompanyName": "Hush", "FileDescription": "Hush", "FileVersion": version, "InternalName": "Hush", "LegalCopyright": "MIT licence",
             "OriginalFilename": "Hush.exe", "ProductName": "Hush", "ProductVersion": version}
    about = VSVersionInfo(FixedFileInfo(numbers, numbers), [StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in words.items()])]), VarFileInfo([VarStruct("Translation", [1033, 1200])])])

pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Hush", console=False, upx=False,
          icon="assets/hush.ico" if windows else None, version=about)
bundle = COLLECT(exe, a.binaries, a.datas, name="Hush", upx=False)
if mac:
    app = BUNDLE(bundle, name="Hush.app", icon="assets/hush.icns", bundle_identifier="org.hush.studio",
                 version=version, info_plist={"NSMicrophoneUsageDescription": "Hush records the microphone you choose, only while you are recording.",
                             "NSHighResolutionCapable": True})

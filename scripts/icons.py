"""Rebuild assets/hush.ico, hush.icns and the extension icon from assets/hush.svg."""
from pathlib import Path
import struct

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

root = Path(__file__).resolve().parent.parent
app = QGuiApplication(["icons", "-platform", "offscreen"])
drawing = QSvgRenderer(str(root / "assets/hush.svg"))


def png(size):
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    drawing.render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


sizes = (16, 20, 24, 32, 40, 48, 64, 256)
images = [png(s) for s in sizes]
head, at = struct.pack("<HHH", 0, 1, len(sizes)), 6 + 16 * len(sizes)
for size, data in zip(sizes, images):
    head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), at)
    at += len(data)
(root / "assets/hush.ico").write_bytes(head + b"".join(images))
parts = b"".join(kind + struct.pack(">I", len(data) + 8) + data for kind, data in ((k, png(s)) for k, s in (
    (b"icp4", 16), (b"icp5", 32), (b"ic07", 128), (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024))))
(root / "assets/hush.icns").write_bytes(b"icns" + struct.pack(">I", len(parts) + 8) + parts)
(root / "extension/icon.png").write_bytes(png(128))

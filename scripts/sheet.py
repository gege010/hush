"""Put screenshots side by side: python scripts/sheet.py OUT.png COLUMNS IN.png..."""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

out, columns, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
images = [QImage(n) for n in names]
wide = 2000 // columns
images = [i.scaledToWidth(wide, Qt.TransformationMode.SmoothTransformation) for i in images]
tall = max(i.height() for i in images)
sheet = QImage(wide * columns, tall * -(-len(images) // columns), QImage.Format.Format_RGB32)
painter = QPainter(sheet)
for n, image in enumerate(images):
    painter.drawImage(n % columns * wide, n // columns * tall, image)
painter.end()
sheet.save(out)

"""Make every picture in the README again: python scripts/readme.py [heads]          heads: only the drawn header"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QImage, QPainterPath

root = Path(__file__).resolve().parent.parent
docs = root / "docs"
WORDS = {
    "en": (("Meeting notes that never", "leave your computer."), "Off the record"),
    "id": (("Catatan rapat yang tidak pernah", "keluar dari komputer Anda."), "Off the record"),
}
WIDE, TALL, LINE = 1200, 540, 390
# Who speaks from where to where, and how loud each swing is. None is a part that was not recorded.
TALKS = [("Rani", 84, 330, (26, 54, 74, 46, 62, 30)), ("Dimas", 330, 548, (34, 66, 48, 80, 40)), (None, 548, 748, ()), ("Sari", 748, 924, (30, 58, 44, 24)), ("Rani", 924, 1116, (36, 70, 50, 22))]
VOICES = {"light": ("#2c5a9a", "#8a5c0a"), "dark": ("#8db8f2", "#e3b862")}


def outline(text, x, y, size, weight, spacing=0.0):
    """GitHub shows a drawing without our typeface, so the words are drawn as shapes."""
    font = QFont("Instrument Sans")
    font.setPixelSize(size)
    font.setWeight(QFont.Weight(weight))
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    path = QPainterPath()
    path.addText(QPointF(x, y), font, text)
    out, n = [], 0
    while n < path.elementCount():
        e = path.elementAt(n)
        if e.type == QPainterPath.ElementType.CurveToElement:
            points = [path.elementAt(n + k) for k in range(3)]
            out.append("C" + " ".join(f"{p.x:.1f} {p.y:.1f}" for p in points))
            n += 3
        else:
            out.append(f"{'M' if e.type == QPainterPath.ElementType.MoveToElement else 'L'}{e.x:.1f} {e.y:.1f}")
            n += 1
    return "".join(out) + "Z", QFontMetricsF(font).horizontalAdvance(text)


def swing(left, right, loud):
    """One voice: the line goes up and down and comes back to rest at both ends."""
    step, x, out, up = (right - left) / (2 * len(loud)), left, [f"M{left} 0"], -1
    for one in loud:
        for height in (one, one * 0.82):
            out.append(f"C{x + step * .36:.1f} {up * height * 1.33:.1f} {x + step * .64:.1f} {up * height * 1.33:.1f} {x + step:.1f} 0")
            x, up = x + step, -up
    return "".join(out)


def head(language, mode):
    rooms = re.search(r'"library": \{(.*?)\n  \}', (root / "hush/qml/rooms.js").read_text(encoding="utf-8"), re.S)[1]
    c = json.loads(re.search(rf'"{mode}": (\{{.*?\}})', rooms)[1])
    color = dict(zip(("Rani", "Dimas", "Sari"), (c["lamp"], *VOICES[mode])))
    lines, hidden = WORDS[language]
    size = 70 if language == "en" else 62
    parts = [f'<rect width="{WIDE}" height="{TALL}" rx="28" fill="{c["paper" if mode == "dark" else "room"]}"/>',
             f'<g transform="translate(84 52) scale(.17)"><rect x="8" y="8" width="240" height="240" rx="58" fill="{c["lamp"]}"/><path d="M44 128C52 128 54 66 66 66S80 190 93 190 107 88 119 88 131 154 142 154 152 128 164 128H212" fill="none" stroke="{c["paper"] if mode == "dark" else "#fff"}" stroke-width="17" stroke-linecap="round" stroke-linejoin="round"/></g>',
             f'<path fill="{c["ink"]}" d="{outline("Hush", 140, 83, 30, 600)[0]}"/>']
    for n, line in enumerate(lines):
        parts.append(f'<path fill="{c["ink"]}" d="{outline(line, 81, 184 + n * (size + 6), size, 500, -1.2)[0]}"/>')
    parts.append(f'<path d="M0 {LINE}H84M1116 {LINE}H{WIDE}" stroke="{c["lamp"]}" stroke-width="5"/>')
    for n, (who, left, right, loud) in enumerate(TALKS):
        words = who or hidden
        shape, wide = outline(words, 0, 0, 25, 600 if who else 500)
        parts.append(f'<path transform="translate({(left + right - wide) / 2:.1f} {TALL - 26})" fill="{color.get(who, c["soft"])}" d="{shape}"/>')
        if who:
            parts.append(f'<g transform="translate(0 {LINE})"><path class="v" style="animation-delay:{n * .55:.2f}s" d="{swing(left, right, loud)}" fill="none" stroke="{color[who]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></g>')
        else:
            parts += [f'<circle cx="{x}" cy="{LINE}" r="3" fill="{c["soft"]}"/>' for x in range(left + 18, right - 8, 18)]
    # It plays through once and then rests, and stays still for people who asked for less motion.
    style = "@media(prefers-reduced-motion:no-preference){.v{animation:v 1.5s cubic-bezier(.3,0,.2,1) both}@keyframes v{0%{transform:scaleY(.01)}45%{transform:scaleY(1.12)}70%{transform:scaleY(.9)}100%{transform:none}}}"
    name = f"Hush. {' '.join(lines)}"
    (docs / f"head-{mode}{'.id' if language == 'id' else ''}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDE}" height="{TALL}" viewBox="0 0 {WIDE} {TALL}" role="img" aria-label="{name}"><style>{style}</style>{"".join(parts)}</svg>\n', encoding="utf-8", newline="\n")


def screens(job):
    place, mode, language, page, more = job
    subprocess.run([sys.executable, root / "scripts/screens.py", place, mode, language, *page.split()], env=os.environ | {"QT_SCALE_FACTOR": "1.6", "PLAIN": "1"} | more, check=True, capture_output=True)
    return Path(place), mode, language


def main():
    app = QGuiApplication(sys.argv[:1] + ["-platform", "offscreen"])
    QFontDatabase.addApplicationFont(str(root / "assets/instrumentsans.ttf"))
    for language in WORDS:
        for mode in VOICES:
            head(language, mode)
    if "heads" in sys.argv:
        return
    with tempfile.TemporaryDirectory() as place:
        jobs = [(f"{place}/big", mode, language, "meeting", {"SIZE": "1180x770", "QT_SCALE_FACTOR": "1.3"}) for mode in VOICES for language in WORDS]
        jobs += [(f"{place}/small", mode, language, "ask record", {"SIZE": "940x640"}) for mode in VOICES for language in WORDS]
        looks = [("library", "light"), ("observatory", "dark"), ("snowfall", "light"), ("theatre", "dark"), ("gallery", "light"), ("harbour", "dark")]
        jobs += [(f"{place}/{room}", mode, "en", "home", {"SIZE": "1180x770", "QT_SCALE_FACTOR": "1", "LOOK": f"room={room}"}) for room, mode in looks]
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(screens, jobs))
        for mode in VOICES:
            for language in WORDS:
                for page, folder in (("meeting", "big"), ("ask", "small"), ("record", "small")):
                    QImage(f"{place}/{folder}/{page}-{mode}-{language}.png").save(str(docs / f"{page}-{mode}{'.id' if language == 'id' else ''}.webp"), "WEBP", 88)
        sheet = f"{place}/rooms.png"
        subprocess.run([sys.executable, root / "scripts/sheet.py", sheet, "3", *[f"{place}/{room}/home-{mode}-en.png" for room, mode in looks]], check=True)
        QImage(sheet).save(str(docs / "rooms.webp"), "WEBP", 88)


main()

"""Notes as Markdown, Word, PDF or subtitles."""
import html
import re

from .library import clock, render_transcript, seconds

STAMP = re.compile(r"\[(\d+(?::\d\d){1,2})\]")


def blocks(markdown):
    """[(kind, text, done)] with kind in h1 h2 task bullet p."""
    out = []
    for line in markdown.splitlines():
        line = line.strip()
        if not line:
            continue
        if match := re.match(r"(#{1,3}) +(.*)", line):
            out.append(("h1" if len(match[1]) == 1 else "h2", match[2], False))
        elif match := re.match(r"[-*] \[([ xX])\] +(.*)", line):
            out.append(("task", match[2], match[1] != " "))
        elif match := re.match(r"[-*•] +(.*)", line):
            out.append(("bullet", match[1], False))
        else:
            out.append(("p", line, False))
    return out


def inline(text, link="", muted=""):
    """Escape text, apply bold, and turn [12:30] into a link when asked."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)

    def stamp(match):
        if link:
            return f'<a href="{link}{seconds(match[1])}" style="color:{muted};text-decoration:none">{match[1]}</a>'
        return f'<span style="color:{muted or "#777"}">{match[1]}</span>'
    return STAMP.sub(stamp, text)


def markdown(meeting, segments, words):
    out = [f"# {meeting['title']}", "", meeting["notes"]]
    if meeting["jottings"].strip():
        out += ["", f"## {words['my_notes']}", "", meeting["jottings"]]
    if segments:
        out += ["", f"## {words['transcript']}", "", render_transcript(segments).replace("\n", "  \n")]
    return "\n".join(out).strip() + "\n"


def page(path, meeting, segments, words):
    """One file that opens in any browser and loads nothing from the internet."""
    out, listing = [], False
    for kind, text, done in blocks(meeting["notes"]):
        if (kind in ("bullet", "task")) != listing:
            listing = not listing
            out.append("<ul>" if listing else "</ul>")
        body = inline(text)
        out.append(f"<h2>{body}</h2>" if kind in ("h1", "h2") else f"<li>{body}</li>" if kind == "bullet"
                   else f'<li class="task"><input type="checkbox" disabled{" checked" if done else ""}> {body}</li>' if kind == "task" else f"<p>{body}</p>")
    out.append("</ul>" if listing else "")
    if meeting["jottings"].strip():
        out.append(f"<h2>{html.escape(words['my_notes'])}</h2><p>" + inline(meeting["jottings"]).replace("\n", "<br>") + "</p>")
    if segments:
        out.append(f"<details><summary>{html.escape(words['transcript'])}</summary>" + "".join(
            f"<p><time>{clock(r['start'])}</time> <b>{html.escape(r['speaker'])}</b> {html.escape(r['text'])}</p>" for r in segments) + "</details>")
    title = html.escape(meeting["title"] or "Hush")
    path.write_text(f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>
:root{{color-scheme:light dark;--lamp:light-dark(#0b6b4b,#6fd3a7)}}body{{max-width:42rem;margin:4rem auto;padding:0 1.5rem;font:17px/1.6 system-ui;background:light-dark(#fbfcfb,#1b2520);color:light-dark(#14211b,#e8efeb)}}
h1{{font-size:2.2rem;line-height:1.15;font-weight:600;letter-spacing:-.02em}}h2{{font-size:1.2rem;margin:2rem 0 .4rem}}ul{{padding-left:1.2rem}}.task{{list-style:none;margin-left:-1.2rem}}
summary{{cursor:pointer;margin-top:2.5rem;font-weight:600;color:var(--lamp)}}time{{color:var(--lamp);font-variant-numeric:tabular-nums}}</style></head><body><h1>{title}</h1>{''.join(out)}</body></html>""", encoding="utf-8")


def docx(path, meeting, segments, words):
    from docx import Document
    from docx.shared import Pt, RGBColor
    doc = Document()
    doc.styles["Normal"].font.name, doc.styles["Normal"].font.size = "Calibri", Pt(11)
    doc.add_heading(meeting["title"] or "Hush", 0)

    def runs(paragraph, text):
        for part in re.split(r"(\*\*.+?\*\*|\[\d+(?::\d\d){1,2}\])", text):
            run = paragraph.add_run(part.strip("*") if part.startswith("**") else part)
            run.bold = part.startswith("**")
            if STAMP.fullmatch(part):
                run.font.size, run.font.color.rgb = Pt(9), RGBColor(0x77, 0x7F, 0x7B)
    for kind, text, done in blocks(meeting["notes"]):
        if kind in ("h1", "h2"):
            doc.add_heading(text, 1)
        else:
            runs(doc.add_paragraph(("☑ " if done else "☐ ") if kind == "task" else "", style="List Bullet" if kind == "bullet" else None), text)
    if meeting["jottings"].strip():
        doc.add_heading(words["my_notes"], 1)
        for line in meeting["jottings"].splitlines():
            doc.add_paragraph(line)
    if segments:
        doc.add_heading(words["transcript"], 1)
        for row in segments:
            paragraph = doc.add_paragraph()
            runs(paragraph, f"[{clock(row['start'])}] ")
            if row["speaker"]:
                paragraph.add_run(row["speaker"] + "  ").bold = True
            paragraph.add_run(row["text"])
    doc.save(str(path))


def sheet(meeting, segments, words):
    body = [f"<h1>{html.escape(meeting['title'])}</h1>"]
    for kind, text, done in blocks(meeting["notes"]):
        mark = ("☑ " if done else "☐ ") if kind == "task" else "•&nbsp; " if kind == "bullet" else ""
        body.append(f"<h2>{inline(text)}</h2>" if kind in ("h1", "h2") else f"<p>{mark}{inline(text)}</p>")
    if meeting["jottings"].strip():
        body.append(f"<h2>{words['my_notes']}</h2>" + "".join(f"<p>{html.escape(l)}</p>" for l in meeting["jottings"].splitlines()))
    if segments:
        body.append(f"<h2>{words['transcript']}</h2>")
        body += [f"<p><span style='color:#777'>{clock(s['start'])}</span>&nbsp; " + (f"<b>{html.escape(s['speaker'])}</b>&nbsp; " if s["speaker"] else "")
                 + html.escape(s["text"]) + "</p>" for s in segments]
    return ("<style>body{font-family:'Instrument Sans','Segoe UI';font-size:10.5pt;color:#15201b}h1{font-size:20pt}"
            "h2{font-size:12.5pt;margin-top:16px}p{margin:4px 0;line-height:135%}</style>" + "".join(body))


def snippet(meeting, segments, words, about):
    """For the clipboard: the target keeps its own typeface."""
    body = sheet(meeting, segments, words).split("</style>", 1)[1]
    return body.replace("</h1>", f"</h1><p><span style='color:#777'>{html.escape(about)}</span></p>", 1)


def pdf(path, meeting, segments, words):
    from PySide6.QtCore import QMarginsF
    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(QMarginsF(18, 18, 18, 18), QPageLayout.Unit.Millimeter)
    writer.setTitle(meeting["title"])
    document = QTextDocument()
    document.setHtml(sheet(meeting, segments, words))
    document.print_(writer)


def srt(segments):
    def stamp(value):
        ms = int(value * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    return "\n".join(f"{i}\n{stamp(s['start'])} --> {stamp(max(s['end'], s['start'] + 0.5))}\n" + (f"{s['speaker']}: " if s["speaker"] else "") + s["text"] + "\n"
                     for i, s in enumerate(segments, 1))


def read_text(path):
    """Text from any program: UTF-8, what Notepad calls Unicode, or the old Windows encoding."""
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def read_subtitles(text):
    """SRT or VTT to segments."""
    rows = []
    stamp = r"(?:(\d+):)?(\d+):(\d+)[.,](\d+)"
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        match = re.search(stamp + r"\s*-->\s*" + stamp, block)
        if not match:
            continue
        g = [int(v or 0) for v in match.groups()]
        words = " ".join(block[match.end():].split("\n")[1:])
        voice = re.match(r"<v(?:\.\S+)? ([^>]+)>", words)
        words = re.sub(r"<[^>]+>", "", words).strip()
        speaker = voice[1] if voice else ""
        if not speaker and (named := re.match(r"([A-Z][\w .'-]{1,40}): (.+)", words)):
            speaker, words = named.groups()
        if words:
            rows.append({"start": g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, "end": g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                         "speaker": speaker, "text": words})
    return rows

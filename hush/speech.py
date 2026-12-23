"""Speech to text with Whisper, after a meeting and while it happens."""
from difflib import SequenceMatcher
import gc
import os
import queue
import threading

import numpy as np

from . import catalog
from .audio import CALL, MIC, RATE, decode, track_kind, tracks

_lock = threading.Lock()
_loaded = (None, None)


def available():
    return [m.id for m in catalog.of_kind("speech") if catalog.installed(m.id)]


def live_model(preferred):
    """Turbo is accurate but slow on a processor, so live text uses a lighter model when there is one."""
    have = available()
    if preferred == "whisper-turbo":
        for lighter in ("whisper-small", "whisper-base"):
            if lighter in have:
                return lighter
    return preferred if preferred in have else (have[0] if have else None)


def _model(model_id):
    global _loaded
    if _loaded[0] != model_id:
        from faster_whisper import WhisperModel
        _loaded = (None, None)
        gc.collect()
        threads = max(2, (os.cpu_count() or 4) // 2)
        _loaded = (model_id, WhisperModel(str(catalog.folder(model_id)), device="cpu", compute_type="int8", cpu_threads=threads))
    return _loaded[1]


def unload():
    global _loaded
    with _lock:
        _loaded = (None, None)
        gc.collect()


CODES = """af am ar as az ba be bg bn bo br bs ca cs cy da de el en es et eu fa fi fo fr gl gu ha haw he hi hr ht hu hy id is it ja jw ka kk km kn ko
la lb ln lo lt lv mg mi mk ml mn mr ms mt my ne nl nn no oc pa pl ps pt ro ru sa sd si sk sl sn so sq sr su sv sw ta te tg th tk tl tr tt uk ur uz vi yi yo zh yue""".split()
MIXED = "*"          # people switch languages during the meeting


def transcribe(samples, model_id, language="", vocabulary="", words=False, report=None, cancelled=lambda: False):
    """Returns (segments, language). Each segment has start, end, text and, on request, words."""
    if not catalog.installed(model_id or ""):
        raise ValueError("speech_model_missing")
    total, rows = len(samples) / RATE, []
    with _lock:
        found, info = _model(model_id).transcribe(
            samples, language=None if language in ("", MIXED) else language, multilingual=language == MIXED, beam_size=3, vad_filter=True, word_timestamps=words,
            condition_on_previous_text=False, hotwords=vocabulary.strip() or None)
        for part in found:
            if cancelled():
                raise catalog.Cancelled
            text = part.text.strip()
            if report and total:
                report(min(1.0, part.end / total))
            if not text or (part.no_speech_prob > 0.6 and part.avg_logprob < -0.9):
                continue
            timed = [(w.start, w.end, w.word) for w in part.words or []]
            # Segment times stretch over silence that was skipped. Word times do not.
            rows.append({"start": timed[0][0] if timed else part.start, "end": timed[-1][1] if timed else part.end, "text": text, "words": timed})
    return rows, info.language if language != MIXED and (info.language_probability > 0.7 or language) else ""


def without_echo(mic, call):
    """Drop microphone lines that only repeat what the loudspeaker just played."""
    kept = []
    for row in mic:
        near = " ".join(c["text"] for c in call if c["start"] < row["end"] + 2 and c["end"] > row["start"] - 2).lower()
        text = row["text"].lower()
        if near and len(text) > 8:
            match = SequenceMatcher(None, text, near, autojunk=False)
            shared = sum(b.size for b in match.get_matching_blocks() if b.size > 3)
            if shared / len(text) > 0.75:
                continue
        kept.append(row)
    return kept


def transcribe_meeting(folder, model_id, names, language="", vocabulary="", diarize=True, people=0,
                       report=lambda fraction: None, cancelled=lambda: False):
    """Final transcript from every track. names maps 'me', 'them' and 'speaker' to display labels."""
    from . import voices
    files = tracks(folder)
    if not files:
        raise ValueError("no_audio")
    kinds = {track_kind(p) for p in files}
    results = {}
    for index, path in enumerate(files):
        kind = track_kind(path)
        samples = decode(path)
        # On a call the microphone is one person. Alone, it may be a whole room.
        split = diarize and voices.available() and not (kind == MIC and CALL in kinds)
        rows, _ = transcribe(samples, model_id, language, vocabulary, True,
                             lambda f, i=index: report((i + f * 0.9) / len(files)), cancelled)
        if split and rows:
            rows = voices.label(rows, voices.turns(samples, people), names["speaker"])
        for row in rows:
            row.setdefault("speaker", names["me"] if kind == MIC else names["them"] if kind == CALL else "")
            row.pop("words", None)
        results.setdefault(kind, []).extend(rows)
        report((index + 1) / len(files))
    if MIC in results and CALL in results:
        results[MIC] = without_echo(results[MIC], results[CALL])
    return sorted((r for rows in results.values() for r in rows), key=lambda r: r["start"])


class Live(threading.Thread):
    """Cuts incoming sound at pauses and transcribes it. on_line(kind, segment), on_problem(code)."""
    QUIET = 0.006

    def __init__(self, model_id, on_line, on_problem, language="", vocabulary=""):
        super().__init__(daemon=True)
        self.model_id, self.language, self.vocabulary = model_id, language, vocabulary
        self.on_line, self.on_problem = on_line, on_problem
        self.pending = queue.Queue(maxsize=12)
        self.buffers, self.missed = {}, 0
        self.recent = []

    def feed(self, kind, start, block):
        """Called on the recorder's writer thread."""
        state = self.buffers.setdefault(kind, {"start": start, "blocks": [], "size": 0, "calm": 0, "loud": False})
        if not state["blocks"]:
            state["start"] = start
        level = float(np.sqrt(np.mean((block / 32768.0) ** 2))) if len(block) else 0
        if level < self.QUIET:
            state["calm"] += len(block)
            if not state["loud"]:          # nothing said yet: keep only a short lead-in
                state.update(blocks=[block], size=len(block), start=start)
                return
        else:
            state["calm"], state["loud"] = 0, True
        state["blocks"].append(block)
        state["size"] += len(block)
        if state["size"] > RATE * 12 or (state["calm"] > RATE * 0.6 and state["size"] > RATE * 2.5):
            self._cut(kind)

    def _cut(self, kind):
        state = self.buffers.pop(kind, None)
        if state and state["loud"]:
            try:
                self.pending.put_nowait((kind, state["start"], np.concatenate(state["blocks"])))
            except queue.Full:
                self.missed += 1

    def finish(self):
        for kind in list(self.buffers):
            self._cut(kind)
        self.pending.put(None)

    def run(self):
        while (item := self.pending.get()) is not None:
            kind, start, block = item
            try:
                rows, language = transcribe(block.astype(np.float32) / 32768, self.model_id, self.language, self.vocabulary)
            except Exception as exc:
                self.on_problem(str(exc))
                return
            self.language = self.language or language          # MIXED stays MIXED
            for row in rows:
                row = {"start": start + row["start"], "end": start + row["end"], "text": row["text"]}
                if kind == MIC and not without_echo([row], [r for k, r in self.recent if k == CALL]):
                    continue
                self.recent = [*self.recent[-20:], (kind, row)]
                self.on_line(kind, row)
        if self.missed:
            self.on_problem("live_missed")

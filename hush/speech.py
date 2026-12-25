"""Speech to text with Whisper or Parakeet, after a meeting and while it happens."""
from difflib import SequenceMatcher
import gc
import os
import queue
import re
import sys
import threading
import time
import types

import numpy as np

from . import catalog
from .audio import CALL, MIC, RATE, floats, pieces, sound, track_kind, tracks

_lock = threading.Lock()
_loaded, _used = {}, [0.0]
IDLE_SECONDS = 240
PARAKEET = "parakeet-v3"
PARAKEET_KNOWS = set("en es fr de bg hr cs da nl et fi el hu it lv lt mt pl pt ro sk sl sv ru uk".split())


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


def _whisper():
    """faster-whisper without the parts Hush does not use: a second FFmpeg and a downloader that would bypass net.py."""
    for name in ("av", "huggingface_hub"):
        sys.modules.setdefault(name, types.ModuleType(name))
    import faster_whisper
    return faster_whisper


def _model(model_id):
    _used[0] = time.monotonic()
    if model_id not in _loaded:
        while len(_loaded) > 1:          # Parakeet may keep one Whisper beside it, for languages it does not know
            _loaded.pop(next(iter(_loaded)))
        if model_id != PARAKEET and PARAKEET not in _loaded:
            _loaded.clear()
        gc.collect()
        threads = max(2, (os.cpu_count() or 4) // 2)
        folder = catalog.folder(model_id)
        if model_id == PARAKEET:
            import sherpa_onnx
            _loaded[model_id] = sherpa_onnx.OfflineRecognizer.from_transducer(
                *(str(folder / f"{part}.int8.onnx") for part in ("encoder", "decoder", "joiner")), str(folder / "tokens.txt"), num_threads=threads, model_type="nemo_transducer")
        else:
            _loaded[model_id] = _whisper().WhisperModel(str(folder), device="cpu", compute_type="int8", cpu_threads=threads)
    return _loaded[model_id]


def unload():
    with _lock:
        _loaded.clear()
        gc.collect()


def rest():
    """Give the memory back after a few idle minutes."""
    if _loaded and time.monotonic() - _used[0] > IDLE_SECONDS and _lock.acquire(blocking=False):
        try:
            _loaded.clear()
            gc.collect()
        finally:
            _lock.release()


def suited(model_id, language, samples=None, usual=""):
    """(model, language) that can really do the job. Parakeet knows 25 languages, so others go to Whisper.
    usual is the language heard so far: it stays unless another one is clearly spoken now."""
    others = [m for m in available() if m != PARAKEET]
    if not language and samples is not None and (usual or model_id == PARAKEET) and (model_id != PARAKEET or others):
        with _lock:
            found, sure, _ = _model(others[0] if model_id == PARAKEET else model_id).detect_language(samples[:RATE * 60], vad_filter=True)
        language = found if sure > (0.8 if usual else 0.5) else usual
    if model_id != PARAKEET:
        return model_id, language
    if not language or language in PARAKEET_KNOWS:
        return model_id, language
    if others:
        return others[-1], language
    if language == MIXED:
        return model_id, ""
    raise ValueError("parakeet_language")


def _parakeet(samples, report, cancelled):
    """Lines with word times. Speech is cut at pauses first, because the model takes short pieces."""
    _whisper()
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    model, rows = _model(PARAKEET), []
    for part in get_speech_timestamps(samples, VadOptions(max_speech_duration_s=24, min_silence_duration_ms=500, speech_pad_ms=200)):
        if cancelled():
            raise catalog.Cancelled
        stream, offset = model.create_stream(), part["start"] / RATE
        stream.accept_waveform(RATE, samples[part["start"]:part["end"]])
        model.decode_stream(stream)
        found, words = stream.result, []
        ends = [*found.timestamps[1:], (part["end"] - part["start"]) / RATE]
        for token, start, end in zip(found.tokens, found.timestamps, ends):
            end = offset + min(end, start + 0.6)
            if token.startswith((" ", "\u2581")) or not words:
                words.append([offset + start, end, " " + token.strip(" \u2581")])
            else:
                words[-1][1:] = [end, words[-1][2] + token]
        line = []
        for word, after in zip(words, [*words[1:], None]):
            line.append(tuple(word))
            if after is None or after[0] - word[1] > 0.9 or (word[2].endswith((".", "?", "!")) and len(line) > 2) or word[1] - line[0][0] > 14:
                rows.append({"start": line[0][0], "end": line[-1][1], "text": "".join(w[2] for w in line).strip(), "words": line})
                line = []
        if report:
            report(min(1.0, part["end"] / len(samples)))
    return [r for r in rows if r["text"]]


CODES = """af am ar as az ba be bg bn bo br bs ca cs cy da de el en es et eu fa fi fo fr gl gu ha haw he hi hr ht hu hy id is it ja jw ka kk km kn ko
la lb ln lo lt lv mg mi mk ml mn mr ms mt my ne nl nn no oc pa pl ps pt ro ru sa sd si sk sl sn so sq sr su sv sw ta te tg th tk tl tr tt uk ur uz vi yi yo zh yue""".split()
MIXED = "*"          # people switch languages during the meeting


def transcribe(samples, model_id, language="", vocabulary="", words=False, report=None, cancelled=lambda: False, usual=""):
    """Returns (segments, language). Each segment has start, end, text and, on request, words."""
    if not catalog.installed(model_id or ""):
        raise ValueError("speech_model_missing")
    total, rows = len(samples) / RATE, []
    model_id, language = suited(model_id, language, samples, usual)
    if model_id == PARAKEET:
        with _lock:
            return _parakeet(samples, report, cancelled), language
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


def transcribe_long(samples, model_id, language, vocabulary, report, cancelled):
    """A whole recording in parts of about ten minutes. Hours of sound then need no more memory than minutes, and a
    meeting that moves to another language is followed."""
    rows, usual = [], ""
    for first, last in pieces(samples):
        found, spoken = transcribe(floats(samples[first:last]), model_id, language, vocabulary, True,
                                   lambda f: report((first + f * (last - first)) / len(samples)), cancelled, usual)
        usual, shift = spoken if spoken not in ("", MIXED) else usual, first / RATE
        rows += [r | {"start": r["start"] + shift, "end": r["end"] + shift, "words": [(a + shift, b + shift, w) for a, b, w in r["words"]]} for r in found]
    return rows


def transcribe_meeting(folder, model_id, names, language="", vocabulary="", diarize=True, people=0, known=None,
                       report=lambda fraction: None, cancelled=lambda: False, since=0.0, before=()):
    """Final transcript from every track. names maps 'me', 'them' and 'speaker' to display labels.
    known holds the voices the user chose to remember. When a finished meeting went on, only the sound after since is
    transcribed, and before holds the lines that are there already, so the same people keep their names."""
    from . import voices
    files = tracks(folder)
    if not files:
        raise ValueError("no_audio")
    if since:
        files = [p for p in files if track_kind(p) in (MIC, CALL)]
    kinds = {track_kind(p) for p in files}
    results = {}
    for index, path in enumerate(files):
        kind = track_kind(path)
        whole = sound(path)
        samples = whole[int(since * RATE):]
        if len(samples) < RATE // 2:
            continue
        # On a call the microphone is one person. Alone, it may be a whole room.
        split = diarize and voices.available() and not (kind == MIC and CALL in kinds)
        rows = transcribe_long(samples, model_id, language, vocabulary, lambda f, i=index: report((i + f * 0.9) / len(files)), cancelled)
        if split and rows:
            turns = voices.turns(samples, people)
            rows = voices.label(rows, turns, names["speaker"])
            earlier = {}
            for name in {r["speaker"] for r in before} - {"", names["me"], names["them"]}:
                spans = [(r["start"], r["end"]) for r in before if r["speaker"] == name]
                if print_ := voices.voice_print(whole, spans):
                    earlier[name] = print_
            heard = {}
            if known or earlier:
                prints = {f"{names['speaker']} {who}": voices.voice_print(samples, [t[:2] for t in turns if t[2] == who]) for who in {t[2] for t in turns}}
                heard = voices.recognise(prints, (known or {}) | earlier)
            if before:          # a new voice must not take the number of somebody who spoke earlier
                taken = [int(r["speaker"].rsplit(" ", 1)[-1]) for r in before if re.fullmatch(re.escape(names["speaker"]) + r" \d+", r["speaker"])]
                fresh = [w for w in sorted({t[2] for t in turns}) if f"{names['speaker']} {w}" not in heard]
                heard |= {f"{names['speaker']} {w}": f"{names['speaker']} {max(taken, default=0) + i}" for i, w in enumerate(fresh, 1)}
            rows = [r | {"speaker": heard.get(r["speaker"], r["speaker"])} for r in rows]
        for row in rows:
            row.setdefault("speaker", names["me"] if kind == MIC else names["them"] if kind == CALL else "")
            row.pop("words", None)
            row["start"], row["end"] = row["start"] + since, row["end"] + since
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
        self.usual, self.sure, self.count = "", 0, 0          # language heard, how often in a row, pieces so far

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

    def finish(self, drop=False):
        """drop: the final transcript hears everything again, so what still waits would only delay it."""
        if drop:
            self.buffers.clear()
            self.missed = 0
            while not self.pending.empty():
                self.pending.get_nowait()
        for kind in list(self.buffers):
            self._cut(kind)
        self.pending.put(None)

    def words(self, samples):
        """A few words are easily taken for another language, so one counts only when heard twice in a row, and is checked again now and then."""
        self.count += 1
        known = self.usual if self.sure >= 2 and self.count % 12 else ""
        rows, heard = transcribe(samples, self.model_id, self.language or known, self.vocabulary)
        if rows and heard and not self.language and not known:
            self.sure = self.sure + 1 if heard == self.usual else 1
            self.usual = heard
        return rows

    def run(self):
        while (item := self.pending.get()) is not None:
            kind, start, block = item
            try:
                rows = self.words(block.astype(np.float32) / 32768)
            except Exception as exc:
                self.on_problem(str(exc))
                return
            for row in rows:
                row = {"start": start + row["start"], "end": start + row["end"], "text": row["text"]}
                if kind == MIC and not without_echo([row], [r for k, r in self.recent if k == CALL]):
                    continue
                self.recent = [*self.recent[-20:], (kind, row)]
                self.on_line(kind, row)
        if self.missed:
            self.on_problem("live_missed")

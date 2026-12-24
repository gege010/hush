"""Tell speakers apart by voice, on this computer."""
import numpy as np

from . import catalog
from .audio import RATE, floats


def available():
    return catalog.installed("voices")


def turns(samples, people=0):
    """[(start, end, speaker_number)] in order. people=0 lets the clustering decide."""
    import sherpa_onnx as so
    folder = catalog.folder("voices")
    config = so.OfflineSpeakerDiarizationConfig(
        segmentation=so.OfflineSpeakerSegmentationModelConfig(
            pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(folder / "model.onnx")), num_threads=4),
        embedding=so.SpeakerEmbeddingExtractorConfig(model=str(folder / "embedding.onnx"), num_threads=4),
        clustering=so.FastClusteringConfig(num_clusters=people or -1, threshold=0.6),
        min_duration_on=0.3, min_duration_off=0.5)
    if not config.validate():
        raise ValueError("voices_invalid")
    engine = so.OfflineSpeakerDiarization(config)
    assert engine.sample_rate == RATE
    order, rows = {}, []
    for turn in engine.process(floats(samples)).sort_by_start_time():
        rows.append((turn.start, turn.end, order.setdefault(turn.speaker, len(order) + 1)))
    return rows


def voice_print(samples, spans):
    """A row of numbers that describes one voice, from up to 45 seconds of its speech. None when there is too little."""
    import sherpa_onnx as so
    spans = sorted((s for s in spans if s[1] - s[0] >= 1), key=lambda s: s[0] - s[1])
    engine = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=str(catalog.folder("voices") / "embedding.onnx"), num_threads=4))
    stream, heard = engine.create_stream(), 0
    for start, end in spans:
        part = floats(samples[int(start * RATE):int(min(end, start + 45 - heard) * RATE)])
        stream.accept_waveform(RATE, part)
        heard += len(part) / RATE
        if heard >= 45:
            break
    if heard < 3:
        return None
    stream.input_finished()
    row = np.asarray(engine.compute(stream), np.float32)
    return (row / (np.linalg.norm(row) or 1)).tolist()


def recognise(prints, known, least=0.6, lead=0.08):
    """{speaker: name} for voices the user chose to remember. Rather no name than a wrong one: a match has to be
    close, and clearly closer than any other name."""
    names, found, taken = list(known), {}, set()
    scores = [(float(np.dot(p, known[n])), who, n) for who, p in prints.items() if p for n in names if len(known[n]) == len(p)]
    for score, who, name in sorted(scores, reverse=True):
        rival = max((s for s, w, n in scores if w == who and n != name), default=-1)
        if score >= least and score - rival >= lead and who not in found and name not in taken:
            found[who] = name
            taken.add(name)
    return found


def _speaker_at(turns_, start, end):
    best, most, nearest, gap = None, 0.0, None, 1.0
    for a, b, who in turns_:
        shared = min(b, end) - max(a, start)
        if shared > most:
            best, most = who, shared
        distance = max(a - end, start - b, 0)
        if distance < gap:
            nearest, gap = who, distance
    return best or nearest


def label(rows, turns_, prefix):
    """Give each line a speaker, splitting a line when somebody else takes over."""
    out = []
    for row in rows:
        pieces = []
        for start, end, word in row.get("words") or [(row["start"], row["end"], row["text"])]:
            who = _speaker_at(turns_, start, end) or (pieces[-1]["who"] if pieces else None)
            if pieces and pieces[-1]["who"] == who:
                pieces[-1]["end"], pieces[-1]["text"] = end, pieces[-1]["text"] + word
            else:
                pieces.append({"who": who, "start": start, "end": end, "text": word})
        merged = []
        for piece in pieces:
            # A single stray word is a boundary error, not a new speaker.
            if merged and len(piece["text"].split()) < 2 and len(pieces) > 1:
                merged[-1]["end"], merged[-1]["text"] = piece["end"], merged[-1]["text"] + piece["text"]
            else:
                merged.append(piece)
        for piece in merged:
            if piece["text"].strip():
                out.append({"start": piece["start"], "end": piece["end"], "text": piece["text"].strip(),
                            "speaker": f"{prefix} {piece['who']}" if piece["who"] else ""})
    return out

"""Tell speakers apart by voice, on this computer."""
from . import catalog
from .audio import RATE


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
    for turn in engine.process(samples).sort_by_start_time():
        rows.append((turn.start, turn.end, order.setdefault(turn.speaker, len(order) + 1)))
    return rows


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

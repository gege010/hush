"""Collect the licence of every bundled package: python scripts/licences.py OUT.txt"""
from importlib import metadata
from pathlib import Path
import re
import sys

ROOTS = [re.split(r"[<>=; ]", line)[0] for line in (Path(__file__).parent.parent / "requirements.txt").read_text().splitlines() if line.strip()]
LEFT_OUT = {"av", "huggingface-hub", "hf-xet"}          # needed by faster-whisper's metadata, not shipped
EXTRA = """Models are downloaded by Hush from their publishers when you ask for them:
  Parakeet TDT 0.6B v3 by NVIDIA, CC-BY-4.0, converted to ONNX by the sherpa-onnx project
  Whisper by OpenAI, MIT. Gemma 4 by Google, Qwen3 by Alibaba, Apache-2.0
  pyannote segmentation 3.0, MIT. CAM++ by 3D-Speaker, Apache-2.0
llama.cpp, MIT, is downloaded the same way.
Qt and its FFmpeg libraries are used under the LGPL-3.0 and LGPL-2.1. They are separate files in the _internal folder and may be replaced.
The Instrument Sans typeface is under the SIL Open Font License 1.1.
"""


def collect():
    seen, queue, out = set(), list(ROOTS), ["Hush is MIT licensed. It contains the work of many others.\n\n" + EXTRA]
    while queue:
        name = re.sub(r"[-_.]+", "-", queue.pop(0)).lower()
        if name in seen or name in LEFT_OUT:
            continue
        seen.add(name)
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        queue += [re.split(r"[^A-Za-z0-9_.-]", r)[0] for r in dist.requires or [] if "extra ==" not in r]
        info = dist.metadata
        out.append("=" * 78 + f"\n{info['Name']} {dist.version}  {info.get('License-Expression') or (info.get('License') or '').splitlines()[0:1] or ''}\n{info.get('Home-page') or ''}\n")
        for file in dist.files or []:
            if re.search(r"(licen[sc]e|copying|notice)[^/]*$", str(file), re.I) and not str(file).endswith((".py", ".pyc")):
                try:
                    out.append(dist.locate_file(file).read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass
    return "\n".join(out)


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(collect(), encoding="utf-8")

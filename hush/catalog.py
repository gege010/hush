"""Pinned open-weight models and the engine that runs them, with a verified downloader."""
from dataclasses import dataclass
import hashlib
import platform
import shutil
import sys
import tarfile
import time
from urllib.error import HTTPError, URLError
import zipfile

from . import net, paths

HF = "https://huggingface.co/{}/resolve/{}/{}"
ENGINE_TAG = "b13642"
ENGINE_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{ENGINE_TAG}/"
SPEAKERS = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"


@dataclass(frozen=True)
class File:
    name: str
    url: str
    size: int
    sha256: str = ""


@dataclass(frozen=True)
class Model:
    id: str
    kind: str            # engine | notes | speech | voices
    name: str
    license: str
    files: tuple
    memory: float = 0    # GB of free-running memory the model wants
    unpack: bool = False

    @property
    def size(self):
        return sum(f.size for f in self.files)


def _hf(repo, revision, *files):
    return tuple(File(n, HF.format(repo, revision, n), size, sha) for n, size, sha in files)


def _engine():
    builds = {
        ("win32", "x64"): ("win-vulkan-x64.zip", 31158122, "bc28e0f0d391e16449a807cea6ff3ab49b036aaab85c621f5e629d81a30db3b8"),
        ("darwin", "arm64"): ("macos-arm64.tar.gz", 17904610, "cd5db71ee7df422755713c3d94a3efd8d4bc4c4f58b8ec16f9dc8df11273ebcc"),
        ("linux", "x64"): ("ubuntu-vulkan-x64.tar.gz", 29499136, "67486149d89cde5212721e86f3fb8fa10a6f9355162f908f5e93db69fb76d1bc"),
    }
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    build = builds.get((sys.platform, arch))
    if not build:
        return ()
    name = f"llama-{ENGINE_TAG}-bin-{build[0]}"
    return (File(name, ENGINE_URL + name, build[1], build[2]),)


WHISPER_SMALL_FILES = (("config.json", 2370, ""), ("tokenizer.json", 2203239, ""), ("vocabulary.txt", 459861, ""))

MODELS = {m.id: m for m in (
    Model(f"llama-{ENGINE_TAG}", "engine", "llama.cpp", "MIT", _engine(), unpack=True),
    Model("qwen3-1.7b", "notes", "Qwen3 1.7B", "Apache-2.0", _hf(
        "ggml-org/Qwen3-1.7B-GGUF", "daeb8e2d528a760970442092f6bf1e55c3b659eb",
        ("Qwen3-1.7B-Q4_K_M.gguf", 1282439264, "d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5")), 3),
    Model("gemma-4-e2b", "notes", "Gemma 4 E2B", "Apache-2.0", _hf(
        "ggml-org/gemma-4-E2B-it-GGUF", "2a8538c2e2d4687953a86c422c7c623cfd022880",
        ("gemma-4-E2B-it-Q4_0.gguf", 2841481184, "8e30dff3ac4c8434c49a7036fa15564bdbb6044e42bf04550bf1a096ad7e6a52")), 5),
    Model("qwen3-4b", "notes", "Qwen3 4B", "Apache-2.0", _hf(
        "ggml-org/Qwen3-4B-GGUF", "2f3b082b1356a6123f7ed71e65aea340da25d53c",
        ("Qwen3-4B-Q4_K_M.gguf", 2497280640, "ab27b9bfa375a178d6cba48f3ad892b94b7739659dcc7aae8058ce0ffed6b328")), 6),
    Model("gemma-4-e4b", "notes", "Gemma 4 E4B", "Apache-2.0", _hf(
        "ggml-org/gemma-4-E4B-it-GGUF", "8903cb408c7df39cde2ed15fac397e6d7be92951",
        ("gemma-4-E4B-it-Q4_0.gguf", 4590807392, "a555b900214b477d8880e7832e0b8925e139b0159640036b09fe472b6f2097f2")), 8),
    Model("parakeet-v3", "speech", "Parakeet v3", "CC-BY-4.0, NVIDIA", _hf(
        "csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8", "47ae16ffe8296c615b38407145d645adf5f9e8c0",
        ("encoder.int8.onnx", 653312901, "269c3819b33395c9a85b68afa6378d76cb52ccb2f38cb9e657285c23e0a1ebe8"),
        ("decoder.int8.onnx", 11845274, "0222a86147299d4dee90edf95b6d13827edb42ad8b7c9cf0b2582f030937c0b5"),
        ("joiner.int8.onnx", 6355277, "cbd02f3696e9944970111fb439d9c3fd365a80374565f13f2b9c7007d253fc98"),
        ("tokens.txt", 93939, "")), 3),
    Model("whisper-base", "speech", "Whisper Base", "MIT", _hf(
        "Systran/faster-whisper-base", "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
        ("model.bin", 145217532, "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9"),
        ("config.json", 2309, ""), ("tokenizer.json", 2203239, ""), ("vocabulary.txt", 459861, "")), 1),
    Model("whisper-small", "speech", "Whisper Small", "MIT", _hf(
        "Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120",
        ("model.bin", 483546902, "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"),
        *WHISPER_SMALL_FILES), 2),
    Model("whisper-turbo", "speech", "Whisper Large v3 Turbo", "MIT", _hf(
        "deepdml/faster-whisper-large-v3-turbo-ct2", "4df90f75321148c3a29a9e2351b7ddf8f5b115a8",
        ("model.bin", 1617884929, "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da"),
        ("config.json", 2263, ""), ("preprocessor_config.json", 340, ""),
        ("tokenizer.json", 2710337, ""), ("vocabulary.json", 1068114, "")), 4),
    Model("voices", "voices", "pyannote 3.0 + CAM++", "MIT / Apache-2.0", _hf(
        "csukuangfj/sherpa-onnx-pyannote-segmentation-3-0", "9403a6902bb58e3d5ae8c7e77c3422de279db2e0",
        ("model.onnx", 5992913, "220ad67ca923bef2fa91f2390c786097bf305bceb5e261d4af67b38e938e1079")) + (
        File("embedding.onnx", SPEAKERS + "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx", 28281165,
             "53cab20ba8f2eb2f6e2d89ecc18e88ef3222169b61b4419cbc13666744a4574b"),)),
)}
ENGINE = next(m for m in MODELS.values() if m.kind == "engine")


class Cancelled(Exception):
    pass


def folder(model_id):
    return paths.models_dir() / model_id


def installed(model_id):
    return (folder(model_id) / ".ready").exists()


def of_kind(kind):
    return [m for m in MODELS.values() if m.kind == kind]


def remove(model_id):
    if model_id in MODELS:
        shutil.rmtree(folder(model_id), ignore_errors=True)


def _fetch(file, target, report, cancelled):
    """Download one file, resuming a partial one, and check it before it gets its real name."""
    part = target.with_name(target.name + ".part")
    if target.exists():
        report(target.stat().st_size)
        return
    for attempt in range(6):
        digest, have = hashlib.sha256(), 0
        if part.exists():
            with part.open("rb") as handle:
                while block := handle.read(1 << 20):
                    digest.update(block)
                    have += len(block)
        try:
            if not file.size or have < file.size:
                headers = {"Range": f"bytes={have}-"} if have else {}
                with net.open_url(file.url, "model_download", headers=headers, timeout=60) as response:
                    if have and response.status != 206:
                        digest, have = hashlib.sha256(), 0
                    with part.open("ab" if have else "wb") as handle:
                        while block := response.read(1 << 18):
                            if cancelled():
                                raise Cancelled
                            handle.write(block)
                            digest.update(block)
                            have += len(block)
                            report(have)
            if file.size and have < file.size:
                raise ConnectionError("short_read")
        except HTTPError as exc:
            if exc.code == 416:            # the partial file is already complete
                pass
            elif exc.code < 500 or attempt == 5:
                raise
            else:
                time.sleep(2 ** attempt)
                continue
        except (URLError, ConnectionError, TimeoutError, OSError):
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)
            continue
        if file.sha256 and digest.hexdigest() != file.sha256:
            part.unlink()
            raise ValueError("checksum")
        part.replace(target)
        return


def _unpack(archive, destination):
    root = destination.resolve()
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as bundle:
            for name in bundle.namelist():
                if not (root / name).resolve().is_relative_to(root):
                    raise ValueError("checksum")
            bundle.extractall(root)
    else:
        with tarfile.open(archive) as bundle:
            bundle.extractall(root, filter="data")
    archive.unlink()


def install(model_id, report=lambda done, total: None, cancelled=lambda: False):
    model = MODELS[model_id]
    if not model.files:
        raise ValueError("unsupported_platform")
    if installed(model_id):
        return
    target = folder(model_id)
    target.mkdir(parents=True, exist_ok=True)
    done = 0
    for file in model.files:
        _fetch(file, target / file.name, lambda n, base=done: report(base + n, model.size), cancelled)
        done += (target / file.name).stat().st_size
        if model.unpack:
            _unpack(target / file.name, target)
    (target / ".ready").write_text("ok")


def main():
    """python -m hush.catalog ID... downloads models outside the app."""
    net.use_ledger(paths.library_dir() / "network.jsonl")
    for model_id in sys.argv[1:] or [m.id for m in MODELS.values()]:
        last = [0.0]

        def show(done, total):
            if time.monotonic() - last[0] > 1:
                last[0] = time.monotonic()
                print(f"\r{model_id}: {done / 1e6:,.0f} / {total / 1e6:,.0f} MB", end="", flush=True)
        install(model_id, show)
        print(f"\r{model_id}: OK" + " " * 30, flush=True)


if __name__ == "__main__":
    main()

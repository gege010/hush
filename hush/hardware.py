"""What this computer can run well."""
import ctypes
import shutil
import subprocess
import sys

from . import catalog


def memory_gb():
    if sys.platform == "win32":
        class Status(ctypes.Structure):
            _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ("total", "free", "page", "page_free", "virtual", "virtual_free", "extended")]
        status = Status(size=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total / 2**30
    import os
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30


def nvidia_gb():
    if not shutil.which("nvidia-smi"):
        return 0.0
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=6, creationflags=0x08000000 if sys.platform == "win32" else 0).stdout
        return max(float(v) for v in out.split()) / 1024
    except (ValueError, OSError, subprocess.SubprocessError):
        return 0.0


def recommend(memory=None, gpu=None):
    """(notes model, speech model) that fit without squeezing other apps."""
    memory = memory_gb() if memory is None else memory
    gpu = nvidia_gb() if gpu is None else gpu
    if memory >= 23 or gpu >= 7.5:
        notes = "gemma-4-e4b"
    elif memory >= 11 or gpu >= 5:
        notes = "gemma-4-e2b"
    else:
        notes = "qwen3-1.7b"
    speech = "whisper-turbo" if memory >= 23 else "whisper-small" if memory >= 7 else "whisper-base"
    return notes, speech


def verdict(model_id, memory=None):
    """great, ok or heavy: shown next to each model."""
    memory = memory_gb() if memory is None else memory
    need = catalog.MODELS[model_id].memory
    return "great" if memory >= need * 2 else "ok" if memory >= need * 1.4 else "heavy"


def less_motion():
    """The Windows setting Accessibility, Visual effects, Animation effects."""
    if sys.platform != "win32":
        return False
    import ctypes
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
    return not on.value

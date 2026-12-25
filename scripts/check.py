"""Run every test file at the same time: python scripts/check.py"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
root = Path(__file__).resolve().parent.parent
files = sorted((p.stem for p in (root / "tests").glob("test_*.py")), key=lambda name: name not in ("test_app", "test_more"))          # the two slow ones first
place = tempfile.mkdtemp(prefix="hush-check-")          # tests leave libraries and sound behind; all of it goes at the end


def run(name):
    began = time.monotonic()
    try:
        done = subprocess.run([sys.executable, "-m", "unittest", f"tests.{name}"], cwd=root, env=os.environ | {name: place for name in ("TMPDIR", "TEMP", "TMP")}, capture_output=True, encoding="utf-8", errors="replace", timeout=120)
        return name, done.returncode, done.stderr, time.monotonic() - began
    except subprocess.TimeoutExpired as exc:
        return name, 1, f"timed out\n{(exc.stderr or b'')[-3000:]}", time.monotonic() - began


with ThreadPoolExecutor(3) as pool:
    results = list(pool.map(run, files))
shutil.rmtree(place, ignore_errors=True)
for name, code, output, took in results:
    print(f"{'ok  ' if code == 0 else 'FAIL'} {name} {took:.1f}s")
    if code:
        print(output)
sys.exit(any(code for _, code, _, _ in results))

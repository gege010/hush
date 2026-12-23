"""Tests never touch the real library: everything lives in a temporary HUSH_HOME."""
import os
import sys
import tempfile

os.environ["HUSH_HOME"] = tempfile.mkdtemp(prefix="hush-test-")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

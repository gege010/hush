"""Hush: private meeting notes that stay on this computer."""
__version__ = "2.2.0"

import os

# numpy reserves memory for every processor core at start. Hush only does small sums with it.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

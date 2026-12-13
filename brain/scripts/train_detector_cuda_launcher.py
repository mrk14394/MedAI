"""CUDA launcher wrapper for train_brain_detector.py.

Forces pydeps_cuda onto sys.path before any other import,
bypassing the junction-path mismatch that causes MEDAI_USE_CUDA_DEPS to be ignored.
"""

import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
MEDAI_ROOT  = SCRIPT_DIR.parent.parent
PYDEPS_CUDA = MEDAI_ROOT / "shared" / "pydeps_cuda"
PYDEPS      = MEDAI_ROOT / "shared" / "pydeps"
SHARED      = MEDAI_ROOT / "shared"

# Force CUDA deps to the front of sys.path — no env var dependency
for p in [SHARED, PYDEPS, PYDEPS_CUDA]:
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

# Mark env vars so the main script skips relaunch and sees CUDA mode
os.environ["MEDAI_USE_CUDA_DEPS"]  = "1"
os.environ["MEDAI_BOOTSTRAPPED"]   = "1"

# Hand off to the real training script with original sys.argv
import runpy
runpy.run_path(str(SCRIPT_DIR / "train_brain_detector.py"), run_name="__main__")

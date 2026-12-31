"""Import this first: when numpy and its friends are missing, the tool starts again with the kit's own Python (make/setup.sh)."""
import importlib.util
import os
import sys
from pathlib import Path

PYTHON = Path(os.environ.get("CAD_CHECK_VENV", Path(__file__).resolve().parents[1] / ".venv")) / "bin/python"
if any(importlib.util.find_spec(m) is None for m in ("numpy", "scipy", "trimesh", "manifold3d")):
    if os.environ.get("KIT_PYTHON") or not PYTHON.exists():
        sys.exit("numpy, scipy, trimesh or manifold3d is missing: run make/setup.sh once")
    os.environ["KIT_PYTHON"] = "1"
    os.execv(PYTHON, [str(PYTHON), *sys.argv])

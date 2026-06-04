"""Kompatibilitas: jalankan `python scripts/test_connection.py`."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
runpy.run_path(str(ROOT / "scripts" / "test_connection.py"), run_name="__main__")

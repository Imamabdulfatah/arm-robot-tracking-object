"""Menambahkan root proyek ke sys.path agar gen_py dan thrift dapat diimpor."""

from pathlib import Path
import sys

_PROJECT_ROOT = Path(__file__).resolve().parents[1]


def setup_paths() -> Path:
    root = str(_PROJECT_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)

    lib_dir = _PROJECT_ROOT / "lib"
    if lib_dir.is_dir():
        lib = str(lib_dir)
        if lib not in sys.path:
            sys.path.insert(0, lib)

    return _PROJECT_ROOT


setup_paths()

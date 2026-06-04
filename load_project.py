"""Registrasi root proyek ke sys.path (dipanggil dari skrip di subfolder)."""

import sys
from pathlib import Path


def install(caller_file: str) -> Path:
    for parent in Path(caller_file).resolve().parents:
        if (parent / "siasun" / "__init__.py").is_file():
            root = str(parent)
            if root not in sys.path:
                sys.path.insert(0, root)
            return parent
    raise RuntimeError("Root proyek SIASUN tidak ditemukan.")


def install_via_importlib(caller_file: str) -> Path:
    """Muat modul ini dari skrip yang belum punya root di sys.path."""
    import importlib.util

    for parent in Path(caller_file).resolve().parents:
        loader = parent / "load_project.py"
        if loader.is_file():
            spec = importlib.util.spec_from_file_location("load_project", loader)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod.install(caller_file)
    raise RuntimeError("load_project.py tidak ditemukan.")

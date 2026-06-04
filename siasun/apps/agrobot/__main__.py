"""Default entry: init robot. Lihat README untuk camera_tracker / arm_follow."""

import importlib.util
from pathlib import Path

for _parent in Path(__file__).resolve().parents:
    _loader = _parent / "load_project.py"
    if _loader.is_file():
        _spec = importlib.util.spec_from_file_location("load_project", _loader)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        _mod.install(__file__)
        break

from siasun.apps.agrobot.init_robot import main

if __name__ == "__main__":
    main()

"""
Tes koneksi robot tanpa GUI.
Jalankan: python scripts/test_connection.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from siasun import config
from siasun.cobot import DucoCobot


def main() -> None:
    print("Tes koneksi DUCO...")
    robot = DucoCobot(config.ROBOT_IP, config.ROBOT_PORT)

    try:
        print("1. Instance dibuat.")
        result_open = robot.open()
        print(f"2. Open result: {result_open}")

        if result_open != 0:
            print("Open gagal. Cek IP, port, dan mode robot.")
            return

        print(f"3. Power on: {robot.power_on(True)}")
        print(f"4. Enable: {robot.enable(True)}")
        print("Koneksi sukses. Robot siap.")

        pos = list(config.HOME_POSE)
        robot.movel(
            pos,
            config.DEFAULT_VELOCITY,
            config.DEFAULT_ACCELERATION,
            0,
            [],
            "",
            "",
            True,
            None,
        )
        print("Tes gerak OK.")
    except Exception as exc:
        print(f"Error: {exc}")
    finally:
        robot.power_on(False)
        robot.close()


if __name__ == "__main__":
    main()

"""Gerak robot ke satu pose target (tes/manual)."""

import time

from siasun import config
from siasun.cobot import DucoCobot


def main() -> None:
    robot = DucoCobot(config.ROBOT_IP, config.ROBOT_PORT)

    print("Membuka koneksi...")
    robot.open()
    robot.power_on(True)
    robot.enable(True)
    print("Robot siap.")

    pos = list(config.GOTO_POSE)
    print(f"Menuju pose: X={pos[0]:.4f} Y={pos[1]:.4f} Z={pos[2]:.4f} ...")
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
    print("Sudah sampai di tujuan.")
    time.sleep(3)

    robot.power_on(False)
    robot.close()
    print("Robot dimatikan.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Error:", exc)

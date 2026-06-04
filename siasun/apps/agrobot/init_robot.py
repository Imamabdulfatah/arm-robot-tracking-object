"""Inisialisasi robot: connect, power on, enable, pindah ke home."""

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

    robot.movel(
        list(config.HOME_POSE),
        config.DEFAULT_VELOCITY,
        config.DEFAULT_ACCELERATION,
        0,
        [],
        "",
        "",
        True,
        None,
    )
    print("Posisi home tercapai.")
    time.sleep(3)

    robot.power_on(False)
    robot.close()
    print("Robot dimatikan.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Error:", exc)

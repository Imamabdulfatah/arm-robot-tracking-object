"""Terima posisi cabai via UDP dari camera_tracker → gerak robot."""

import json
import math
import socket

from siasun import config
from siasun.cobot import DucoCobot

Rx, Ry, Rz = config.TCP_RX, config.TCP_RY, config.TCP_RZ
VEL, ACC = config.FOLLOW_VELOCITY, config.FOLLOW_ACCELERATION

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((config.UDP_BIND_HOST, config.UDP_PORT))
sock.settimeout(0.5)

print("Menghubungkan ke DUCO...")
robot = DucoCobot(config.ROBOT_IP, config.ROBOT_PORT)
robot.open()
robot.power_on(True)
robot.enable(True)

home = [
    config.WORKSPACE_ORIGIN_X,
    config.WORKSPACE_ORIGIN_Y,
    config.ARM_HOME_Z,
    Rx,
    Ry,
    Rz,
]
robot.movel(home, VEL, ACC, 0, [], "", "", True, None)
print("Robot siap. Menunggu data cabai...")

last_x = config.WORKSPACE_ORIGIN_X
last_y = config.WORKSPACE_ORIGIN_Y

try:
    while True:
        try:
            data, _ = sock.recvfrom(1024)
            msg = json.loads(data.decode())

            if not msg.get("detected"):
                continue

            x_mm = msg["x_mm"]
            y_mm = msg["y_mm"]

            x_m = config.WORKSPACE_ORIGIN_X + (x_mm + config.CAM_OFFSET_X_MM) * config.MM_PER_PIXEL_SCALE
            y_m = config.WORKSPACE_ORIGIN_Y + (y_mm - config.CAM_OFFSET_Y_MM) * config.MM_PER_PIXEL_SCALE

            pos = [x_m, y_m, config.Z_SAFE, Rx, Ry, Rz]
            dist = math.hypot(x_m - last_x, y_m - last_y)
            if dist > 0.002:
                print(f"→ Cabe X={x_mm:+4.0f}mm Y={y_mm:4.0f}mm | robot [{x_m:+.4f}, {y_m:+.4f}]")
                robot.movel(pos, VEL, ACC, 0.015, [], "", "", False, None)
                last_x, last_y = x_m, y_m

        except socket.timeout:
            continue
        except Exception as exc:
            print("Error:", exc)

except KeyboardInterrupt:
    print("\nDihentikan oleh user.")

finally:
    print("Mematikan robot...")
    robot.power_on(False)
    robot.close()

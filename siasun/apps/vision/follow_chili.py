# file: duco_follow_cabe.py
# Jalankan SETELAH camera_object_tracker.py sudah jalan

import socket
import json
import math
import time
from siasun.cobot import DucoCobot

# ====================== KONFIGURASI ROBOT ======================
ROBOT_IP = "10.102.57.210"
UDP_PORT = 5005

# Posisi aman di atas papan catur
Z_SAFE = 0.18733      # 28 mm di user frame kamu
Z_PICK = 0.03         # Turun kalau mau ambil (bisa diatur)

# Orientasi gripper (sama seperti script sebelumnya)
Rx, Ry, Rz = 0, math.pi/2, math.pi/2

# Kecepatan gerak
VEL = 1.5
ACC = 3.0

# Inisialisasi UDP receiver
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", UDP_PORT))
sock.settimeout(1.0)

print("Menghubungkan ke robot DUCO...")
robot = DucoCobot(ROBOT_IP, 7003)
robot.open()
robot.power_on(True)
robot.enable(True)
print("Robot SIAP! Menunggu data cabe...")

# Pindah dulu ke posisi init (home atas papan)
print("Menuju posisi INIT...")
init_pos = [-0.14028, 0.38481, 0.25, Rx, Ry, Rz]  # Z lebih tinggi dulu
robot.movel(init_pos, VEL, ACC, 0, [], "", "", True, None)

last_x = -0.14028
last_y = 0.38481

try:
    while True:
        try:
            data, _ = sock.recvfrom(1024)
            msg = json.loads(data.decode())

            if msg["detected"]:
                x_mm = msg["x_mm"]
                y_mm = msg["y_mm"]

                # Konversi mm user frame ke meter base frame (sama seperti script lama kamu)
                # Nilai offset ini sesuai papan catur kamu:
                x_m = x_mm * 0.001 + (-0.195 + 0.14028)   # mapping -195mm → -0.14028m
                y_m = y_mm * 0.001 + ( 0.370 - 0.38481)

                # Lebih akurat pakai mapping linier dari yang sudah kamu ukur:
                # X user -195mm → -0.14028m
                # Y user  370mm →  0.38481m
                x_m = -0.14028 + (x_mm + 195) * 0.001
                y_m =  0.38481 + (y_mm - 370) * 0.001

                pos = [x_m, y_m, Z_SAFE, Rx, Ry, Rz]

                # Hanya gerak kalau perbedaan > 3mm (hindari gerak mikro)
                if (abs(x_m - last_x) > 0.003 or abs(y_m - last_y) > 0.003):
                    print(f"Ikuti cabe → X={x_mm:.1f}mm Y={y_mm:.1f}mm")
                    robot.movel(pos, VEL, ACC, 0.01, [], "", "", False, None)  # blend biar halus
                    last_x, last_y = x_m, y_m
            else:
                print("Cabe hilang dari kamera...")

        except socket.timeout:
            print("Tidak ada data dari kamera (timeout)")
            continue

        except KeyboardInterrupt:
            print("\nBerhenti oleh user.")
            break

except Exception as e:
    print("Error:", e)
finally:
    print("Mematikan robot dengan aman...")
    robot.power_on(False)
    robot.close()
    print("Robot OFF. Selesai.")
# FILE: robot_node.py
# Tugas: Terima data posisi dari vision_node → Gerak robot bertahap X → Z → Y

from siasun.cobot import DucoCobot
import zmq
import time
import numpy as np

# ====================== KONFIGURASI ROBOT ======================
ROBOT_IP = "192.168.101.157"
robot = DucoCobot(ROBOT_IP, 7003)

Rx, Ry, Rz = 0, 3.14159/2, 3.14159/2
X_MIN, X_MAX = -0.45110, 0.45110
Y_MIN, Y_MAX = 0.31017, 0.76918
Z_MIN, Z_MAX = 0.14006, 0.46545
SAFE_Z = 0.35
VEL_NORMAL = 0.25
VEL_PICK = 0.08
ACC = 1.0

# ZeroMQ: Subscriber (terima data dari vision_node)
context = zmq.Context()
socket = context.socket(zmq.SUB)
socket.connect("tcp://localhost:5555")  # Ganti IP jika vision di PC lain
socket.setsockopt(zmq.SUBSCRIBE, b"")  # Subscribe semua message

print("ROBOT NODE: Menghubungkan ke robot...")
robot.open()
robot.power_on(True)
robot.enable(True)
robot.movel([0, 0.55, SAFE_Z, Rx, Ry, Rz], VEL_NORMAL, ACC, 0.02, [], "", "", True, None)
print("ROBOT NODE: Siap! Menunggu data dari vision...")

picking_in_progress = False

def move_step_by_step(x, y, z):
    x = np.clip(x, X_MIN, X_MAX)
    y = np.clip(y, Y_MIN, Y_MAX)
    z = np.clip(z / 100.0, Z_MIN, Z_MAX)  # cm → m

    try:
        curr = robot.get_pose()[:3]
    except:
        curr = [0.0, 0.55, SAFE_Z]

    print(f"[ROBOT] Gerak bertahap ke X:{x:+.3f} Y:{y:.3f} Z:{z:.3f}m")

    # 1. X
    if abs(curr[0] - x) > 0.005:
        robot.movel([x, curr[1], SAFE_Z, Rx, Ry, Rz], VEL_NORMAL, ACC, 0.02, [], "", "", True, None)
        time.sleep(0.3)

    # 2. Z
    if abs(curr[2] - z) > 0.01:
        vel = VEL_NORMAL if z >= SAFE_Z else VEL_PICK
        robot.movel([x, curr[1], z, Rx, Ry, Rz], vel, ACC, 0.02, [], "", "", True, None)
        time.sleep(0.3)

    # 3. Y
    if abs(curr[1] - y) > 0.005:
        robot.movel([x, y, z, Rx, Ry, Rz], VEL_NORMAL, ACC, 0.02, [], "", "", True, None)

def pick_object(x, y, z_cm):
    global picking_in_progress
    if picking_in_progress: return
    picking_in_progress = True

    z_m = z_cm / 100.0
    print("\n[ROBOT] === MULAI PICKING ===")
    robot.movel([x, y, SAFE_Z, Rx, Ry, Rz], VEL_NORMAL, ACC, 0.02, [], "", "", True, None)
    move_step_by_step(x, y, z_cm + 2)  # +2cm buffer
    robot.movel([x, y, z_m, Rx, Ry, Rz], VEL_PICK, ACC, 0.02, [], "", "", True, None)
    time.sleep(0.5)
    print("   Gripper CLOSE (tambahkan IO)")
    time.sleep(1.5)
    robot.movel([x, y, SAFE_Z, Rx, Ry, Rz], VEL_NORMAL, ACC, 0.02, [], "", "", True, None)
    print("[ROBOT] === PICKING SELESAI ===\n")
    picking_in_progress = False

# Main loop
try:
    while True:
        try:
            data = socket.recv_pyobj(flags=zmq.NOBLOCK)
            x = data["target_x"]
            y = data["target_y"]
            z_cm = data["target_z"]
            ready_to_pick = data["bbox_size_ok"]
            locked = data["locked"]

            if locked and not picking_in_progress:
                move_step_by_step(x, y, SAFE_Z)

            if ready_to_pick and locked and not picking_in_progress:
                pick_object(x, y, z_cm)

        except zmq.Again:
            pass  # Tidak ada data baru
        time.sleep(0.01)  # Hindari CPU 100%

except KeyboardInterrupt:
    print("\nROBOT NODE: Shutdown...")
finally:
    robot.movel([0, 0.55, SAFE_Z, Rx, Ry, Rz], 0.3, 1.0, 0, [], "", "", True, None)
    robot.power_on(False)
    robot.close()
    socket.close()
    context.term()
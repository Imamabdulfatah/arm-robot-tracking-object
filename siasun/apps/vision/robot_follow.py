# FILE: auto_pick_chili_full.py
# YOLO + Tracker + DUCO Robot Auto Pickup dengan Workspace Limit + Tampilan Kamera Lengkap
# PERBAIKAN: Orientasi X/Y benar setelah rotate 90° clockwise

from ultralytics import YOLO
import cv2
import time
from collections import deque
import math
import numpy as np
from scipy.interpolate import interp1d
from siasun.cobot import DucoCobot

# ====================== KONFIGURASI ROBOT ======================
ROBOT_IP = "192.168.101.157"
robot = DucoCobot(ROBOT_IP, 7003)

# Orientasi gripper tetap (ambil dari atas)
Rx, Ry, Rz = 0, math.pi/2, math.pi/2

# Batas workspace dalam meter
X_MIN, X_MAX = -0.45110, 0.45110
Y_MIN, Y_MAX = 0.31017, 0.76918
Z_MIN, Z_MAX = 0.14006, 0.46545

# Safe height
SAFE_Z = 0.35  # 35 cm

# Kecepatan
VEL_NORMAL = 0.25   # m/s
VEL_PICK   = 0.08   # sangat pelan saat ambil
ACC_NORMAL = 1.0

# ====================== KONFIGURASI VISION ======================
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FRAME_CENTER_X = FRAME_WIDTH // 2   # 640 (setelah rotate: width = 1280)
FRAME_CENTER_Y = FRAME_HEIGHT // 2  # 360 (setelah rotate: height = 720)

# Pixel → mm (kalibrasi manual)
PIXEL_TO_MM = 0.62   # 1 px ≈ 0.62 mm

# Range bbox untuk trigger ambil
BBOX_PICK_MIN = 95
BBOX_PICK_MAX = 125

# Data kalibrasi jarak
CALIBRATION_DATA = [
    (54, 67, 45), (87, 89, 28), (115, 141, 15), (130, 152, 10),
    (31, 43, 60), (47, 61, 38), (56, 73, 32), (177, 216, 5),
    (180, 218, 4), (307, 358, 0), (101, 131, 18), (18, 19, 135), (22, 27, 105),
]
bbox_areas = [w*h for w, h, _ in CALIBRATION_DATA]
distances = [d for _, _, d in CALIBRATION_DATA]
sorted_data = sorted(zip(bbox_areas, distances))
sorted_areas, sorted_distances = zip(*sorted_data)
distance_interpolator = interp1d(sorted_areas, sorted_distances, kind='cubic', fill_value='extrapolate')

# ====================== INISIALISASI ======================
model = YOLO("best.engine", task="segment")
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

tracker = None
locked = False
picking_in_progress = False

current_x = current_y = current_z = 0
xyz_history = deque(maxlen=5)

print("Menghubungkan ke robot...")
robot.open()
robot.power_on(True)
robot.enable(True)
print("Robot SIAP! Mulai tracking & auto pickup...")

# Pindah ke posisi aman awal
robot.movel([0, (Y_MIN+Y_MAX)/2, SAFE_Z, Rx, Ry, Rz], VEL_NORMAL, ACC_NORMAL, 0.02, [], "", "", True, None)
print("Robot di posisi aman (Z=35cm)")

def calculate_distance(w, h):
    area = w * h
    try:
        d = float(distance_interpolator(area))
        return max(0, min(d, 200))
    except:
        return 0

def smooth_xyz(x, y, z):
    xyz_history.append((x, y, z))
    return (sum(p[0] for p in xyz_history) / len(xyz_history),
            sum(p[1] for p in xyz_history) / len(xyz_history),
            sum(p[2] for p in xyz_history) / len(xyz_history))

def move_to_safe(x_m, y_m, z_m=SAFE_Z):
    x_m = np.clip(x_m, X_MIN, X_MAX)
    y_m = np.clip(y_m, Y_MIN, Y_MAX)
    z_m = np.clip(z_m, Z_MIN, Z_MAX)
    robot.movel([x_m, y_m, z_m, Rx, Ry, Rz], VEL_NORMAL, ACC_NORMAL, 0.02, [], "", "", True, None)

def pick_object(x_m, y_m, z_target_m):
    global picking_in_progress
    if picking_in_progress: return
    picking_in_progress = True
    print("AMBIL CABAI! Turun pelan...")
    move_to_safe(x_m, y_m, z_target_m)
    print("Gripper close (tambahkan perintah gripper di sini)")
    time.sleep(1.5)
    move_to_safe(x_m, y_m, SAFE_Z)
    print("Selesai ambil, kembali ke safe height")
    picking_in_progress = False

# ====================== MAIN LOOP ======================
while True:
    ret, frame_orig = cap.read()
    if not ret: break
    
    # Rotate 90° clockwise
    frame = cv2.rotate(frame_orig, cv2.ROTATE_90_CLOCKWISE)
    
    # === Overlay dasar ===
    # Crosshair tengah
    cv2.line(frame, (FRAME_CENTER_X-40, FRAME_CENTER_Y), (FRAME_CENTER_X+40, FRAME_CENTER_Y), (255, 0, 0), 3)
    cv2.line(frame, (FRAME_CENTER_X, FRAME_CENTER_Y-40), (FRAME_CENTER_X, FRAME_CENTER_Y+40), (255, 0, 0), 3)
    cv2.circle(frame, (FRAME_CENTER_X, FRAME_CENTER_Y), 8, (255, 255, 255), -1)

    # Visualisasi workspace limit (dalam pixel)
    px_per_mm = 1 / PIXEL_TO_MM * 1000  # mm → pixel
    workspace_w = int((X_MAX - X_MIN) * px_per_mm)
    workspace_h = int((Y_MAX - Y_MIN) * px_per_mm)
    top_left_x = FRAME_CENTER_X - workspace_w // 2
    top_left_y = FRAME_CENTER_Y - workspace_h // 2
    cv2.rectangle(frame, (top_left_x, top_left_y),
                  (top_left_x + workspace_w, top_left_y + workspace_h),
                  (0, 255, 255), 3)
    cv2.putText(frame, "WORKSPACE LIMIT", (top_left_x, top_left_y-10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    # Status utama
    cv2.putText(frame, "AUTO PICK CHILI - DUCO ROBOT", (10, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
    status_color = (0, 255, 0) if locked else (0, 165, 255)
    cv2.putText(frame, f"Tracking: {'LOCKED' if locked else 'SEARCHING'} | Picking: {'YES' if picking_in_progress else 'NO'}",
                (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)

    if not locked:
        results = model(frame, imgsz=640, conf=0.4, verbose=False)[0]
        best_box = None
        best_conf = 0
        if results.boxes is not None:
            for box in results.boxes:
                if box.conf.item() > best_conf:
                    best_conf = box.conf.item()
                    x1,y1,x2,y2 = map(int, box.xyxy[0])
                    best_box = (x1,y1,x2-x1,y2-y1)
        if best_box and best_conf > 0.55:
            tracker = cv2.TrackerKCF_create()
            tracker.init(frame, best_box)
            locked = True
            print(f"CABAI TERDETEKSI & TERKUNCI (conf: {best_conf:.3f})")

    else:
        ok, bbox = tracker.update(frame)
        if ok:
            x, y, w, h = map(int, bbox)
            cx = x + w // 2
            cy = y + h // 2
            z_cm = calculate_distance(w, h)
            current_x, current_y, current_z = smooth_xyz(cx, cy, z_cm)

            # KONVERSI PIXEL → METER (sudah benar setelah rotate 90°)
            target_x_m =  (cy - FRAME_CENTER_Y) * PIXEL_TO_MM / 1000.0
            target_y_m = -(cx - FRAME_CENTER_X) * PIXEL_TO_MM / 1000.0 + 0.55
            target_z_m = current_z / 100.0

            # Gambar bbox
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 4)
            cv2.circle(frame, (cx, cy), 10, (0, 255, 255), -1)

            # Info detail pada bbox
            info_text = f"X:{target_x_m:+.3f}m  Y:{target_y_m:.3f}m  Z:{current_z:.1f}cm"
            cv2.putText(frame, info_text, (x, y-30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
            cv2.putText(frame, f"BBox: {w}x{h}px", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

            # Gerakan real-time
            if not picking_in_progress:
                move_to_safe(target_x_m, target_y_m, SAFE_Z)

            # Trigger ambil otomatis
            if (BBOX_PICK_MIN <= w <= BBOX_PICK_MAX and 
                BBOX_PICK_MIN <= h <= BBOX_PICK_MAX and 
                not picking_in_progress):
                print(f"TRIGGER AMBIL! BBox {w}x{h}px")
                pick_object(target_x_m, target_y_m, target_z_m + 0.02)

            # Info tambahan di pojok
            cv2.putText(frame, f"Target Pos: X={target_x_m:+.3f} Y={target_y_m:.3f} Z={target_z_m:.3f}m",
                        (10, frame.shape[0]-60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)
            cv2.putText(frame, f"Est. Distance: {current_z:.1f} cm",
                        (10, frame.shape[0]-30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)

        else:
            locked = False
            tracker = None
            print("Tracker hilang → cari ulang...")

    # === TAMPILAN KAMERA ===
    # 1. Full view (besar)
    cv2.imshow("FULL VIEW - AUTO PICK CHILI", frame)

    # 2. Small monitoring window (opsional, bisa ditutup)
    small_disp = cv2.resize(frame, (400, 720))
    cv2.imshow("MONITOR (Small)", small_disp)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ====================== SHUTDOWN ======================
cap.release()
cv2.destroyAllWindows()
robot.movel([0, 0.55, SAFE_Z, Rx, Ry, Rz], 0.3, 1.0, 0, [], "", "", True, None)
robot.power_on(False)
robot.close()
print("SELESAI & ROBOT KEMBALI KE HOME")
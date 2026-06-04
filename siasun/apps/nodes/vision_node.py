# FILE: vision_node.py
# Tugas: Deteksi cabai → Hitung posisi X, Y, Z → Kirim ke robot_node via ZeroMQ
# pip install pyzmq

from ultralytics import YOLO
import cv2
import time
import zmq
import pickle
import numpy as np
from collections import deque
from scipy.interpolate import interp1d

# ====================== KONFIGURASI VISION ======================
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FRAME_CENTER_X = FRAME_WIDTH // 2
FRAME_CENTER_Y = FRAME_HEIGHT // 2

PIXEL_TO_MM = 0.62
BBOX_PICK_MIN = 95
BBOX_PICK_MAX = 125

# Kalibrasi jarak (sama seperti sebelumnya)
CALIBRATION_DATA = [
    (54, 67, 45), (87, 89, 28), (115, 141, 15), (130, 152, 10),
    (31, 43, 60), (47, 61, 38), (56, 73, 32), (177, 216, 5),
    (180, 218, 4), (307, 358, 0), (101, 131, 18), (18, 19, 135), (22, 27, 105),
]
areas = [w*h for w, h, _ in CALIBRATION_DATA]
dists = [d for _, _, d in CALIBRATION_DATA]
distance_interpolator = interp1d(sorted(areas), sorted(dists), kind='cubic', fill_value='extrapolate')

# Inisialisasi YOLO dan kamera
model = YOLO("best.engine", task="segment")
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

# ZeroMQ: Publisher (kirim data posisi ke robot_node)
context = zmq.Context()
socket = context.socket(zmq.PUB)
socket.bind("tcp://*:5555")  # Robot akan subscribe ke port ini

tracker = None
locked = False
xyz_history = deque(maxlen=5)

print("VISION NODE: Mulai deteksi cabai... (Kirim data ke port 5555)")

def calculate_distance(w, h):
    area = w * h
    try:
        return max(0, min(float(distance_interpolator(area)), 200))
    except:
        return 0

def smooth_z(dist_cm):
    xyz_history.append(dist_cm)
    return sum(xyz_history) / len(xyz_history)

while True:
    ret, frame = cap.read()
    if not ret:
        continue

    # Tampilan dasar
    cv2.putText(frame, "VISION NODE - Deteksi Cabai", (10, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
    cv2.line(frame, (FRAME_CENTER_X-40, FRAME_CENTER_Y), (FRAME_CENTER_X+40, FRAME_CENTER_Y), (255,0,0), 3)
    cv2.line(frame, (FRAME_CENTER_X, FRAME_CENTER_Y-40), (FRAME_CENTER_X, FRAME_CENTER_Y+40), (255,0,0), 3)

    data_to_send = {
        "target_x": 0.0,
        "target_y": 0.55,
        "target_z": 35.0,   # cm
        "bbox_size_ok": False,
        "locked": False,
        "timestamp": time.time()
    }

    if not locked:
        results = model(frame, imgsz=640, conf=0.4, verbose=False)[0]
        best_box = None
        best_conf = 0
        if results.boxes is not None:
            for box in results.boxes:
                conf = box.conf.item()
                if conf > best_conf:
                    best_conf = conf
                    x1,y1,x2,y2 = map(int, box.xyxy[0])
                    best_box = (x1, y1, x2-x1, y2-y1)
        if best_box and best_conf > 0.55:
            tracker = cv2.TrackerKCF_create()
            tracker.init(frame, best_box)
            locked = True
            print(f"[VISION] Cabai terkunci (conf: {best_conf:.2f})")

    else:
        ok, bbox = tracker.update(frame)
        if ok:
            x, y, w, h = map(int, bbox)
            cx = x + w // 2
            cy = y + h // 2
            z_cm = calculate_distance(w, h)
            z_cm = smooth_z(z_cm)

            # Konversi pixel → meter (orientasi NORMAL)
            target_x_m = (cx - FRAME_CENTER_X) * PIXEL_TO_MM / 1000.0
            target_y_m = (FRAME_CENTER_Y - cy) * PIXEL_TO_MM / 1000.0 + 0.55
            target_z_cm = z_cm

            bbox_ok = BBOX_PICK_MIN <= w <= BBOX_PICK_MAX and BBOX_PICK_MIN <= h <= BBOX_PICK_MAX

            data_to_send = {
                "target_x": round(target_x_m, 4),
                "target_y": round(target_y_m, 4),
                "target_z": round(target_z_cm, 1),
                "bbox_size_ok": bbox_ok,
                "locked": True,
                "timestamp": time.time()
            }

            # Gambar di layar
            cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 4)
            cv2.circle(frame, (cx, cy), 10, (0,255,255), -1)
            cv2.putText(frame, f"X:{target_x_m:+.3f}m Y:{target_y_m:.3f}m Z:{z_cm:.1f}cm",
                        (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
            if bbox_ok:
                cv2.putText(frame, "READY TO PICK!", (x, y+h+30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 3)

            locked = True
        else:
            locked = False
            print("[VISION] Tracker hilang")

    # Kirim data ke robot_node (setiap frame)
    socket.send_pyobj(data_to_send)

    # Status
    status = "LOCKED" if data_to_send["locked"] else "SEARCHING"
    pick = "READY" if data_to_send["bbox_size_ok"] else "WAIT"
    cv2.putText(frame, f"Status: {status} | Pick: {pick}", (10, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0) if data_to_send["locked"] else (0,165,255), 2)

    cv2.imshow("VISION NODE - Camera Feed", frame)
    small = cv2.resize(frame, (640, 360))
    cv2.imshow("Monitor Kecil", small)

    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
socket.close()
context.term()
print("VISION NODE: Berhenti.")
"""YOLO + KCF tracker — kirim posisi cabai ke arm_follow via UDP."""

import json
import socket
import time
from collections import deque

import cv2
from ultralytics import YOLO

from siasun import config

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

model = YOLO(config.YOLO_MODEL, task="segment")
cap = cv2.VideoCapture(config.CAMERA_INDEX)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)

cv2.namedWindow("CABAI TRACKER → DUCO ROBOT", cv2.WINDOW_NORMAL)

# ====================== KALIBRASI 3D (SESUAIKAN!) ======================
REAL_WIDTH_CM = 2.8
FOCAL_LENGTH_PX = 615
FRAME_CENTER_X = 640
FRAME_CENTER_Y = 360

tracker = None
locked = False
fps_queue = deque(maxlen=30)

# Warmup
print("Warming up YOLO engine...")
for _ in range(10):
    ret, _ = cap.read()
    if ret:
        model(_, imgsz=640, verbose=False)

print("MULAI! Menunggu cabai → lock otomatis → kirim ke robot!")

while True:
    ret, frame = cap.read()
    if not ret: break

    start_time = time.time()

    if not locked:
        results = model(frame, imgsz=640, conf=0.4, verbose=False)[0]
        best_box = None
        best_conf = 0.0

        if results.boxes is not None:
            for box in results.boxes:
                conf = box.conf.item()
                if conf > best_conf:
                    best_conf = conf
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    best_box = (x1, y1, x2-x1, y2-y1)

        if best_box and best_conf > 0.55:
            tracker = cv2.TrackerKCF_create()
            tracker.init(frame, best_box)
            locked = True
            print(f"\nCABAI TERKUNCI! Conf: {best_conf:.2f} → YOLO OFF, kirim data ke robot!")

        annotated = results.plot()
        frame = cv2.addWeighted(frame, 0.6, annotated, 0.4, 0)

    else:
        ok, bbox = tracker.update(frame)
        if ok:
            x, y, w, h = [int(v) for v in bbox]
            center_x = x + w // 2
            center_y = y + h // 2

            # Hitung jarak Z (cm)
            z_cm = (REAL_WIDTH_CM * FOCAL_LENGTH_PX) / w if w > 10 else 999

            # Hitung X, Y relatif dari tengah kamera (dalam cm)
            x_cm = (center_x - FRAME_CENTER_X) * (z_cm / FOCAL_LENGTH_PX)
            y_cm = (center_y - FRAME_CENTER_Y) * (z_cm / FOCAL_LENGTH_PX)

            # Konversi ke frame kerja robot (mm) — kalibrasi di siasun/config.py
            x_mm = int(-x_cm * 11.5)
            y_mm = int(-y_cm * 11.5 + config.CAM_OFFSET_Y_MM)

            # Kirim via UDP
            data = {
                "detected": True,
                "x_mm": x_mm,
                "y_mm": y_mm,
                "z_cm": round(z_cm, 1),
                "w_px": w
            }
            sock.sendto(
                json.dumps(data).encode(),
                (config.UDP_TARGET_IP, config.UDP_PORT),
            )

            # Gambar
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0,255,0), 6)
            cv2.circle(frame, (center_x, center_y), 12, (0,255,255), -1)
            cv2.putText(frame, f"{x_mm}, {y_mm} mm", (x, y-40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 3)
            cv2.putText(frame, f"Z: {z_cm:.1f}cm", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 3)
            cv2.putText(frame, "TERKUNCI → ROBOT IKUT", (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0,255,0), 4)

        else:
            locked = False
            tracker = None
            data = {"detected": False}
            sock.sendto(
                json.dumps(data).encode(),
                (config.UDP_TARGET_IP, config.UDP_PORT),
            )
            print("Cabai hilang → cari lagi...")

    # FPS
    fps = 1.0 / (time.time() - start_time)
    fps_queue.append(fps)
    avg_fps = sum(fps_queue) / len(fps_queue)
    cv2.putText(frame, f"FPS: {avg_fps:.1f}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0,255,0) if avg_fps>100 else (0,0,255), 4)

    disp = cv2.resize(frame, (1000, 560))
    cv2.imshow("CABAI TRACKER → DUCO ROBOT", disp)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
sock.close()
# file: camera_object_tracker.py
# Jalankan file ini TERLEBIH DAHULU

import cv2
import torch
import numpy as np
import socket
import json
import time
from ultralytics import YOLO

# ====================== KONFIGURASI ======================
MODEL_PATH = "best.pt"          # Ganti dengan nama file .pt kamu
CAMERA_INDEX = 0                     # 0 = webcam bawaan, atau ganti ke 1/2 atau rtsp url
CONFIDENCE_THRESHOLD = 0.5

# Area kerja di papan catur (dalam piksel) - sesuaikan dengan kamera kamu!
# Format: [x_min, y_min, x_max, y_max] dalam piksel
WORK_AREA_PIXELS = [100, 50, 540, 430]   # Contoh untuk kamera 640x480

# Area kerja di user frame robot (mm) - sesuai papan catur kamu
X_MIN_MM, X_MAX_MM = -250, -100
Y_MIN_MM, Y_MAX_MM = 200, 450

# UDP untuk kirim data ke robot (cepat & ringan)
UDP_IP = "127.0.0.1"        # Ganti jadi IP komputer robot kalau beda PC
UDP_PORT = 5005
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Load model YOLO yang sudah kamu train
model = YOLO(MODEL_PATH)
print(f"Model {MODEL_PATH} berhasil dimuat!")

cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    raise Exception("Kamera tidak bisa dibuka!")

print("Camera tracker START! Tekan 'q' untuk keluar.")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Crop hanya area kerja (lebih cepat + akurat)
    x1, y1, x2, y2 = WORK_AREA_PIXELS
    crop = frame[y1:y2, x1:x2]

    results = model(crop, conf=CONFIDENCE_THRESHOLD, verbose=False)
    
    cabe_detected = False
    target_x_mm = 0
    target_y_mm = 0

    for r in results:
        boxes = r.boxes
        for box in boxes:
            if int(box.cls[0]) == 0:  # asumsi class 0 = 'cabe'
                x1b, y1b, x2b, y2b = map(int, box.xyxy[0])
                conf = box.conf[0]
                
                # Titik tengah cabe
                center_x = (x1b + x2b) // 2
                center_y = (y1b + y2b) // 2

                # Map piksel ke mm (linear mapping)
                pixel_width = x2 - x1
                pixel_height = y2 - y1
                target_x_mm = np.interp(center_x, [0, pixel_width], [X_MIN_MM, X_MAX_MM])
                target_y_mm = np.interp(center_y, [0, pixel_height], [Y_MIN_MM, Y_MAX_MM])

                cabe_detected = True

                # Gambar kotak + titik tengah
                cv2.rectangle(crop, (x1b, y1b), (x2b, y2b), (0, 255, 0), 2)
                cv2.circle(crop, (center_x, center_y), 8, (0, 0, 255), -1)
                cv2.putText(crop, f"Cabe {conf:.2f}", (x1b, y1b-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    # Gambar area kerja
    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 0), 2)
    frame[y1:y2, x1:x2] = crop

    # Kirim data ke robot via UDP (hanya kalau ada cabe)
    data = {
        "detected": cabe_detected,
        "x_mm": round(target_x_mm, 2),
        "y_mm": round(target_y_mm, 2),
        "timestamp": time.time()
    }
    sock.sendto(json.dumps(data).encode(), (UDP_IP, UDP_PORT))

    cv2.imshow("Cabe Tracker - Tekan q untuk keluar", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("Camera tracker berhenti.")
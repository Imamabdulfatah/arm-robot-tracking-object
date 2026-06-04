# file: simulasi_cabe_auto_distance.py
# Tambah fitur: Y maju-mundur otomatis sesuai besar-kecil cabe

import cv2
import numpy as np
from ultralytics import YOLO
import threading
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# ==================== CONFIG ====================
MODEL_PATH = "best.pt"              # ganti dengan file .pt kamu
CAM_INDEX  = 0

# Area kerja di kamera (piksel)
WORK_AREA = [120, 80, 520, 400]     # [x1, y1, x2, y2]

# Mapping piksel → mm di papan catur
X_MM_RANGE = [-250, -100]
Y_MM_RANGE = [200, 450]

# Offset base frame (dari pengukuran kamu sebelumnya)
X_BASE_AT_MINUS195 = -0.14028   # X = -195 mm di user frame
Y_BASE_AT_370      =  0.38481   # Y =  370 mm di user frame
Z_SAFE             =  0.18733   # 28 mm di atas (default)

# Parameter jarak otomatis berdasarkan ukuran bounding box
BOX_MIN_PIXEL = 30      # cabe sangat kecil/jauh
BOX_MAX_PIXEL = 250     # cabe sangat besar/dekat
Y_NEAR_MM     = 250     # cabe besar → robot maju (Y kecil)
Y_FAR_MM      = 420     # cabe kecil → robot mundur (Y besar)

# ==================== MODEL (CPU RINGAN) ====================
print("Loading YOLOv8 (CPU optimized)...")
model = YOLO(MODEL_PATH)
model.to('cpu')
model.fuse()                                # 2-3x lebih cepat di CPU
print("Model siap!")

# ==================== SIMULATOR 3D ====================
class RobotSim:
    def __init__(self):
        self.fig, self.ax = plt.subplots(figsize=(8,6), subplot_kw={'projection':'3d'})
        self.ax.set_xlim(-0.6, 0.1); self.ax.set_ylim(0.0, 0.6); self.ax.set_zlim(0, 0.6)
        self.target = [X_BASE_AT_MINUS195, Y_BASE_AT_370, Z_SAFE]

    def update(self, x_mm, y_mm, box_size_px):
        # 1. Hitung Y otomatis berdasarkan ukuran box
        ratio = np.clip((box_size_px - BOX_MIN_PIXEL) / (BOX_MAX_PIXEL - BOX_MIN_PIXEL), 0, 1)
        target_y_mm = Y_NEAR_MM + (Y_FAR_MM - Y_NEAR_MM) * (1 - ratio)   # besar → Y kecil

        # 2. Konversi ke meter base frame
        x_m = X_BASE_AT_MINUS195 + (x_mm + 195) * 0.001
        y_m = Y_BASE_AT_370      + (target_y_mm - 370) * 0.001

        self.target = [x_m, y_m, Z_SAFE]

    def draw(self, _):
        self.ax.cla()
        self.ax.set_xlim(-0.6, 0.1); self.ax.set_ylim(0.0, 0.6); self.ax.set_zlim(0, 0.6)
        self.ax.set_xlabel('X (m)'); self.ax.set_ylabel('Y (m)'); self.ax.set_zlabel('Z (m)')
        self.ax.set_title(f'AUTO DISTANCE | Cabe @ X={self.target[0]:.3f}m Y={self.target[1]:.3f}m')

        joints = np.array([
            [0, 0, 0],
            [0, 0, 0.25],
            [self.target[0]*0.5, self.target[1]*0.5, 0.35],
            [self.target[0]*0.9, self.target[1]*0.9, 0.30],
            self.target
        ])
        self.ax.plot(joints[:,0], joints[:,1], joints[:,2], 'o-', color='steelblue', lw=6, ms=10)
        self.ax.scatter(*self.target, color='red', s=250, label='Gripper (Auto Y)')
        self.ax.legend()

# ==================== KAMERA + LOGIKA ====================
def camera_loop():
    global sim
    cap = cv2.VideoCapture(CAM_INDEX)
    cap.set(3, 640); cap.set(4, 480)

    while True:
        ret, frame = cap.read()
        if not ret: break

        x1, y1, x2, y2 = WORK_AREA
        crop = frame[y1:y2, x1:x2]

        results = model.predict(crop, imgsz=320, conf=0.4, device='cpu', verbose=False)

        found = False
        for r in results:
            if r.boxes is not None:
                for box in r.boxes:
                    if int(box.cls[0]) == 0:          # class cabe
                        bx1, by1, bx2, by2 = map(int, box.xyxy[0])
                        cx = (bx1 + bx2) // 2
                        cy = (by1 + by2) // 2
                        box_w = bx2 - bx1
                        box_h = by2 - by1
                        box_size = max(box_w, box_h)   # pakai yang terbesar

                        # Mapping X tetap pakai titik tengah
                        px_w = x2 - x1
                        px_h = y2 - y1
                        target_x_mm = int(np.interp(cx, [0, px_w], X_MM_RANGE))
                        target_y_center_mm = int(np.interp(cy, [0, px_h], Y_MM_RANGE))

                        # UPDATE POSISI ROBOT (X tetap, Y otomatis dari ukuran box)
                        sim.update(target_x_mm, target_y_center_mm, box_size)
                        found = True

                        # Visual di kamera
                        cv2.rectangle(crop, (bx1,by1), (bx2,by2), (0,255,0), 3)
                        cv2.circle(crop, (cx,cy), 10, (0,0,255), -1)
                        cv2.putText(frame, f"CABE Size={box_size}px → Y={target_y_center_mm+(Y_FAR_MM-Y_NEAR_MM)*(1-(box_size-BOX_MIN_PIXEL)/(BOX_MAX_PIXEL-BOX_MIN_PIXEL)): .0f}mm",
                                    (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)

        if not found:
            cv2.putText(frame, "Cabe TIDAK terdeteksi", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,0,255), 2)

        frame[y1:y2, x1:x2] = crop
        cv2.imshow("AUTO DISTANCE Y berdasarkan ukuran cabe (tekan q untuk keluar)", frame)
        if cv2.waitKey(1) == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    plt.close()

# ==================== JALANKAN ====================
if __name__ == "__main__":
    sim = RobotSim()
    t = threading.Thread(target=camera_loop, daemon=True)
    t.start()
    ani = FuncAnimation(sim.fig, sim.draw, interval=50, cache_frame_data=False)
    plt.show()
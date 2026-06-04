"""Konfigurasi robot DUCO dan pipeline agrobot."""

import math

# --- Koneksi robot ---
ROBOT_IP = "10.102.57.210"
ROBOT_PORT = 7003

# --- Gerak default (movel) ---
DEFAULT_VELOCITY = 3
DEFAULT_ACCELERATION = 6
FOLLOW_VELOCITY = 1.2
FOLLOW_ACCELERATION = 2.5

# --- Orientasi TCP (rad) ---
TCP_RX = 0.0
TCP_RY = math.pi / 2
TCP_RZ = math.pi / 2

# --- Posisi & area kerja (meter) ---
HOME_POSE = [-0.14028, 0.38481, 0.18733, TCP_RX, TCP_RY, TCP_RZ]
GOTO_POSE = [-0.2105, 0.3687, 0.0280, -0.17, TCP_RY, TCP_RZ]
ARM_HOME_Z = 0.25
Z_SAFE = 0.18733
Z_PICK = 0.03

# Offset mapping kamera → frame robot (arm_follow)
WORKSPACE_ORIGIN_X = -0.14028
WORKSPACE_ORIGIN_Y = 0.38481
MM_PER_PIXEL_SCALE = 0.001
CAM_OFFSET_X_MM = 195
CAM_OFFSET_Y_MM = 370

# --- UDP (kamera → lengan) ---
UDP_BIND_HOST = "0.0.0.0"
UDP_PORT = 5005
UDP_TARGET_IP = "10.102.57.100"  # IP host yang menjalankan arm_follow

# --- Kamera / YOLO ---
YOLO_MODEL = "best.engine"
CAMERA_INDEX = 0
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720

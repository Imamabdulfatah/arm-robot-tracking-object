# SIASUN Agrobot

Kontrol robot DUCO/SIASUN untuk **agrobot**: deteksi objek (cabai), tracking kamera, dan gerak lengan via UDP.

## Struktur

```
SIASUN/
├── siasun/
│   ├── config.py          # IP robot, pose, UDP, kamera — edit di sini
│   ├── cobot/             # Klien Thrift DucoCobot
│   └── apps/
│       └── agrobot/       # Fokus development
│           ├── camera_tracker.py   # Kamera + YOLO → UDP
│           ├── arm_follow.py       # UDP → gerak robot
│           ├── init_robot.py       # Connect + home
│           ├── goto_pose.py        # Tes satu pose
│           └── test_move.py        # Alias init
├── scripts/
│   └── test_connection.py
├── gen_py/, thrift/       # Vendor RPC
└── requirements.txt
```

Modul lain (`vision/`, `control/`, `nodes/`) adalah eksperimen/legacy; alur utama agrobot ada di `siasun/apps/agrobot/`.

## Menjalankan agrobot

Dari folder root `SIASUN` (dua terminal):

```bash
# Terminal 1 — kamera & deteksi
python -m siasun.apps.agrobot.camera_tracker

# Terminal 2 — lengan robot (harus jalan di mesin yang terhubung ke robot)
python -m siasun.apps.agrobot.arm_follow
```

Tes tanpa kamera:

```bash
python scripts/test_connection.py
python -m siasun.apps.agrobot.init_robot
python -m siasun.apps.agrobot.goto_pose
```

Atau:

```bash
python -m siasun.apps.agrobot
```

## Konfigurasi

Semua parameter di [`siasun/config.py`](siasun/config.py):

- `ROBOT_IP`, `ROBOT_PORT`
- `HOME_POSE`, `GOTO_POSE`, `Z_SAFE`
- `UDP_PORT`, `UDP_TARGET_IP`
- `YOLO_MODEL`, resolusi kamera

## Impor di kode

```python
from siasun import config
from siasun.cobot import DucoCobot, create_default_op
```

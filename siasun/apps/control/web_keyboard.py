# panen_cabe_web.py
# Versi WEB - Kontrol Robot Panen Cabe dari Browser/HP (Mobile Friendly + Real-time)

import math
from flask import Flask, render_template_string, jsonify, request
from flask_socketio import SocketIO, emit
from siasun.cobot import DucoCobot
from collections import deque
import threading
import time

IP   = "10.102.57.210"
PORT = 7003

# Batas aman (meter)
X_MIN, X_MAX = -0.640,  0.640
Y_MIN, Y_MAX =  0.330,  0.675
Z_MIN, Z_MAX =  0.118,  0.550

Rx, Ry, Rz = 0, math.pi/2, math.pi/2

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

class RobotController:
    def __init__(self):
        self.robot = None
        self.connected = False
        self.pos = [-0.14028, 0.38481, 0.18733]  # meter
        self.move_queue = deque()
        self.queue_lock = threading.Lock()
        self.worker_running = False
        self.status_text = "Belum terkoneksi"
        self.start_worker_thread()

    def clamp(self):
        self.pos[0] = max(X_MIN, min(X_MAX, self.pos[0]))
        self.pos[1] = max(Y_MIN, min(Y_MAX, self.pos[1]))
        self.pos[2] = max(Z_MIN, min(Z_MAX, self.pos[2]))

    def enqueue_move(self, blocking=False):
        with self.queue_lock:
            if blocking:
                self.move_queue.clear()
            self.move_queue.append(self.pos.copy())
            if not self.worker_running:
                self.worker_running = True
                threading.Thread(target=self.move_worker, daemon=True).start()

    def move_worker(self):
        while True:
            with self.queue_lock:
                if not self.move_queue:
                    self.worker_running = False
                    break
                target_pos = self.move_queue.popleft()

            if self.robot:
                target = target_pos + [Rx, Ry, Rz]
                try:
                    # vel=6, acc=12, blend=0.01m (10mm) → smooth!
                    self.robot.movel(target, 6, 12, 0.01, [], "", "", False, None)
                except:
                    pass
            time.sleep(0.01)  # kecil agar responsif

    def gerak(self, axis, mm):
        if not self.connected:
            return False
        d = mm / 1000.0
        if axis == "x": self.pos[0] += d
        elif axis == "y": self.pos[1] += d
        elif axis == "z": self.pos[2] += d
        self.clamp()
        self.enqueue_move()
        return True

    def go_home(self):
        self.pos = [-0.14028, 0.38481, 0.18733]
        self.enqueue_move(blocking=True)

    def z_ke(self, z_mm):
        self.pos[2] = z_mm / 1000.0
        self.clamp()
        self.enqueue_move(blocking=True)

    def connect(self):
        try:
            self.robot = DucoCobot(IP, PORT)
            if self.robot.open() != 0: raise
            if self.robot.power_on(True) not in [0,4]: raise
            if self.robot.enable(True) not in [0,4]: raise
            self.connected = True
            self.status_text = "TERKONEKSI! (WEB MODE)"
            return True
        except:
            self.status_text = "Gagal konek!"
            return False

    def disconnect(self):
        if self.robot:
            try: self.robot.power_on(False); self.robot.close()
            except: pass
        self.connected = False
        self.status_text = "Terputus"

    def estop(self):
        if self.robot:
            try: self.robot.power_on(False)
            except: pass
        with self.queue_lock:
            self.move_queue.clear()
        self.status_text = "EMERGENCY STOP!"

    def get_status(self):
        x = round(self.pos[0]*1000, 1)
        y = round(self.pos[1]*1000, 1)
        z = round(self.pos[2]*1000, 1)
        return {
            "pos": f"X: {x:6} mm | Y: {y:6} mm | Z: {z:6} mm",
            "status": self.status_text,
            "connected": self.connected
        }

controller = RobotController()

# HTML Template (mobile friendly)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ROBOT PANEN CABE - WEB CONTROL</title>
    <style>
        body { font-family: Arial; background: #2c3e50; color: white; text-align: center; margin: 0; padding: 10px; }
        h1 { color: #e74c3c; }
        .status { font-size: 1.2em; padding: 10px; background: #34495e; border-radius: 10px; margin: 20px; }
        .pos { font-family: Courier; font-size: 1.5em; font-weight: bold; color: #2ecc71; margin: 20px; }
        .btn { font-size: 1.2em; padding: 20px; margin: 10px; border: none; border-radius: 10px; color: white; width: 120px; }
        .xy-grid { display: grid; grid-template-columns: repeat(3, 1fr); max-width: 400px; margin: 20px auto; }
        .z-grid { display: grid; grid-template-columns: repeat(3, 1fr); max-width: 400px; margin: 20px auto; gap: 10px; }
        .big-btn { font-size: 1.5em; padding: 25px; width: 80%; max-width: 400px; margin: 20px auto; display: block; }
        .connect { background: #27ae60; }
        .disconnect { background: #e74c3c; }
        .home { background: #9b59b6; }
        .preset { background: #f1c40f; color: black; }
        .estop { background: #c0392b; }
    </style>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.2/socket.io.js"></script>
    <script>
        const socket = io();
        socket.on('update', data => {
            document.getElementById('pos').innerText = data.pos;
            document.getElementById('status').innerText = data.status;
            document.getElementById('connect-btn').innerText = data.connected ? 'PUTUSKAN KONEKSI' : 'KONEKSI ROBOT';
            document.getElementById('connect-btn').classList.toggle('disconnect', data.connected);
            document.getElementById('connect-btn').classList.toggle('connect', !data.connected);
        });
        function send(cmd, value=0) {
            fetch('/api/' + cmd + (value ? '/' + value : '')).then(() => {});
        }
    </script>
</head>
<body>
    <h1>ROBOT PANEN CABE<br><small>Kontrol dari HP / Browser</small></h1>
    <div class="status" id="status">Loading...</div>
    <div class="pos" id="pos">Loading...</div>

    <button class="btn big-btn connect" id="connect-btn" onclick="send('toggle')">KONEKSI ROBOT</button>

    <div class="xy-grid">
        <div></div>
        <button class="btn" style="background:#3498db;" onclick="send('y',10)">Y +10</button>
        <div></div>
        <button class="btn" style="background:#e67e22;" onclick="send('x',-10)">X -10</button>
        <button class="btn home" onclick="send('home')">HOME</button>
        <button class="btn" style="background:#e67e22;" onclick="send('x',10)">X +10</button>
        <div></div>
        <button class="btn" style="background:#3498db;" onclick="send('y',-10)">Y -10</button>
        <div></div>
    </div>

    <h3>KETINGGIAN (Z)</h3>
    <div class="z-grid">
        <button class="btn" style="background:#27ae60;" onclick="send('z',20)">+20 mm</button>
        <button class="btn" style="background:#27ae60;" onclick="send('z',10)">+10 mm</button>
        <button class="btn" style="background:#27ae60;" onclick="send('z',5)">+5 mm</button>
        <button class="btn" style="background:#c0392b;" onclick="send('z',-5)">-5 mm</button>
        <button class="btn" style="background:#c0392b;" onclick="send('z',-10)">-10 mm</button>
        <button class="btn" style="background:#c0392b;" onclick="send('z',-20)">-20 mm</button>
    </div>

    <button class="btn big-btn preset" onclick="send('zke',400)">Z Aman 400 mm</button>
    <button class="btn big-btn estop" onclick="send('estop')">EMERGENCY STOP</button>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/toggle')
def toggle():
    if controller.connected:
        controller.disconnect()
    else:
        controller.connect()
    return jsonify(success=True)

@app.route('/api/gerak/<axis>/<int:mm>')
def api_gerak(axis, mm):
    controller.gerak(axis, mm)
    return jsonify(success=True)

@app.route('/api/home')
def home():
    controller.go_home()
    return jsonify(success=True)

@app.route('/api/zke/<int:z_mm>')
def zke(z_mm):
    controller.z_ke(z_mm)
    return jsonify(success=True)

@app.route('/api/estop')
def estop():
    controller.estop()
    return jsonify(success=True)

# Background thread untuk broadcast update posisi & status setiap 300ms
def background_update():
    while True:
        socketio.emit('update', controller.get_status())
        time.sleep(0.3)

if __name__ == '__main__':
    threading.Thread(target=background_update, daemon=True).start()
    socketio.run(app, host='0.0.0.0', port=5000)
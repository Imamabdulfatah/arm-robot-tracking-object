# panen_cabe_gui_PERFECT.py
# GUI Panen Cabe DUCO/SIASUN - Versi PERFECT sesuai request terbaru

import math
import tkinter as tk
from tkinter import messagebox
from siasun.cobot import DucoCobot

IP   = "10.102.57.210"
PORT = 7003

# Batas aman (meter)
X_MIN, X_MAX = -0.640,  0.640
Y_MIN, Y_MAX =  0.330,  0.675
Z_MIN, Z_MAX =  0.118,  0.550

Rx, Ry, Rz = 0, math.pi/2, math.pi/2   # tetap menghadap depan

class PanenCabe:
    def __init__(self):
        self.robot = None
        self.connected = False
        # Posisi awal kamu (meter)
        self.pos = [-0.14028, 0.38481, 0.18733]

        self.root = tk.Tk()
        self.root.title("ROBOT PANEN CABE")
        self.root.geometry("750x850")
        self.root.configure(bg="#2c3e50")

        # ============== KONEKSI ==============
        tk.Label(self.root, text="PANEN CABE OTOMATIS", font=("Arial", 20, "bold"),
                 fg="#e74c3c", bg="#2c3e50").pack(pady=15)

        self.btn_connect = tk.Button(self.root, text="KONEKSI ROBOT", font=("Arial", 14, "bold"),
                                     width=20, height=2, bg="#27ae60", fg="white", command=self.toggle)
        self.btn_connect.pack(pady=10)

        self.status = tk.Label(self.root, text="Belum terkoneksi", font=("Arial", 14),
                               fg="orange", bg="#2c3e50")
        self.status.pack(pady=5)

        # ============== POSISI ==============
        self.pos_lbl = tk.StringVar(value="X: -140.3 mm | Y: 384.8 mm | Z: 187.3 mm")
        tk.Label(self.root, textvariable=self.pos_lbl, font=("Courier", 16, "bold"),
                 fg="#2ecc71", bg="#2c3e50").pack(pady=20)

        # ============== GERAK X Y ==============
        xyf = tk.Frame(self.root, bg="#2c3e50")
        xyf.pack(pady=20)

        tk.Button(xyf, text="Y +10", font=("Arial", 12, "bold"), width=8, height=2, bg="#3498db", fg="white",
                  command=lambda: self.gerak("y",10)).grid(row=0, column=1, pady=8)
        tk.Button(xyf, text="X -10", font=("Arial", 12, "bold"), width=8, height=2, bg="#e67e22", fg="white",
                  command=lambda: self.gerak("x",-10)).grid(row=1, column=0, padx=8)
        tk.Button(xyf, text="HOME", font=("Arial", 14, "bold"), width=8, height=2, bg="#9b59b6", fg="white",
                  command=self.go_home).grid(row=1, column=1)                     # <<<< HOME KE POSISI KAMU
        tk.Button(xyf, text="X +10", font=("Arial", 12, "bold"), width=8, height=2, bg="#e67e22", fg="white",
                  command=lambda: self.gerak("x",10)).grid(row=1, column=2, padx=8)
        tk.Button(xyf, text="Y -10", font=("Arial", 12, "bold"), width=8, height=2, bg="#3498db", fg="white",
                  command=lambda: self.gerak("y",-10)).grid(row=2, column=1, pady=8)

        # ============== GERAK Z (ADA +10 & -10) ==============
        zf = tk.Frame(self.root, bg="#2c3e50")
        zf.pack(pady=30)

        tk.Label(zf, text="KETINGGIAN (Z)", font=("Arial", 14, "bold"), fg="white", bg="#2c3e50").pack()

        zb = tk.Frame(zf, bg="#2c3e50")
        zb.pack(pady=10)

        tk.Button(zb, text="+20 mm", font=("Arial", 12), width=9, bg="#27ae60", fg="white",
                  command=lambda: self.gerak("z",20)).grid(row=0, column=0, padx=5)
        tk.Button(zb, text="+10 mm", font=("Arial", 12), width=9, bg="#27ae60", fg="white",
                  command=lambda: self.gerak("z",10)).grid(row=0, column=1, padx=5)
        tk.Button(zb, text="+5 mm",  font=("Arial", 12), width=9, bg="#27ae60", fg="white",
                  command=lambda: self.gerak("z",5)).grid(row=0, column=2, padx=5)

        tk.Button(zb, text="-5 mm",  font=("Arial", 12), width=9, bg="#c0392b", fg="white",
                  command=lambda: self.gerak("z",-5)).grid(row=1, column=0, padx=5, pady=10)
        tk.Button(zb, text="-10 mm", font=("Arial", 12), width=9, bg="#c0392b", fg="white",
                  command=lambda: self.gerak("z",-10)).grid(row=1, column=1, padx=5)
        tk.Button(zb, text="-20 mm", font=("Arial", 12), width=9, bg="#c0392b", fg="white",
                  command=lambda: self.gerak("z",-20)).grid(row=1, column=2, padx=5)

        # ============== PRESET ==============
        pf = tk.Frame(self.root, bg="#2c3e50")
        pf.pack(pady=20)
        tk.Button(pf, text="Z Aman 400 mm", font=("Arial", 12), width=18, bg="#f1c40f",
                  command=lambda: self.z_ke(400)).pack(pady=5)

        # ============== EMERGENCY ==============
        tk.Button(self.root, text="EMERGENCY STOP", font=("Arial", 16, "bold"),
                  width=18, height=2, bg="#e74c3c", fg="white", command=self.estop).pack(side="bottom", pady=30)

        self.root.after(200, self.update)
        self.root.protocol("WM_DELETE_WINDOW", lambda: [self.estop(), self.root.destroy()])

    def clamp(self):
        self.pos[0] = max(X_MIN, min(X_MAX, self.pos[0]))
        self.pos[1] = max(Y_MIN, min(Y_MAX, self.pos[1]))
        self.pos[2] = max(Z_MIN, min(Z_MAX, self.pos[2]))

    def gerak(self, axis, mm):
        if not self.connected:
            messagebox.showwarning("Peringatan", "Koneksikan robot dulu!")
            return
        d = mm / 1000.0
        if axis == "x": self.pos[0] += d
        elif axis == "y": self.pos[1] += d
        elif axis == "z": self.pos[2] += d
        self.clamp()
        self.kirim()

    def go_home(self):
        self.pos = [-0.14028, 0.38481, 0.18733]   # <<<< POSISI HOME KAMU
        self.kirim()

    def z_ke(self, z_mm):
        self.pos[2] = z_mm / 1000.0
        self.clamp()
        self.kirim()

    def kirim(self):
        if self.robot:
            target = self.pos + [Rx, Ry, Rz]
            try:
                self.robot.movel(target, 3, 6, 0, [], "", "", True, None)
            except:
                pass

    def update(self):
        x = round(self.pos[0]*1000, 1)
        y = round(self.pos[1]*1000, 1)
        z = round(self.pos[2]*1000, 1)
        self.pos_lbl.set(f"X: {x:6} mm | Y: {y:6} mm | Z: {z:6} mm")
        self.root.after(200, self.update)

    def toggle(self):
        if self.connected:
            self.disconnect()
        else:
            self.connect()

    def connect(self):
        try:
            self.robot = DucoCobot(IP, PORT)
            if self.robot.open() != 0: raise
            if self.robot.power_on(True) not in [0,4]: raise
            if self.robot.enable(True) not in [0,4]: raise
            self.connected = True
            self.status.config(text="TERKONEKSI!", fg="#2ecc71")
            self.btn_connect.config(text="PUTUSKAN KONEKSI", bg="#e74c3c")
            messagebox.showinfo("Sukses", "Robot siap panen cabe!")
        except:
            messagebox.showerror("Error", "Gagal konek ke robot!")

    def disconnect(self):
        if self.robot:
            try: self.robot.power_on(False); self.robot.close()
            except: pass
        self.connected = False
        self.status.config(text="Terputus", fg="orange")
        self.btn_connect.config(text="KONEKSI ROBOT", bg="#27ae60")

    def estop(self):
        if self.robot:
            try: self.robot.power_on(False)
            except: pass
        messagebox.showwarning("STOP", "Robot dimatikan darurat!")

if __name__ == "__main__":
    PanenCabe().root.mainloop()
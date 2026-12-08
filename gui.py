"""Tampilan Tkinter: gedung, kotak lift, kontrol, log."""
import time
import tkinter as tk
from tkinter import ttk

from config import NAMES
from simulation import Sim
from vision import Camera, hsl, png_base64

ROW = 68                          # tinggi satu lantai di gambar gedung (px)


class App:
    CV = 270  # elevator canvas size (px)

    def __init__(self, root, cfg):
        self.root = root
        self.cfg = cfg
        self.F = cfg["floors"]
        self.running = False
        self.speed = 1.0
        self.sim = Sim(cfg, self.log)
        # kamera di langit-langit tiap lift: jumlah orang berasal dari pengenalan gambar, bukan dari daftar penumpang
        self.camera = Camera(self.sim.W, self.sim.H, cfg["cell"], size=self.CV, fps=cfg.get("camera_fps", 15))
        self.sim.counter = self.camera.count
        self.photos = [None] * len(NAMES)
        root.title("Elevator simulation")
        root.configure(bg="#f4f6f9")
        self.build_ui()
        self.log("Ready. Press Run to start.", "sys")
        self.sync_buttons()
        self.last = time.perf_counter()
        self.tick()

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        F = self.F
        root = self.root
        left = tk.Frame(root, bg="#fff", bd=1, relief="solid", padx=10, pady=8)
        left.grid(row=0, column=0, sticky="n", padx=(12, 6), pady=12)
        tk.Label(left, text="BUILDING", bg="#fff", fg="#64748b", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.bw = 480
        self.bcanvas = tk.Canvas(left, width=self.bw, height=F * ROW + 2, bg="#fff", highlightthickness=0)
        self.bcanvas.pack(pady=6)
        tk.Label(left, text="Chip = person waiting: ▲5 = going up to floor 5.  "
                            "Blue underline = Elevator A, orange = Elevator B.",
                 bg="#fff", fg="#64748b", wraplength=self.bw, justify="left").pack(anchor="w")

        right = tk.Frame(root, bg="#f4f6f9")
        right.grid(row=0, column=1, sticky="n", padx=(6, 12), pady=12)

        # controls
        c = tk.Frame(right, bg="#fff", bd=1, relief="solid", padx=10, pady=8)
        c.pack(fill="x")
        self.run_btn = tk.Button(c, text="▶ Run", width=8, bg="#16a34a", fg="white", command=self.on_run)
        self.pause_btn = tk.Button(c, text="❚❚ Pause", width=8, bg="#f59e0b", fg="white", command=self.on_pause)
        self.reset_btn = tk.Button(c, text="↻ Reset", width=8, bg="#ef4444", fg="white", command=self.on_reset)
        for b in (self.run_btn, self.pause_btn, self.reset_btn):
            b.pack(side="left", padx=(0, 6))
        tk.Label(c, text="Speed", bg="#fff").pack(side="left", padx=(10, 2))
        self.speed_var = tk.StringVar(value="1x")
        sp = ttk.Combobox(c, textvariable=self.speed_var, values=["0.5x", "1x", "2x", "4x", "8x"], width=5, state="readonly")
        sp.pack(side="left")
        sp.bind("<<ComboboxSelected>>", lambda e: setattr(self, "speed", float(self.speed_var.get()[:-1])))
        tk.Label(c, text="Max fill %", bg="#fff").pack(side="left", padx=(12, 2))
        self.fill_var = tk.StringVar(value=str(round(self.sim.max_fill * 100)))
        fs = ttk.Spinbox(c, from_=10, to=100, increment=5, width=5, textvariable=self.fill_var, command=self.on_fill)
        fs.pack(side="left")
        fs.bind("<Return>", lambda e: self.on_fill())
        fs.bind("<FocusOut>", lambda e: self.on_fill())
        self.state_lbl = tk.Label(c, text="", bg="#fff", fg="#475569")
        self.state_lbl.pack(side="right")

        # manual add
        m = tk.Frame(right, bg="#fff", bd=1, relief="solid", padx=10, pady=8)
        m.pack(fill="x", pady=(10, 0))
        tk.Label(m, text="Add person", bg="#fff", font=("TkDefaultFont", 9, "bold")).pack(side="left", padx=(0, 8))
        floors = [f"Floor {f}" for f in range(1, F + 1)]
        self.m_from = tk.StringVar(value="Floor 1")
        self.m_to = tk.StringVar(value=f"Floor {F}")
        self.m_kind = tk.StringVar(value="random")
        self.m_count = tk.StringVar(value="1")
        tk.Label(m, text="From", bg="#fff").pack(side="left")
        ttk.Combobox(m, textvariable=self.m_from, values=floors, width=8, state="readonly").pack(side="left", padx=(2, 8))
        tk.Label(m, text="To", bg="#fff").pack(side="left")
        ttk.Combobox(m, textvariable=self.m_to, values=floors, width=8, state="readonly").pack(side="left", padx=(2, 8))
        tk.Label(m, text="Size", bg="#fff").pack(side="left")
        ttk.Combobox(m, textvariable=self.m_kind, values=["random", "child", "average", "large"], width=8,
                     state="readonly").pack(side="left", padx=(2, 8))
        tk.Label(m, text="Count", bg="#fff").pack(side="left")
        ttk.Spinbox(m, from_=1, to=10, width=4, textvariable=self.m_count).pack(side="left", padx=(2, 8))
        tk.Button(m, text="+ Add", command=self.on_add).pack(side="left")

        # elevators
        row = tk.Frame(right, bg="#f4f6f9")
        row.pack(fill="x", pady=10)
        self.ecv, self.ebadge, self.efill, self.emeta = [], [], [], []
        for i, n in enumerate(NAMES):
            card = tk.Frame(row, bg="#fff", bd=1, relief="solid", padx=10, pady=8)
            card.pack(side="left", padx=(0, 10))
            head = tk.Frame(card, bg="#fff")
            head.pack(fill="x")
            tk.Label(head, text=f"Elevator {n}", bg="#fff", font=("TkDefaultFont", 11, "bold")).pack(side="left")
            b = tk.Label(head, text="", bg="#fff", fg="#475569")
            b.pack(side="right")
            cv = tk.Canvas(card, width=self.CV, height=self.CV, bg="#fff", highlightthickness=2, highlightbackground="#334155")
            cv.pack(pady=6)
            bar = tk.Canvas(card, width=self.CV, height=16, bg="#fff", highlightthickness=0)
            bar.pack()
            meta = tk.Label(card, text="", bg="#fff", fg="#475569", justify="left", anchor="w", width=38, height=2)
            meta.pack(anchor="w")
            self.ecv.append(cv); self.ebadge.append(b); self.efill.append(bar); self.emeta.append(meta)

        # log
        lg = tk.Frame(right, bg="#fff", bd=1, relief="solid", padx=10, pady=8)
        lg.pack(fill="both")
        tk.Label(lg, text="LOG", bg="#fff", fg="#64748b", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        box = tk.Frame(lg)
        box.pack(fill="both")
        self.logbox = tk.Text(box, height=13, width=84, bg="#0f172a", fg="#cbd5e1", font=("Courier", 9),
                              wrap="word", state="disabled", bd=0)
        sb = tk.Scrollbar(box, command=self.logbox.yview)
        self.logbox.configure(yscrollcommand=sb.set)
        self.logbox.pack(side="left", fill="both")
        sb.pack(side="right", fill="y")
        for tag, col in {"call": "#f8fafc", "A": "#93c5fd", "B": "#fcd34d", "sys": "#86efac", "warn": "#fca5a5"}.items():
            self.logbox.tag_configure(tag, foreground=col)

    # ----------------------------------------------------------- callbacks
    def log(self, msg, tag=""):
        lb = self.logbox
        lb.configure(state="normal")
        lb.insert("end", msg + "\n", tag)
        lines = int(lb.index("end-1c").split(".")[0])
        if lines > 500:
            lb.delete("1.0", f"{lines - 500 + 1}.0")
        lb.see("end")
        lb.configure(state="disabled")

    def sync_buttons(self):
        self.run_btn.configure(state="disabled" if self.running else "normal")
        self.pause_btn.configure(state="normal" if self.running else "disabled")

    def on_run(self):
        if self.running:
            return
        self.running = True
        self.sim.log("Simulation started" if self.sim.t == 0 else "Resumed", "sys")
        self.sync_buttons()

    def on_pause(self):
        self.running = False
        self.sim.log("Paused", "sys")
        self.sync_buttons()

    def on_reset(self):
        self.running = False
        self.sim.reset()
        self.camera.reset()
        self.photos = [None] * len(NAMES)
        self.logbox.configure(state="normal")
        self.logbox.delete("1.0", "end")
        self.logbox.configure(state="disabled")
        self.sim.log("Simulation reset", "sys")
        self.sync_buttons()

    def on_fill(self):
        try:
            v = float(self.fill_var.get())
        except ValueError:
            v = self.sim.max_fill * 100
        v = min(100.0, max(10.0, v))
        if abs(v / 100 - self.sim.max_fill) > 1e-9:
            self.sim.max_fill = v / 100
            self.sim.log(f"Max fill set to {v:g}% of the elevator area", "sys")
        self.fill_var.set(f"{v:g}")

    def on_add(self):
        try:
            src = int(self.m_from.get().split()[-1])
            dest = int(self.m_to.get().split()[-1])
            count = min(10, max(1, int(self.m_count.get())))
        except ValueError:
            return
        self.sim.add_manual(src, dest, count, self.m_kind.get())

    # ------------------------------------------------------------- drawing
    def draw_building(self):
        cv, sim, F = self.bcanvas, self.sim, self.F
        cv.delete("all")
        shaft_x = [self.bw - 164, self.bw - 82]      # left x of the two shafts
        for f in range(F, 0, -1):
            y = (F - f) * ROW
            cv.create_line(0, y, self.bw, y, fill="#cbd5e1")
            cv.create_text(17, y + ROW / 2, text=str(f), font=("TkDefaultFont", 15, "bold"), fill="#475569")
            # waiting chips
            per_row, cw, ch = 9, 29, 16
            people = sim.waiting[f]
            shown = people[: per_row * 3 - 1] if len(people) > per_row * 3 else people
            for k, p in enumerate(shown):
                cx = 40 + (k % per_row) * (cw + 3)
                cy = y + 8 + (k // per_row) * (ch + 5)
                cv.create_rectangle(cx, cy, cx + cw, cy + ch, fill=hsl(p.hue, 0.7, 0.88), outline="")
                cv.create_rectangle(cx, cy + ch - 3, cx + cw, cy + ch, fill="#3b82f6" if p.assigned == 0 else "#f59e0b", outline="")
                cv.create_text(cx + cw / 2, cy + (ch - 3) / 2, text=f"{sim.arrow(p.dir)}{p.dest}", font=("TkDefaultFont", 8, "bold"))
            if len(people) > len(shown):
                cv.create_text(40 + (per_row - 1) * (cw + 3) + cw / 2, y + 8 + 2 * (ch + 5) + ch / 2,
                               text=f"+{len(people) - len(shown) + 1}", font=("TkDefaultFont", 8, "bold"), fill="#475569")
        cv.create_line(0, F * ROW, self.bw, F * ROW, fill="#cbd5e1")
        for i, e in enumerate(sim.el):
            x0 = shaft_x[i]
            cv.create_rectangle(x0, 0, x0 + 76, F * ROW, fill="#eef2f7", outline="#94a3b8", width=2)
            y = (F - e.pos) * ROW + 4
            outline = "#16a34a" if e.mode == "service" else "#2563eb" if e.mode == "moving" else "#475569"
            fill = "#fca5a5" if sim.is_full(e) else "#cfd5de"
            cv.create_rectangle(x0 + 8, y, x0 + 68, y + ROW - 8, fill=fill, outline=outline, width=3)
            cv.create_text(x0 + 38, y + 18, text=e.name, font=("TkDefaultFont", 13, "bold"))
            cv.create_text(x0 + 38, y + 38, text=f"{self.camera.count(e)} in {sim.arrow(e.dir)}", font=("TkDefaultFont", 9))

    def draw_elevator(self, i):
        sim, e = self.sim, self.sim.el[i]
        cv, size = self.ecv[i], self.CV
        shot, fresh = self.camera.capture(e, time.perf_counter())     # kamera: ambil gambar + hitung orang
        if fresh or self.photos[i] is None:
            self.photos[i] = tk.PhotoImage(data=png_base64(shot.img))
        cv.delete("all")
        cv.create_image(0, 0, image=self.photos[i], anchor="nw")
        for d in shot.detections:                                       # lingkaran hijau = orang yang terdeteksi
            cv.create_oval(d.x - d.r - 5, d.y - d.r - 5, d.x + d.r + 5, d.y + d.r + 5, outline="#16a34a", width=2)
        cv.create_rectangle(0, 0, 124, 20, fill="#0f172a", outline="")
        cv.create_text(6, 10, anchor="w", text=f"CAMERA: {self.camera.count(e)} people", fill="#86efac",
                       font=("TkDefaultFont", 9, "bold"))

        used = sim.fill_area(e) / sim.area
        bar = self.efill[i]
        bar.delete("all")
        bar.create_rectangle(0, 2, size, 14, fill="#e2e8f0", outline="")
        bar.create_rectangle(0, 2, min(1.0, used) * size, 14, fill="#ef4444" if sim.is_full(e) else "#22c55e", outline="")
        mx = sim.max_fill * size
        bar.create_line(mx, 0, mx, 16, fill="#111827", width=2)

        mode = f"moving {sim.arrow(e.dir)}" if e.mode == "moving" else "doors open" if e.mode == "service" else "idle"
        fl = str(e.floor) if abs(e.pos - e.floor) < 0.05 else f"{e.pos:.1f}"
        self.ebadge[i].configure(text=f"floor {fl} · {mode}")
        dests = ", ".join(str(p.dest) for p in e.passengers) or "-"
        self.emeta[i].configure(
            text=f"{self.camera.count(e)} people (camera) · {used * 100:.0f}% of area (max {sim.max_fill * 100:.0f}%)"
                 f"{' · FULL' if sim.is_full(e) else ''}\ndelivered: {e.delivered} · destinations: {dests}")

    def render(self):
        self.draw_building()
        for i in range(2):
            self.draw_elevator(i)
        sim = self.sim
        w = sum(len(a) for a in sim.waiting)
        riding = sum(self.camera.count(e) for e in sim.el)
        status = "running" if self.running else "paused" if sim.t > 0 else "stopped"
        self.state_lbl.configure(text=f"{status} · t={sim.t:.1f}s · waiting {w} · riding {riding} "
                                      f"· delivered {sum(e.delivered for e in sim.el)}")

    # ---------------------------------------------------------------- loop
    def tick(self):
        now = time.perf_counter()
        dt = min(now - self.last, 0.1)
        self.last = now
        if self.running:
            left = dt * self.speed
            while left > 1e-9:
                d = min(0.05, left)
                self.sim.step(d)
                left -= d
        self.sim.animate(dt)
        self.render()
        self.root.after(16, self.tick)
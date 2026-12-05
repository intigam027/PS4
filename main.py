"""
DualShock Pult Yoxlama — Masaüstü Uygulama (Python + Tkinter + Pygame)
PlayStation Klub üçün pult test etme saytının masaüstü versiyası.

Təltibat:
    pip install pygame
İşlətmə:
    python main.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pygame
import pygame.joystick
try:
    # SDL GameController API — DS4 düymələrini platformadan asılı olmayaraq
    # standart sıraya salır (Windows / Linux / macOS, USB / Bluetooth)
    from pygame._sdl2 import controller as sdl_controller
except Exception:
    sdl_controller = None
from datetime import datetime


class DualShockTester:
    def __init__(self, root):
        self.root = root
        self.root.title("DualShock Pult Yoxlama — PlayStation Klub")
        self.root.geometry("950x750")
        self.root.configure(bg="#0f172a")
        self.root.minsize(800, 600)

        # ---------- Pygame / Joystick ----------
        pygame.init()
        pygame.joystick.init()
        if sdl_controller is not None:
            try:
                sdl_controller.init()
            except Exception:
                pass
        self.joystick = None
        self.controller = None
        self.connected = False
        self.running = True

        # ---------- Konfiqurasiya ----------
        self.DEADZONE = 0.15
        self.TRIGGER_THRESHOLD = 0.15
        self.TEST_TIMEOUT_MS = 5000

        # ---------- State ----------
        self.state = {k: False for k in [
            'cross', 'circle', 'square', 'triangle',
            'l1', 'r1', 'share', 'options',
            'l3', 'r3', 'ps', 'touchpad',
            'l2', 'r2',
            'dpadUp', 'dpadDown', 'dpadLeft', 'dpadRight',
        ]}

        self.last_buttons = []
        self.last_axes = []
        self.last_hat = (0, 0)

        # Test modu
        self.test_mode = False
        self.test_index = 0
        self.test_started_at = 0

        self.TEST_SEQUENCE = [
            {'id': 'cross', 'name': '× Cross', 'btn': 0},
            {'id': 'circle', 'name': '○ Circle', 'btn': 1},
            {'id': 'square', 'name': '□ Square', 'btn': 2},
            {'id': 'triangle', 'name': '△ Triangle', 'btn': 3},
            {'id': 'l1', 'name': 'L1', 'btn': 4},
            {'id': 'r1', 'name': 'R1', 'btn': 5},
            {'id': 'l2', 'name': 'L2 Triqer', 'btn': 6, 'isTrigger': True},
            {'id': 'r2', 'name': 'R2 Triqer', 'btn': 7, 'isTrigger': True},
            {'id': 'l3', 'name': 'L3 (Sol Analog Bas)', 'btn': 10},
            {'id': 'r3', 'name': 'R3 (Sağ Analog Bas)', 'btn': 11},
            {'id': 'share', 'name': 'Share', 'btn': 8},
            {'id': 'options', 'name': 'Options', 'btn': 9},
            {'id': 'dpadUp', 'name': 'D-Pad Yuxarı', 'btn': 12},
            {'id': 'dpadDown', 'name': 'D-Pad Aşağı', 'btn': 13},
            {'id': 'dpadLeft', 'name': 'D-Pad Sola', 'btn': 14},
            {'id': 'dpadRight', 'name': 'D-Pad Sağa', 'btn': 15},
        ]

        self.results = {'working': [], 'problems': [], 'all': []}

        # ---------- Düymə xəritəsi / Kalibrasiya ----------
        self.DEFAULT_BTN_MAP = {
            0: 'cross', 1: 'circle', 2: 'square', 3: 'triangle',
            4: 'l1', 5: 'r1', 6: 'l2', 7: 'r2',
            8: 'share', 9: 'options', 10: 'l3', 11: 'r3',
            12: 'dpadUp', 13: 'dpadDown', 14: 'dpadLeft', 15: 'dpadRight',
            16: 'ps', 17: 'touchpad',
        }
        # active_map: {məntiqi düymə: indeks} — redaktor/kalibrasiya ilə dəyişdirilir
        self.active_map = {key: idx for idx, key in self.DEFAULT_BTN_MAP.items()}
        # Sizin pultunuzda müşahidə edilən sxem (Raw Data əsasında)
        self.ALTERNATIVE_MAP = {
            'cross': 0, 'circle': 1, 'square': 2, 'triangle': 16,
            'l1': 9, 'r1': 10, 'l2': 4, 'r2': 5,
            'l3': 7, 'r3': 8, 'share': 17, 'options': 6,
            'ps': 12, 'touchpad': 15,
            'dpadUp': 11, 'dpadDown': 3, 'dpadLeft': 13, 'dpadRight': 14,
        }
        self.map_combos = {}
        self.calibrating = False
        self.calibration_index = 0
        self.cal_held = False
        self.calibration_keys = [
            'cross', 'circle', 'square', 'triangle',
            'l1', 'r1', 'l2', 'r2', 'l3', 'r3',
            'share', 'options',
            'dpadUp', 'dpadDown', 'dpadLeft', 'dpadRight',
        ]
        self.CID_NAME = {
            'cross': 'cross', 'circle': 'circle', 'square': 'square', 'triangle': 'triangle',
            'l1': 'l1', 'r1': 'r1', 'l2': 'l2', 'r2': 'r2',
            'share': 'share', 'options': 'options', 'ps': 'ps', 'touchpad': 'touchpad',
            'l3': 'l3', 'r3': 'r3',
            'dpadUp': 'dpad_up', 'dpadDown': 'dpad_down',
            'dpadLeft': 'dpad_left', 'dpadRight': 'dpad_right',
        }

        # ---------- Qurulma ----------
        self.build_ui()
        # Əvvəlki yadda saxlanmış xəritə varsa, avtomatik yüklə
        try:
            import os
            if os.path.exists("mapping.json"):
                self.load_mapping()
        except Exception:
            pass
        self.poll_controller()

    # ==================== UI ====================
    def build_ui(self):
        # Container
        self.container = tk.Frame(self.root, bg="#0f172a")
        self.container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # Topbar
        topbar = tk.Frame(self.container, bg="#1e293b", height=50)
        topbar.pack(fill=tk.X, pady=(0, 10))
        topbar.pack_propagate(False)

        tk.Label(topbar, text="🎮 DualShock Pult Yoxlama", bg="#1e293b",
                 fg="#f1f5f9", font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT, padx=15, pady=10)

        self.status_frame = tk.Frame(topbar, bg="#1e293b")
        self.status_frame.pack(side=tk.RIGHT, padx=15)

        self.conn_dot = tk.Canvas(self.status_frame, width=12, height=12, bg="#1e293b",
                                  highlightthickness=0)
        self.conn_dot.pack(side=tk.LEFT, padx=(0, 6))
        self.conn_dot.create_oval(2, 2, 10, 10, fill="#64748b", outline="")

        self.conn_text = tk.Label(self.status_frame, text="Pult qoşulmayı gözləyir...",
                                  bg="#1e293b", fg="#94a3b8", font=("Segoe UI", 10))
        self.conn_text.pack(side=tk.LEFT)

        self.battery_label = tk.Label(self.status_frame, text="🔋 --%",
                                      bg="#1e293b", fg="#22c55e", font=("Segoe UI", 10, "bold"))
        self.battery_label.pack(side=tk.LEFT, padx=(15, 0))

        # ---------- Ana İçerik ----------
        self.notebook = ttk.Notebook(self.container)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Stil
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TNotebook', background="#0f172a", borderwidth=0)
        style.configure('TNotebook.Tab', background="#1e293b", foreground="#94a3b8",
                        padding=[12, 6], font=("Segoe UI", 10))
        style.map('TNotebook.Tab', background=[('selected', "#3b82f6")],
                  foreground=[('selected', "#ffffff")])

        # Sekme 1: Bağlantı
        self.tab_connect = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_connect, text="1. Bağlantı")
        self.build_connect_tab()

        # Sekme 2: Pult yoxlama (vizual)
        self.tab_controller = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_controller, text="2. Pult Yoxlama")
        self.build_controller_tab()

        # Sekme 3: Avtomatik Test
        self.tab_test = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_test, text="3. Avtomatik Test")
        self.build_test_tab()

        # Sekme 4: Vibration
        self.tab_vib = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_vib, text="4. Vibration")
        self.build_vibration_tab()

        # Sekme 5: Battery
        self.tab_bat = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_bat, text="5. Battery")
        self.build_battery_tab()

        # Sekme 6: Nəticələr
        self.tab_results = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_results, text="6. Nəticələr")
        self.build_results_tab()

        # Sekme 7: Düymə Xəritəsi
        self.tab_map = tk.Frame(self.notebook, bg="#1e293b")
        self.notebook.add(self.tab_map, text="7. Düymə Xəritəsi")
        self.build_map_tab()

        # ---------- Footer ----------
        footer = tk.Frame(self.container, bg="#0f172a")
        footer.pack(fill=tk.X, pady=(10, 0))
        tk.Button(footer, text="Yenidən Yoxla", command=self.reset_all,
                  bg="#3b82f6", fg="white", activebackground="#2563eb",
                  relief=tk.FLAT, padx=20, pady=6, cursor="hand2").pack(side=tk.LEFT)
        tk.Button(footer, text="Nəticəni Yadda Saxla (TXT)", command=self.export_results,
                  bg="#1e293b", fg="#f1f5f9", activebackground="#334155",
                  relief=tk.FLAT, padx=20, pady=6, cursor="hand2").pack(side=tk.LEFT, padx=10)

    # ---------- Sekme 1: Bağlantı ----------
    def build_connect_tab(self):
        frame = tk.Frame(self.tab_connect, bg="#1e293b")
        frame.place(relx=0.5, rely=0.4, anchor=tk.CENTER)

        tk.Label(frame, text="DualShock pultunuzu USB kablosu və ya Bluetooth ilə PC-ə qoşun,",
                 bg="#1e293b", fg="#f1f5f9", font=("Segoe UI", 12)).pack(pady=5)
        tk.Label(frame, text="sonra 'Pulta Bağlan' düyməsinə klikləyin.",
                 bg="#1e293b", fg="#f1f5f9", font=("Segoe UI", 12)).pack(pady=5)

        tk.Button(frame, text="Pulta Bağlan", command=self.connect_controller,
                  bg="#3b82f6", fg="white", activebackground="#2563eb",
                  relief=tk.FLAT, padx=30, pady=10, font=("Segoe UI", 11, "bold"),
                  cursor="hand2").pack(pady=20)

        self.hint = tk.Label(frame, text="Dəstəklənən brauzerlər / Python: pygame joystick API.\n"
                                         "Məhdudiyyət: PS (Home) düyməsi bazı sistemlərdə görünməyə bilər.",
                             bg="#1e293b", fg="#64748b", font=("Segoe UI", 9), justify=tk.CENTER)
        self.hint.pack()

    # ---------- Sekme 2: Pult Vizual ----------
    def build_controller_tab(self):
        # Üst bilgi
        info = tk.Frame(self.tab_controller, bg="#1e293b")
        info.pack(fill=tk.X, pady=(10, 0))
        tk.Label(info, text="Düyməyə basın → ekranda o düymənin üstündə 'basıldı' yazısı görünür.",
                 bg="#1e293b", fg="#94a3b8", font=("Segoe UI", 10)).pack()

        # Canvas (pult rəyi)
        self.canvas = tk.Canvas(self.tab_controller, bg="#1e293b", highlightthickness=0, width=640, height=480)
        self.canvas.pack(pady=15)

        self.draw_controller()

        # Analog ipuçları
        self.hint_frame = tk.Frame(self.tab_controller, bg="#0f172a", bd=1, relief=tk.SOLID, highlightbackground="#334155")
        self.hint_frame.pack(pady=10)
        self.dir_left_lbl = tk.Label(self.hint_frame, text="Sol Analog: —", bg="#0f172a",
                                     fg="#94a3b8", font=("Segoe UI", 10))
        self.dir_left_lbl.pack(side=tk.LEFT, padx=20, pady=8)
        self.dir_right_lbl = tk.Label(self.hint_frame, text="Sağ Analog: —", bg="#0f172a",
                                      fg="#94a3b8", font=("Segoe UI", 10))
        self.dir_right_lbl.pack(side=tk.LEFT, padx=20, pady=8)

        # Basılı düymə siyahısı
        self.pressed_lbl = tk.Label(self.tab_controller, text="", bg="#1e293b",
                                    fg="#3b82f8", font=("Segoe UI", 9))
        self.pressed_lbl.pack(pady=5)

        # Raw Data (diagnostika) — hansı indekslərin işlədiyini göstərir
        raw_frame = tk.Frame(self.tab_controller, bg="#0f172a", bd=1, relief=tk.SOLID)
        raw_frame.pack(pady=6, padx=20, fill=tk.X)
        tk.Label(raw_frame, text="🔧 Raw Data (DS4 Bluetooth diagnostika)", bg="#0f172a",
                 fg="#3b82f6", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, padx=10, pady=(6, 2))
        self.raw_btn_lbl = tk.Label(raw_frame, text="Düymələr: —", bg="#0f172a",
                                    fg="#f1f5f9", font=("Consolas", 10), anchor=tk.W)
        self.raw_btn_lbl.pack(fill=tk.X, padx=10)
        self.raw_axis_lbl = tk.Label(raw_frame, text="Axis: — | Hat: (0, 0)", bg="#0f172a",
                                     fg="#f1f5f9", font=("Consolas", 10), anchor=tk.W)
        self.raw_axis_lbl.pack(fill=tk.X, padx=10, pady=(2, 6))
        tk.Label(raw_frame, text="DS4 sxemi: 0=× 1=○ 2=□ 3=△ 4=L1 5=R1 6=L2 7=R2 8=Share 9=Options 10=L3 11=R3 12-15=D-pad 16=PS 17=Touchpad",
                 bg="#0f172a", fg="#64748b", font=("Consolas", 8), anchor=tk.W).pack(fill=tk.X, padx=10, pady=(0, 6))

    def draw_controller(self):
        c = self.canvas
        c.delete("all")

        # Dəyişəcək elementlər (idlər saxlanır)
        self.cid = {}

        # Body
        self.cid['body'] = c.create_rectangle(60, 40, 580, 440, fill="#2a2a2a", outline="#444", width=2)

        # Touchpad
        self.cid['touchpad_btn'] = c.create_rectangle(180, 100, 460, 170, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['touchpad_msg'] = c.create_text(320, 135, text="basıldı", fill="#ffffff", font=("Arial", 12, "bold"), state="hidden")
        c.create_text(320, 135, text="TOUCHPAD", fill="#fff", font=("Arial", 12))

        # Share / Options
        self.cid['share_btn'] = c.create_rectangle(200, 185, 240, 209, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['share_msg'] = c.create_text(220, 197, text="basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(220, 197, text="SHARE", fill="#fff", font=("Arial", 11))

        self.cid['options_btn'] = c.create_rectangle(400, 185, 440, 209, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['options_msg'] = c.create_text(420, 197, text="basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(420, 197, text="OPTIONS", fill="#fff", font=("Arial", 11))

        # PS
        self.cid['ps_btn'] = c.create_oval(300, 215, 340, 255, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['ps_msg'] = c.create_text(320, 240, text="basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(320, 235, text="PS", fill="#fff", font=("Arial", 10))

        # D-Pad
        self.cid['dpad_up_btn'] = c.create_rectangle(138, 212, 162, 260, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['dpad_up_msg'] = c.create_text(150, 200, text="yuxarı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(150, 236, text="▲", fill="#fff", font=("Arial", 12))

        self.cid['dpad_down_btn'] = c.create_rectangle(138, 260, 162, 308, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['dpad_down_msg'] = c.create_text(150, 320, text="aşağı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(150, 248, text="▼", fill="#fff", font=("Arial", 12))

        self.cid['dpad_left_btn'] = c.create_rectangle(102, 248, 150, 272, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['dpad_left_msg'] = c.create_text(90, 260, text="sola", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(126, 260, text="◀", fill="#fff", font=("Arial", 12))

        self.cid['dpad_right_btn'] = c.create_rectangle(150, 248, 198, 272, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['dpad_right_msg'] = c.create_text(210, 260, text="saga", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(174, 260, text="▶", fill="#fff", font=("Arial", 12))

        # Action Buttons
        self.cid['triangle_btn'] = c.create_oval(302, 212, 338, 248, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['triangle_msg'] = c.create_text(320, 200, text="△ basıldı", fill="#ffffff", font=("Arial", 11, "bold"), state="hidden")
        c.create_text(320, 230, text="△", fill="#fff", font=("Arial", 14, "bold"))

        self.cid['circle_btn'] = c.create_oval(342, 250, 378, 286, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['circle_msg'] = c.create_text(360, 242, text="○ basıldı", fill="#ffffff", font=("Arial", 11, "bold"), state="hidden")
        c.create_text(360, 268, text="○", fill="#fff", font=("Arial", 14, "bold"))

        self.cid['cross_btn'] = c.create_oval(302, 288, 338, 324, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['cross_msg'] = c.create_text(320, 336, text="× basıldı", fill="#ffffff", font=("Arial", 11, "bold"), state="hidden")
        c.create_text(320, 306, text="×", fill="#fff", font=("Arial", 14, "bold"))

        self.cid['square_btn'] = c.create_oval(262, 250, 298, 286, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['square_msg'] = c.create_text(280, 242, text="□ basıldı", fill="#ffffff", font=("Arial", 11, "bold"), state="hidden")
        c.create_text(280, 268, text="□", fill="#fff", font=("Arial", 14, "bold"))

        # L1/R1
        self.cid['l1_btn'] = c.create_rectangle(90, 85, 160, 107, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['l1_msg'] = c.create_text(125, 100, text="L1 basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(125, 96, text="L1", fill="#fff", font=("Arial", 11))

        self.cid['r1_btn'] = c.create_rectangle(480, 85, 550, 107, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['r1_msg'] = c.create_text(515, 100, text="R1 basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(515, 96, text="R1", fill="#fff", font=("Arial", 11))

        # L2/R2
        self.cid['l2_btn'] = c.create_rectangle(60, 145, 110, 175, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['l2_msg'] = c.create_text(85, 165, text="L2 basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(85, 140, text="L2", fill="#fff", font=("Arial", 11))

        self.cid['r2_btn'] = c.create_rectangle(530, 145, 580, 175, fill="#1a1a1a", outline="#666", width=1.5, tags="btn")
        self.cid['r2_msg'] = c.create_text(555, 165, text="R2 basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(555, 140, text="R2", fill="#fff", font=("Arial", 11))

        # Analoglar
        self.cid['stick_left_base'] = c.create_oval(158, 288, 242, 372, fill="#222", outline="#444", width=2)
        self.cid['stick_left_center'] = c.create_oval(174, 304, 226, 356, fill="#666", outline="#333", width=1.5)
        self.cid['stick_left_ind'] = c.create_oval(190, 320, 210, 340, fill="#3498db", outline="#2980b9", width=2)
        self.cid['stick_left_msg'] = c.create_text(200, 275, text="sol analog sürülür", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        self.cid['l3_msg'] = c.create_text(200, 400, text="L3 basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(200, 382, text="L3", fill="#bbb", font=("Arial", 12))
        self.cid['axis_left_txt'] = c.create_text(200, 370, text="X:0 Y:0", fill="#bbb", font=("Arial", 11))

        self.cid['stick_right_base'] = c.create_oval(398, 288, 482, 372, fill="#222", outline="#444", width=2)
        self.cid['stick_right_center'] = c.create_oval(414, 304, 466, 356, fill="#666", outline="#333", width=1.5)
        self.cid['stick_right_ind'] = c.create_oval(430, 320, 450, 340, fill="#3498db", outline="#2980b9", width=2)
        self.cid['stick_right_msg'] = c.create_text(440, 275, text="sağ analog sürülür", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        self.cid['r3_msg'] = c.create_text(440, 400, text="R3 basıldı", fill="#ffffff", font=("Arial", 10, "bold"), state="hidden")
        c.create_text(440, 382, text="R3", fill="#bbb", font=("Arial", 12))
        self.cid['axis_right_txt'] = c.create_text(440, 370, text="X:0 Y:0", fill="#bbb", font=("Arial", 11))

    # ---------- Sekme 3: Test ----------
    def build_test_tab(self):
        frame = tk.Frame(self.tab_test, bg="#1e293b")
        frame.place(relx=0.5, rely=0.3, anchor=tk.CENTER)

        tk.Label(frame, text="Aşağıdakı düymələri göstərilən sırayla basın.",
                 bg="#1e293b", fg="#f1f5f9", font=("Segoe UI", 12)).pack(pady=10)

        self.step_lbl = tk.Label(frame, text="—", bg="#0f172a", fg="#3b82f6",
                                 font=("Segoe UI", 14, "bold"), padx=20, pady=10, relief=tk.SOLID, highlightbackground="#334155")
        self.step_lbl.pack(pady=10)

        self.test_progress = ttk.Progressbar(frame, length=300, mode='determinate')
        self.test_progress.pack(pady=10)

        self.test_result_lbl = tk.Label(frame, text="", bg="#0f172a", fg="#22c55e",
                                        font=("Segoe UI", 11, "bold"), padx=15, pady=10, relief=tk.SOLID, highlightbackground="#334155")
        self.test_result_lbl.pack(pady=10)

        btn_frame = tk.Frame(frame, bg="#1e293b")
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="▶ Testi Başlat", command=self.start_test,
                  bg="#22c55e", fg="white", activebackground="#16a34a",
                  relief=tk.FLAT, padx=25, pady=8, font=("Segoe UI", 11, "bold"),
                  cursor="hand2").pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Bu elementi keç / sonra bax", command=self.skip_test,
                  bg="#1e293b", fg="#f1f5f9", activebackground="#334155",
                  relief=tk.FLAT, padx=20, pady=8, cursor="hand2").pack(side=tk.LEFT, padx=5)

        # Kalibrasiya paneli (düymə indeksləri fərqli olduqda)
        cal_frame = tk.Frame(frame, bg="#0f172a", bd=1, relief=tk.SOLID)
        cal_frame.pack(pady=12, fill=tk.X)
        tk.Label(cal_frame, text="🔧 Düymə Kalibrasiyası (indekslər fərqli olduqda)",
                 bg="#0f172a", fg="#f59e0b", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, padx=10, pady=(6, 2))
        self.cal_lbl = tk.Label(cal_frame, text="Kalibrasiya başlanmayıb.", bg="#0f172a",
                                fg="#f1f5f9", font=("Segoe UI", 10), anchor=tk.W)
        self.cal_lbl.pack(fill=tk.X, padx=10, pady=2)
        tk.Button(cal_frame, text="Kalibrasiyanı Başlat", command=self.start_calibration,
                  bg="#f59e0b", fg="white", activebackground="#d97706",
                  relief=tk.FLAT, padx=15, pady=5, cursor="hand2").pack(anchor=tk.W, padx=10, pady=(2, 8))
        tk.Button(cal_frame, text="Standart sxemə qayıt", command=self.reset_calibration,
                  bg="#1e293b", fg="#94a3b8", activebackground="#334155",
                  relief=tk.FLAT, padx=15, pady=5, cursor="hand2").pack(anchor=tk.W, padx=10, pady=(0, 8))

    # ---------- Sekme 4: Vibration ----------
    def build_vibration_tab(self):
        frame = tk.Frame(self.tab_vib, bg="#1e293b")
        frame.place(relx=0.5, rely=0.4, anchor=tk.CENTER)

        tk.Label(frame, text="Pult vibrationunu (tətkicini) yoxlayın:",
                 bg="#1e293b", fg="#f1f5f9", font=("Segoe UI", 12)).pack(pady=15)

        btn_frame = tk.Frame(frame, bg="#1e293b")
        btn_frame.pack()

        tk.Button(btn_frame, text="Qısa vibration (200ms)", command=self.vib_short,
                  bg="#3b82f6", fg="white", activebackground="#2563eb",
                  relief=tk.FLAT, padx=20, pady=8, cursor="hand2").pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Uzun vibration (800ms)", command=self.vib_long,
                  bg="#3b82f6", fg="white", activebackground="#2563eb",
                  relief=tk.FLAT, padx=20, pady=8, cursor="hand2").pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Dayandır", command=self.vib_stop,
                  bg="#ef4444", fg="white", activebackground="#dc2626",
                  relief=tk.FLAT, padx=20, pady=8, cursor="hand2").pack(side=tk.LEFT, padx=5)

        self.vib_status = tk.Label(frame, text="", bg="#1e293b", fg="#94a3b8",
                                   font=("Segoe UI", 10))
        self.vib_status.pack(pady=15)

    # ---------- Sekme 5: Battery ----------
    def build_battery_tab(self):
        frame = tk.Frame(self.tab_bat, bg="#1e293b")
        frame.place(relx=0.5, rely=0.4, anchor=tk.CENTER)

        tk.Label(frame, text="Brauzer / Python DS4 battery səviyyətini oxumayır.\n"
                             "Klub dəftəri üçün müvacib səviyyəni seçin:",
                 bg="#1e293b", fg="#f1f5f9", font=("Segoe UI", 11), justify=tk.CENTER).pack(pady=15)

        bat_frame = tk.Frame(frame, bg="#1e293b")
        bat_frame.pack()

        self.bat_buttons = []
        for val in ["100", "75", "50", "25", "10", "0"]:
            b = tk.Button(bat_frame, text=val + "%", command=lambda v=val: self.set_battery(v),
                          bg="#1e293b", fg="#f1f5f9", activebackground="#334155",
                          relief=tk.FLAT, padx=15, pady=6, cursor="hand2",
                          highlightbackground="#334155", highlightthickness=1)
            b.pack(side=tk.LEFT, padx=4)
            self.bat_buttons.append(b)

        self.bat_result = tk.Label(frame, text="", bg="#1e293b", fg="#22c55e",
                                   font=("Segoe UI", 10, "bold"))
        self.bat_result.pack(pady=15)

    # ---------- Sekme 6: Nəticələr ----------
    def build_results_tab(self):
        # Üst kənar
        top = tk.Frame(self.tab_results, bg="#1e293b")
        top.pack(fill=tk.X, pady=10)

        self.tab_btns = {}
        for name, txt in [('working', '✅ İşləyənlər'), ('problems', '❌ Problemlər'), ('all', '📋 Bütün Elementlər')]:
            b = tk.Button(top, text=txt, command=lambda n=name: self.show_result_tab(n),
                          bg="#1e293b", fg="#94a3b8", activebackground="#334155",
                          relief=tk.FLAT, padx=15, pady=6, cursor="hand2")
            b.pack(side=tk.LEFT, padx=5)
            self.tab_btns[name] = b

        # Style (bir dəfə)
        style = ttk.Style()
        style.configure("Treeview", background="#1e293b", fieldbackground="#1e293b",
                        foreground="#f1f5f9", rowheight=25)
        style.configure("Treeview.Heading", background="#334155", foreground="#94a3b8")

        self.tbl_frames = {}
        for name in ['working', 'problems', 'all']:
            fr = tk.Frame(self.tab_results, bg="#1e293b")
            fr.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
            fr.pack_forget()
            self.tbl_frames[name] = fr

            # Scrollable treeview — hər sekme üçün ayrı
            cols = ('element', 'status', 'note')
            tree = ttk.Treeview(fr, columns=cols, show='headings', height=12)
            tree.heading('element', text='Element')
            tree.heading('status', text='Status')
            tree.heading('note', text='Qeyd / Təsvir')
            tree.column('element', width=200)
            tree.column('status', width=120)
            tree.column('note', width=350)
            tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

            scroll = ttk.Scrollbar(fr, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscroll=scroll.set)
            scroll.pack(side=tk.RIGHT, fill=tk.Y)

            self.tbl_frames[name + '_tree'] = tree

        self.empty_lbl = tk.Label(self.tbl_frames['problems'], text="✅ Heç bir problem tapılmadı! Pult tam dövründə işləyir.",
                                  bg="#1e293b", fg="#22c55e", font=("Segoe UI", 11, "bold"))
        self.empty_lbl.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        self.show_result_tab('working')

    # ---------- Sekme 7: Düymə Xəritəsi ----------
    def build_map_tab(self):
        info = tk.Frame(self.tab_map, bg="#1e293b")
        info.pack(fill=tk.X, pady=(10, 4))
        tk.Label(info, text="🎯 Düymə Xəritəsi — hər düymənin hansı indeksdə olduğunu seçin.",
                 bg="#1e293b", fg="#f1f5f9", font=("Segoe UI", 11, "bold")).pack(anchor=tk.W)
        tk.Label(info, text="Raw Data panelində (Sekme 2) basdığınız düymənin indeksini görün, sonra aşağıda seçin.",
                 bg="#1e293b", fg="#94a3b8", font=("Segoe UI", 9)).pack(anchor=tk.W)

        preset_frame = tk.Frame(self.tab_map, bg="#1e293b")
        preset_frame.pack(fill=tk.X, pady=8)
        tk.Button(preset_frame, text="DS4 Standart", command=self.apply_standard_map,
                  bg="#3b82f6", fg="white", activebackground="#2563eb", relief=tk.FLAT,
                  padx=15, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(preset_frame, text="Alternativ (sizin pult)", command=self.apply_alternative_map,
                  bg="#f59e0b", fg="white", activebackground="#d97706", relief=tk.FLAT,
                  padx=15, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(preset_frame, text="Yadda saxla (mapping.json)", command=self.save_mapping,
                  bg="#22c55e", fg="white", activebackground="#16a34a", relief=tk.FLAT,
                  padx=15, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(preset_frame, text="Yüklə", command=self.load_mapping,
                  bg="#1e293b", fg="#f1f5f9", activebackground="#334155", relief=tk.FLAT,
                  padx=15, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=4)

        self.map_msg = tk.Label(self.tab_map, text="", bg="#1e293b", fg="#94a3b8",
                                font=("Segoe UI", 9))
        self.map_msg.pack(anchor=tk.W)

        # Grid
        grid = tk.Frame(self.tab_map, bg="#1e293b")
        grid.pack(fill=tk.BOTH, expand=True, pady=8)

        labels = {
            'cross': '× Cross', 'circle': '○ Circle', 'square': '□ Square', 'triangle': '△ Triangle',
            'l1': 'L1', 'r1': 'R1', 'l2': 'L2 Triqer', 'r2': 'R2 Triqer',
            'l3': 'L3 (sol analog bas)', 'r3': 'R3 (sağ analog bas)',
            'share': 'Share', 'options': 'Options', 'ps': 'PS (Home)', 'touchpad': 'Touchpad',
            'dpadUp': 'D-Pad Yuxarı', 'dpadDown': 'D-Pad Aşağı',
            'dpadLeft': 'D-Pad Sola', 'dpadRight': 'D-Pad Sağa',
        }
        values = ['—'] + [str(i) for i in range(24)]
        row, col = 0, 0
        for key, text in labels.items():
            cell = tk.Frame(grid, bg="#1e293b")
            cell.grid(row=row, column=col, padx=6, pady=4, sticky=tk.W)
            tk.Label(cell, text=text, bg="#1e293b", fg="#f1f5f9",
                     font=("Segoe UI", 9)).pack(side=tk.LEFT)
            combo = ttk.Combobox(cell, values=values, width=4, state="readonly")
            combo.pack(side=tk.LEFT, padx=(6, 0))
            combo.set(str(self.active_map.get(key, '—')) if self.active_map.get(key) is not None else '—')
            combo.bind('<<ComboboxSelected>>', lambda e, k=key: self.on_map_change(k))
            self.map_combos[key] = combo
            col += 1
            if col > 2:
                col = 0
                row += 1

    def refresh_map_combos(self):
        for key, combo in self.map_combos.items():
            val = self.active_map.get(key)
            combo.set(str(val) if val is not None else '—')

    def on_map_change(self, key):
        val = self.map_combos[key].get()
        self.active_map[key] = None if val == '—' else int(val)
        self.map_msg.config(text=f"{key} → {val} təyin edildi.", fg="#22c55e")

    def apply_standard_map(self):
        self.active_map = {key: idx for idx, key in self.DEFAULT_BTN_MAP.items()}
        self.refresh_map_combos()
        self.map_msg.config(text="Standart DS4 sxemi tətbiq edildi.", fg="#22c55e")

    def apply_alternative_map(self):
        self.active_map = dict(self.ALTERNATIVE_MAP)
        self.refresh_map_combos()
        self.map_msg.config(text="Alternativ sxem tətbiq edildi (sizin pultunuz üçün).", fg="#f59e0b")

    def save_mapping(self):
        import json
        path = "mapping.json"
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.active_map, f, ensure_ascii=False, indent=2)
        self.map_msg.config(text="✅ mapping.json faylına yadda saxlandı.", fg="#22c55e")

    def load_mapping(self):
        import json, os
        path = "mapping.json"
        if not os.path.exists(path):
            self.map_msg.config(text="❌ mapping.json tapılmadı.", fg="#ef4444")
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.active_map = {k: (None if v == '—' else int(v)) for k, v in data.items()}
            self.refresh_map_combos()
            self.map_msg.config(text="✅ mapping.json yükləndi.", fg="#22c55e")
        except Exception as e:
            self.map_msg.config(text=f"❌ Xəta: {e}", fg="#ef4444")

    # ==================== Controller Logic ====================
    def connect_controller(self):
        self._do_connect(show_message=True)

    def _do_connect(self, show_message=False):
        """Pultu qoşur. show_message=False olduqda avtomatik (sessiz) qoşulur."""
        count = pygame.joystick.get_count()
        if count == 0:
            if show_message:
                self.conn_text.config(text="Pult tapılmadı. Bluetooth ilə qoşduğunuzdan əmin olun.", fg="#ef4444")
                self.conn_dot.create_oval(2, 2, 10, 10, fill="#ef4444", outline="")
            return False

        ctrl = None
        try:
            if sdl_controller is not None and sdl_controller.is_controller(0):
                ctrl = sdl_controller.Controller(0)
                js = ctrl.as_joystick()
            else:
                js = pygame.joystick.Joystick(0)
                js.init()
        except Exception:
            return False

        self.controller = ctrl
        self.joystick = js
        self.connected = True
        mode = "standart sxem" if ctrl is not None else "raw rejim"
        self.conn_text.config(text=f"Pult qoşulub ({mode}): {js.get_name()}", fg="#22c55e")
        self.conn_dot.create_oval(2, 2, 10, 10, fill="#22c55e", outline="")
        if show_message:
            self.notebook.select(1)
        return True

    def poll_controller(self):
        if not self.running:
            return

        removed = False
        for ev in pygame.event.get((pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED)):
            if ev.type == pygame.JOYDEVICEREMOVED:
                removed = True
        pygame.event.pump()

        if self.joystick is not None and (removed or pygame.joystick.get_count() == 0):
            self._disconnect()

        if self.joystick is None:
            # Avtomatik qoşulma — DS4 Bluetooth qoşulduqda proqram özü algılayır
            self._do_connect(show_message=False)
            self.root.after(200, self.poll_controller)
            return

        if self.controller is not None:
            buttons, axes, hat = self._read_controller()
            self.process_inputs(buttons, axes, hat)
            self.root.after(30, self.poll_controller)
            return

        try:
            buttons = [self.joystick.get_button(i) for i in range(self.joystick.get_numbuttons())]
        except Exception:
            buttons = []

        try:
            axes = [self.joystick.get_axis(i) for i in range(self.joystick.get_numaxes())]
        except Exception:
            axes = []

        try:
            hats = [self.joystick.get_hat(i) for i in range(self.joystick.get_numhats())]
            hat = hats[0] if hats else (0, 0)
        except Exception:
            hat = (0, 0)

        self.process_inputs(buttons, axes, hat)
        self.root.after(30, self.poll_controller)

    # SDL GameController düymələri — W3C standart sırası ilə (DEFAULT_BTN_MAP)
    _SDL_BUTTON_ORDER = [
        'CONTROLLER_BUTTON_A', 'CONTROLLER_BUTTON_B', 'CONTROLLER_BUTTON_X', 'CONTROLLER_BUTTON_Y',
        'CONTROLLER_BUTTON_LEFTSHOULDER', 'CONTROLLER_BUTTON_RIGHTSHOULDER',
        None, None,  # 6/7 = L2/R2 — triqer axislərindən hesablanır
        'CONTROLLER_BUTTON_BACK', 'CONTROLLER_BUTTON_START',
        'CONTROLLER_BUTTON_LEFTSTICK', 'CONTROLLER_BUTTON_RIGHTSTICK',
        'CONTROLLER_BUTTON_DPAD_UP', 'CONTROLLER_BUTTON_DPAD_DOWN',
        'CONTROLLER_BUTTON_DPAD_LEFT', 'CONTROLLER_BUTTON_DPAD_RIGHT',
        'CONTROLLER_BUTTON_GUIDE',
        20,  # SDL_CONTROLLER_BUTTON_TOUCHPAD
    ]

    def _read_controller(self):
        """Controller-dən standart sıralı (buttons, axes, hat) qaytarır.
        axes: 0=LX 1=LY 2=RX 3=RY 4=L2 5=R2, hamısı -1..1 / 0..1 aralığında."""
        ctrl = self.controller

        def axis(name):
            try:
                return max(-1.0, min(1.0, ctrl.get_axis(getattr(pygame, name)) / 32767.0))
            except Exception:
                return 0.0

        axes = [axis('CONTROLLER_AXIS_LEFTX'), axis('CONTROLLER_AXIS_LEFTY'),
                axis('CONTROLLER_AXIS_RIGHTX'), axis('CONTROLLER_AXIS_RIGHTY'),
                axis('CONTROLLER_AXIS_TRIGGERLEFT'), axis('CONTROLLER_AXIS_TRIGGERRIGHT')]

        buttons = []
        for i, name in enumerate(self._SDL_BUTTON_ORDER):
            if i == 6:
                buttons.append(axes[4] > self.TRIGGER_THRESHOLD)
            elif i == 7:
                buttons.append(axes[5] > self.TRIGGER_THRESHOLD)
            else:
                code = name if isinstance(name, int) else getattr(pygame, name, None)
                try:
                    buttons.append(bool(ctrl.get_button(code)) if code is not None else False)
                except Exception:
                    buttons.append(False)
        return buttons, axes, (0, 0)

    def _disconnect(self):
        """Pult ayrıldıqda vəziyyəti sıfırlayır; poll_controller yenidən avtomatik qoşulacaq."""
        try:
            if self.controller is not None:
                self.controller.quit()
        except Exception:
            pass
        self.controller = None
        self.joystick = None
        self.connected = False
        self.calibrating = False
        self.conn_text.config(text="Pult ayrıldı. Yenidən qoşun.", fg="#ef4444")
        self.conn_dot.create_oval(2, 2, 10, 10, fill="#ef4444", outline="")
        self.clear_all_visuals()

    def process_inputs(self, buttons, axes, hat):
        # --- KALİBRASİYA REJİMİ ---
        if self.calibrating:
            any_pressed = [i for i, v in enumerate(buttons) if v]
            if any_pressed and not self.cal_held:
                key = self.calibration_keys[self.calibration_index]
                self.active_map[key] = any_pressed[0]
                self.calibration_index += 1
                self.cal_held = True
                if self.calibration_index >= len(self.calibration_keys):
                    self.calibrating = False
                    self.refresh_map_combos()
                    self.cal_lbl.config(text="✅ Kalibrasiya tamamlandı! İndi test edə bilərsiniz.", fg="#22c55e")
                else:
                    nxt = self.calibration_keys[self.calibration_index]
                    self.cal_lbl.config(text=f"{self.calibration_index + 1}/16  {nxt} düyməsini basın", fg="#f59e0b")
            elif not any_pressed:
                self.cal_held = False
            return

        # --- DÜYMƏLƏR (kalibrasiya və ya standart DS4 sxemi) ---
        btn_map = {idx: key for key, idx in self.active_map.items() if idx is not None}
        key_to_idx = dict(self.active_map)

        pressed_indices = []
        for i, key in btn_map.items():
            pressed = bool(buttons[i]) if i < len(buttons) else False
            if pressed != self.state.get(key, False):
                self.state[key] = pressed
                self.update_visual(key, pressed)
            if pressed:
                pressed_indices.append(i)

        # --- L2 / R2 (kalibrasiya indeksi + axis fallback) ---
        l2_idx = key_to_idx.get('l2', 6)
        r2_idx = key_to_idx.get('r2', 7)
        l2_btn = bool(buttons[l2_idx]) if l2_idx < len(buttons) else False
        l2_axis = (axes[4] if len(axes) > 4 else 0) > self.TRIGGER_THRESHOLD
        l2_pressed = l2_btn or l2_axis
        if l2_pressed != self.state['l2']:
            self.state['l2'] = l2_pressed
            self.update_visual('l2', l2_pressed)
            if l2_pressed and l2_idx not in pressed_indices:
                pressed_indices.append(l2_idx)

        r2_btn = bool(buttons[r2_idx]) if r2_idx < len(buttons) else False
        r2_axis = (axes[5] if len(axes) > 5 else 0) > self.TRIGGER_THRESHOLD
        r2_pressed = r2_btn or r2_axis
        if r2_pressed != self.state['r2']:
            self.state['r2'] = r2_pressed
            self.update_visual('r2', r2_pressed)
            if r2_pressed and r2_idx not in pressed_indices:
                pressed_indices.append(r2_idx)

        # Analoglar
        lx = axes[0] if len(axes) > 0 else 0
        ly = axes[1] if len(axes) > 1 else 0
        rx = axes[2] if len(axes) > 2 else 0
        ry = axes[3] if len(axes) > 3 else 0
        self.update_stick('left', lx, ly)
        self.update_stick('right', rx, ry)

        # --- D-pad: düymələr (kalibrasiya) və ya hat fallback ---
        dpad_idxs = [key_to_idx.get(k) for k in ['dpadUp', 'dpadDown', 'dpadLeft', 'dpadRight']]
        any_dpad_btn = any(
            idx is not None and idx < len(buttons) and bool(buttons[idx])
            for idx in dpad_idxs
        )
        if not any_dpad_btn and hat != (0, 0):
            hx, hy = hat
            # SDL standartı: yuxarı=(0,1), aşağı=(0,-1), sola=(-1,0), sağa=(1,0)
            hat_map = {
                'dpadUp': hy > 0,
                'dpadDown': hy < 0,
                'dpadLeft': hx < 0,
                'dpadRight': hx > 0,
            }
            for key, pressed in hat_map.items():
                if pressed != self.state.get(key, False):
                    self.state[key] = pressed
                    self.update_visual(key, pressed)
                idx = key_to_idx.get(key)
                if pressed and idx is not None and idx not in pressed_indices:
                    pressed_indices.append(idx)

        self.update_raw_data(buttons, axes, hat)
        self.update_pressed_list(pressed_indices)

        if self.test_mode:
            self.check_test_step(buttons, axes, hat)

    def update_visual(self, key, pressed):
        c = self.canvas
        name = self.CID_NAME.get(key, key)
        btn_id = self.cid.get(name + '_btn')
        msg_id = self.cid.get(name + '_msg')

        if btn_id:
            if pressed:
                c.itemconfig(btn_id, fill="#e74c3c")
            else:
                c.itemconfig(btn_id, fill="#1a1a1a")

        if msg_id:
            if pressed:
                c.itemconfig(msg_id, state="normal")
            else:
                c.itemconfig(msg_id, state="hidden")

    def update_stick(self, side, x, y):
        c = self.canvas
        ind = self.cid['stick_' + side + '_ind']
        center_txt = self.cid['axis_' + side + '_txt']
        hint_lbl = self.dir_left_lbl if side == 'left' else self.dir_right_lbl

        # Piksel hərəkəti (±26)
        px = x * 26
        py = y * 26

        if side == 'left':
            cx0, cy0 = 200, 330
        else:
            cx0, cy0 = 440, 330

        c.coords(ind, cx0 + px - 10, cy0 + py - 10, cx0 + px + 10, cy0 + py + 10)

        ax = x if abs(x) > self.DEADZONE else 0
        ay = y if abs(y) > self.DEADZONE else 0
        c.itemconfig(center_txt, text=f"X:{ax:.2f} Y:{ay:.2f}")

        if side == 'left':
            if x < -self.DEADZONE:
                hint_lbl.config(text="Sol Analog: sola sürülür")
            elif x > self.DEADZONE:
                hint_lbl.config(text="Sol Analog: saga sürülür")
            else:
                hint_lbl.config(text="Sol Analog: —")
        else:
            if x < -self.DEADZONE:
                hint_lbl.config(text="Sağ Analog: sola sürülür")
            elif x > self.DEADZONE:
                hint_lbl.config(text="Sağ Analog: saga sürülür")
            else:
                hint_lbl.config(text="Sağ Analog: —")

    def update_raw_data(self, buttons, axes, hat):
        if not hasattr(self, 'raw_btn_lbl'):
            return
        active = [str(i) for i, v in enumerate(buttons) if v]
        self.raw_btn_lbl.config(text=("Düymələr: " + ", ".join(active)) if active else "Düymələr: —")

        av = [f"{i}:{v:.2f}" for i, v in enumerate(axes) if abs(v) > self.DEADZONE]
        axis_text = ("Axis: " + ", ".join(av)) if av else "Axis: —"
        self.raw_axis_lbl.config(text=axis_text + f" | Hat: {hat}")

    def update_pressed_list(self, indices):
        if indices:
            self.pressed_lbl.config(text="Basılı düymələr: " + ", ".join(map(str, indices)))
        else:
            self.pressed_lbl.config(text="")

    def clear_all_visuals(self):
        c = self.canvas
        for key in self.state:
            self.state[key] = False
            name = self.CID_NAME.get(key, key)
            btn_id = self.cid.get(name + '_btn')
            msg_id = self.cid.get(name + '_msg')
            if btn_id:
                c.itemconfig(btn_id, fill="#1a1a1a")
            if msg_id:
                c.itemconfig(msg_id, state="hidden")

        c.coords(self.cid['stick_left_ind'], 190, 320, 210, 340)
        c.coords(self.cid['stick_right_ind'], 430, 320, 450, 340)
        c.itemconfig(self.cid['axis_left_txt'], text="X:0 Y:0")
        c.itemconfig(self.cid['axis_right_txt'], text="X:0 Y:0")
        self.dir_left_lbl.config(text="Sol Analog: —")
        self.dir_right_lbl.config(text="Sağ Analog: —")
        self.pressed_lbl.config(text="")

    # ==================== Test Modu ====================
    def check_test_step(self, buttons, axes, hat):
        if self.test_index >= len(self.TEST_SEQUENCE):
            self.finish_test()
            return

        step = self.TEST_SEQUENCE[self.test_index]
        # state artıq process_inputs tərəfindən düzgün hesablanıb
        # (kalibrasiya, axis və hat fallback daxil)
        pressed = self.state.get(step['id'], False)

        if pressed:
            self.results['working'].append({'name': step['name'], 'status': '✅ İşləyir', 'note': 'basıldı'})
            self.results['all'].append({'name': step['name'], 'status': '✅ İşləyir', 'value': 'basıldı'})
            self.test_index += 1
            self.test_started_at = datetime.now().timestamp() * 1000
            self.update_test_ui()
        elif (datetime.now().timestamp() * 1000) - self.test_started_at > self.TEST_TIMEOUT_MS:
            self.results['problems'].append({
                'name': step['name'],
                'type': 'Cavab vermir',
                'note': f"{step['name']} düyməsi {self.TEST_TIMEOUT_MS/1000} saniyə boyunca basılmayı yoxlayıb cavab verməyib."
            })
            self.results['all'].append({'name': step['name'], 'status': '❌ Problem', 'value': 'cavab verməyib'})
            self.test_index += 1
            self.test_started_at = datetime.now().timestamp() * 1000
            self.update_test_ui()

    def update_test_ui(self):
        if self.test_index >= len(self.TEST_SEQUENCE):
            self.finish_test()
            return

        step = self.TEST_SEQUENCE[self.test_index]
        self.step_lbl.config(text=step['name'])
        progress = (self.test_index / len(self.TEST_SEQUENCE)) * 100
        self.test_progress['value'] = progress
        self.test_result_lbl.config(text="")

    def start_calibration(self):
        if not self.joystick:
            messagebox.showwarning("Xəbərdarlıq", "Əvvəlcə pultu qoşun.")
            return
        self.calibrating = True
        self.calibration_index = 0
        self.cal_held = False
        self.cal_lbl.config(text="1/16  × Cross düyməsini basın", fg="#f59e0b")
        self.notebook.select(1)

    def reset_calibration(self):
        self.calibrating = False
        self.active_map = {key: idx for idx, key in self.DEFAULT_BTN_MAP.items()}
        self.refresh_map_combos()
        self.cal_lbl.config(text="Standart DS4 sxemi işlədilir.", fg="#22c55e")

    def start_test(self):
        self.test_mode = True
        self.test_index = 0
        self.test_started_at = datetime.now().timestamp() * 1000
        self.results = {'working': [], 'problems': [], 'all': []}
        self.update_test_ui()
        self.notebook.select(2)

    def skip_test(self):
        if self.test_index < len(self.TEST_SEQUENCE):
            step = self.TEST_SEQUENCE[self.test_index]
            self.results['problems'].append({
                'name': step['name'],
                'type': 'Keçilib',
                'note': 'Operator bu elementi yoxlamayı buraxdı.'
            })
            self.results['all'].append({'name': step['name'], 'status': '⚠️ Keçildi', 'value': '—'})
            self.test_index += 1
            self.test_started_at = datetime.now().timestamp() * 1000
            self.update_test_ui()

    def finish_test(self):
        self.test_mode = False
        self.test_progress['value'] = 100
        count = len(self.results['problems'])

        if count == 0:
            self.test_result_lbl.config(text="🎉 Bütün testlər uğurla keçdi! Heç bir problem tapılmadı.", fg="#22c55e")
        else:
            self.test_result_lbl.config(text=f"⚠️ Test bitdi. {count} elementdə problem tapıldı.", fg="#ef4444")

        self.render_results()
        self.notebook.select(5)

    # ==================== Nəticələr ====================
    def render_results(self):
        # Working
        tree = self.tbl_frames['working_tree']
        for i in tree.get_children():
            tree.delete(i)
        for item in self.results['working']:
            tree.insert('', tk.END, values=(item['name'], item['status'], item['note']))

        # Problems
        tree = self.tbl_frames['problems_tree']
        for i in tree.get_children():
            tree.delete(i)
        if self.results['problems']:
            self.empty_lbl.place_forget()
            for item in self.results['problems']:
                tree.insert('', tk.END, values=(item['name'], item['type'], item['note']))
        else:
            self.empty_lbl.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # All
        tree = self.tbl_frames['all_tree']
        for i in tree.get_children():
            tree.delete(i)
        for item in self.results['all']:
            tag = 'ok' if '✅' in item['status'] else 'problem'
            tree.insert('', tk.END, values=(item['name'], item['status'], item['value']), tags=(tag,))
        tree.tag_configure('ok', foreground="#22c55e")
        tree.tag_configure('problem', foreground="#ef4444")

    def show_result_tab(self, name):
        for n in ['working', 'problems', 'all']:
            self.tbl_frames[n].pack_forget()
            self.tab_btns[n].config(bg="#1e293b", fg="#94a3b8")
        self.tbl_frames[name].pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.tab_btns[name].config(bg="#3b82f6", fg="white")

    # ==================== Battery / Vibration ====================
    def set_battery(self, val):
        for b in self.bat_buttons:
            if b.cget('text') == val + "%":
                b.config(bg="#3b82f6")
            else:
                b.config(bg="#1e293b")

        self.battery_label.config(text=f"🔋 {val}%")
        if val == "0":
            self.battery_label.config(fg="#ef4444")
            self.bat_result.config(text="Baqrımalı critical səviyyədə — pulti sərf etmək məsləhət görülür.", fg="#ef4444")
        elif int(val) < 25:
            self.battery_label.config(fg="#f59e0b")
            self.bat_result.config(text="Baqrımalı azdur, şərdbinə salın.", fg="#f59e0b")
        else:
            self.battery_label.config(fg="#22c55e")
            self.bat_result.config(text="Baqrımalı səviyyəsi normal.", fg="#22c55e")

    def _stop_rumble_hw(self):
        """Pultun fiziki vibrationunu dərhal dayandırır."""
        if not self.joystick:
            return
        try:
            if hasattr(self.joystick, 'stop_rumble'):
                self.joystick.stop_rumble()
            elif hasattr(self.joystick, 'rumble'):
                self.joystick.rumble(0.0, 0.0, 1)
        except Exception:
            pass

    def vib_short(self):
        if not self.joystick:
            self.vib_status.config(text="Pult bağlı deyil.", fg="#ef4444")
            return
        try:
            if hasattr(self.joystick, 'rumble'):
                self._stop_rumble_hw()
                self.joystick.rumble(1.0, 1.0, 200)
                self.vib_status.config(text="Qısa vibration yapıldı (200ms).", fg="#22c55e")
            else:
                self.vib_status.config(text="Bu pult vibrationu dəstəkmir.", fg="#ef4444")
        except Exception as e:
            self.vib_status.config(text=f"Vibration xətası: {e}", fg="#ef4444")

    def vib_long(self):
        if not self.joystick:
            self.vib_status.config(text="Pult bağlı deyil.", fg="#ef4444")
            return
        try:
            if hasattr(self.joystick, 'rumble'):
                self._stop_rumble_hw()
                self.joystick.rumble(0.8, 1.0, 800)
                self.vib_status.config(text="Uzun vibration yapıldı (800ms).", fg="#22c55e")
            else:
                self.vib_status.config(text="Bu pult vibrationu dəstəkmir.", fg="#ef4444")
        except Exception as e:
            self.vib_status.config(text=f"Vibration xətası: {e}", fg="#ef4444")

    def vib_stop(self):
        self._stop_rumble_hw()
        self.vib_status.config(text="Vibration dayandırıldı.", fg="#94a3b8")

    # ==================== Export / Reset ====================
    def export_results(self):
        lines = []
        lines.append("=== DualShock Pult Yoxlama Nəticəsi ===")
        lines.append("Tarix: " + datetime.now().strftime("%d.%m.%Y %H:%M:%S"))
        lines.append("----------------------------------------")
        lines.append("✅ İşləyən Elementler:")
        if not self.results['working']:
            lines.append("  (yoxdur)")
        for i in self.results['working']:
            lines.append(f"  - {i['name']}: {i['note']}")
        lines.append("")
        lines.append("❌ Problemlər:")
        if not self.results['problems']:
            lines.append("  Heç bir problem tapılmadı.")
        else:
            for i in self.results['problems']:
                lines.append(f"  - {i['name']}: {i['type']} — {i['note']}")
        lines.append("")
        lines.append("📋 Bütün Elementler:")
        for i in self.results['all']:
            lines.append(f"  - {i['name']}: {i['status']} ({i['value']})")
        lines.append("")
        lines.append("🔋 Battery (manuel): " + self.battery_label.cget("text"))

        content = "\n".join(lines)
        file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                                 filetypes=[("Text files", "*.txt")],
                                                 initialfile=f"dualshock_yoxlama_{datetime.now().strftime('%Y%m%d')}.txt")
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            messagebox.showinfo("Uğurlu", "Nəticə fayla yadda saxlandı.")

    def reset_all(self):
        self.test_mode = False
        self.test_index = 0
        self.results = {'working': [], 'problems': [], 'all': []}
        self.clear_all_visuals()
        self.step_lbl.config(text="—")
        self.test_progress['value'] = 0
        self.test_result_lbl.config(text="")
        self.render_results()
        self.notebook.select(1)

    def on_close(self):
        self.running = False
        try:
            pygame.joystick.quit()
            pygame.quit()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = DualShockTester(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
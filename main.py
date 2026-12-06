"""
DualShock Pult Yoxlama — Masaüstü Proqram (Python + Tkinter + pygame-ce)
PlayStation Klub üçün DualShock 4 pultlarını yoxlamaq.

Quraşdırma:
    pip install -r requirements.txt
İşlətmə:
    python main.py
"""

import json
import math
import os
import time
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from tkinter import ttk, filedialog

import pygame
import pygame.joystick
try:
    # SDL GameController API — DS4 düymələrini platformadan asılı olmayaraq
    # standart sıraya salır (Windows / Linux / macOS, USB / Bluetooth)
    from pygame._sdl2 import controller as sdl_controller
except Exception:
    sdl_controller = None


MAPPING_PATH = "mapping.json"


# =====================================================================
#  Tema
# =====================================================================
class T:
    BG = "#0a0e17"
    SIDEBAR = "#0d1220"
    SURFACE = "#121827"
    SURFACE2 = "#1a2235"
    HOVER = "#161e30"
    BORDER = "#242f47"
    TEXT = "#e8ecf4"
    MUTED = "#8b95ab"
    DIM = "#56607a"
    ACCENT = "#6366f1"
    ACCENT_HI = "#818cf8"
    ACCENT2 = "#22d3ee"
    SUCCESS = "#22c55e"
    DANGER = "#ef4444"
    WARNING = "#f59e0b"
    PS_BLUE = "#2f6bff"
    TRIANGLE = "#34d399"
    CIRCLE = "#f87171"
    CROSS = "#60a5fa"
    SQUARE = "#f472b6"
    BODY = "#1b2232"
    BODY_EDGE = "#2c3650"
    RECESS = "#161c2a"
    KEY = "#0f1420"
    KEY_EDGE = "#34415e"


# =====================================================================
#  Köməkçi funksiyalar
# =====================================================================
def _rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v)))) for v in rgb)


def mix(a, b, t):
    """İki rəng arasında xətti keçid (t: 0..1)."""
    t = max(0.0, min(1.0, t))
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_back(t):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def linear(t):
    return t


def rounded_points(x0, y0, x1, y1, r):
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    return [x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0,
            x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1,
            x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1,
            x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0]


def round_rect(c, x0, y0, x1, y1, r, **kw):
    return c.create_polygon(rounded_points(x0, y0, x1, y1, r), smooth=True, **kw)


def gradient_round_rect(c, x0, y0, x1, y1, r, c1, c2, tags=()):
    """Üfüqi qradiyentli yuvarlaq düzbucaqlı (1px xətlərlə)."""
    w = int(x1 - x0)
    for i in range(w):
        if i < r:
            d = r - math.sqrt(max(0, r * r - (r - i) ** 2))
        elif i > w - r:
            j = w - i
            d = r - math.sqrt(max(0, r * r - (r - j) ** 2))
        else:
            d = 0
        c.create_line(x0 + i, y0 + d, x0 + i, y1 - d, fill=mix(c1, c2, i / max(1, w)), tags=tags)


_FONT_CACHE = {}
UI = {'family': 'TkDefaultFont', 'mono': 'TkFixedFont'}


def setup_fonts(root):
    fams = set(tkfont.families(root))
    for f in ("Segoe UI Variable Display", "Segoe UI", "Inter", "SF Pro Display",
              "Noto Sans", "Cantarell", "Ubuntu", "DejaVu Sans"):
        if f in fams:
            UI['family'] = f
            break
    for f in ("Cascadia Mono", "Consolas", "JetBrains Mono", "Fira Code",
              "DejaVu Sans Mono", "Noto Sans Mono", "Courier New"):
        if f in fams:
            UI['mono'] = f
            break


def fnt(size, weight='normal', mono=False):
    key = (size, weight, mono)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = tkfont.Font(family=UI['mono' if mono else 'family'], size=size, weight=weight)
    return _FONT_CACHE[key]


# =====================================================================
#  Animasiya mühərriki
# =====================================================================
class Animator:
    """Açarla idarə olunan tween-lər. Eyni açarla yeni tween köhnəsini ləğv edir."""

    def __init__(self, root):
        self.root = root
        self.jobs = {}

    def tween(self, key, duration, step, done=None, ease=ease_out_cubic):
        self.cancel(key)
        start = time.perf_counter()

        def run():
            t = 1.0 if duration <= 0 else min(1.0, (time.perf_counter() - start) / duration)
            try:
                step(ease(t))
            except tk.TclError:
                self.jobs.pop(key, None)
                return
            if t < 1.0:
                self.jobs[key] = self.root.after(16, run)
            else:
                self.jobs.pop(key, None)
                if done:
                    try:
                        done()
                    except tk.TclError:
                        pass

        run()

    def cancel(self, key):
        job = self.jobs.pop(key, None)
        if job:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass


ANIM = None


# =====================================================================
#  Modern vidjetlər
# =====================================================================
class ModernButton(tk.Canvas):
    VARIANTS = {
        # (əsas, hover, mətn, kənar)
        'primary': (T.ACCENT, T.ACCENT_HI, "#ffffff", None),
        'success': ("#16a34a", "#22c55e", "#ffffff", None),
        'danger': ("#dc2626", "#ef4444", "#ffffff", None),
        'warning': ("#d97706", "#f59e0b", "#ffffff", None),
        'ghost': (T.SURFACE2, "#212b42", T.TEXT, T.BORDER),
        'selected': ("#262b66", "#30368a", "#ffffff", T.ACCENT),
    }

    def __init__(self, parent, text, command=None, variant='primary', width=None,
                 height=40, font_size=10):
        self._font = fnt(font_size, 'bold')
        w = width or self._font.measure(text) + 40
        super().__init__(parent, width=w, height=height, bg=parent.cget('bg'),
                         highlightthickness=0, bd=0, cursor="hand2")
        self.command = command
        self.w, self.h = w, height
        self._p = 0.0
        self._inside = False
        self._pressed = False
        self.body = round_rect(self, 1, 1, w - 1, height - 1, 11, fill="", outline="", width=1)
        self.label = self.create_text(w / 2, height / 2, text=text, font=self._font)
        self.set_variant(variant)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_variant(self, variant):
        self.variant = variant
        self._base, self._hover, fg, self._edge = self.VARIANTS[variant]
        self.itemconfig(self.label, fill=fg)
        self._paint(self._p)

    def set_text(self, text):
        self.itemconfig(self.label, text=text)

    def _paint(self, p, flash=0.0):
        fill = mix(mix(self._base, self._hover, p), "#ffffff", flash)
        edge = mix(self._edge, T.ACCENT, p) if self._edge else fill
        self.itemconfig(self.body, fill=fill, outline=edge)

    def _animate_to(self, target):
        start = self._p

        def step(t):
            self._p = start + (target - start) * t
            self._paint(self._p)
        ANIM.tween(('btn', id(self)), 0.16, step)

    def _on_enter(self, _e):
        self._inside = True
        self._animate_to(1.0)

    def _on_leave(self, _e):
        self._inside = False
        self._animate_to(0.0)
        if self._pressed:
            self._pressed = False
            self.move('all', 0, -1)

    def _on_press(self, _e):
        self._pressed = True
        self.move('all', 0, 1)

    def _on_release(self, _e):
        if not self._pressed:
            return
        self._pressed = False
        self.move('all', 0, -1)
        ANIM.tween(('btnflash', id(self)), 0.3, lambda t: self._paint(self._p, 0.28 * (1 - t)))
        if self._inside and self.command:
            self.command()


class Pill(tk.Canvas):
    """Yuvarlaq status nişanı (nöqtə + mətn), nöqtə pulsasiya edə bilir."""

    def __init__(self, parent, text="", color=T.MUTED, height=34):
        super().__init__(parent, height=height, width=120, bg=parent.cget('bg'), highlightthickness=0)
        self.h = height
        self._font = fnt(10, 'bold')
        self.body = round_rect(self, 1, 1, 119, height - 1, height / 2 - 1, fill=T.SURFACE, outline=T.BORDER)
        self.ring = self.create_oval(0, 0, 0, 0, outline="", width=2)
        self.dot = self.create_oval(0, 0, 0, 0, fill=color, outline="")
        self.txt = self.create_text(0, height / 2, text=text, anchor="w", fill=T.TEXT, font=self._font)
        self.color = color
        self.pulse = False
        self.set(text, color)

    def set(self, text, color, pulse=False):
        w = 34 + self._font.measure(text) + 16
        self.config(width=w)
        self.coords(self.body, *rounded_points(1, 1, w - 1, self.h - 1, (self.h - 2) / 2))
        cy = self.h / 2
        self.coords(self.dot, 15, cy - 4, 23, cy + 4)
        self.coords(self.txt, 32, cy)
        self.itemconfig(self.txt, text=text)
        self.itemconfig(self.dot, fill=color)
        self.color = color
        self.pulse = pulse

    def animate(self, phase):
        cy = self.h / 2
        if self.pulse:
            p = (phase * 0.9) % 1.0
            r = 4 + 9 * p
            self.itemconfig(self.ring, outline=mix(self.color, T.SURFACE, p))
        else:
            s = (math.sin(phase * 3.0) + 1) / 2
            r = 6 + 1.5 * s
            self.itemconfig(self.ring, outline=mix(self.color, T.SURFACE, 0.55 + 0.3 * s))
        self.coords(self.ring, 19 - r, cy - r, 19 + r, cy + r)


class ProgressBar(tk.Canvas):
    def __init__(self, parent, width=420, height=10):
        super().__init__(parent, width=width, height=height, bg=parent.cget('bg'), highlightthickness=0)
        self.w, self.h = width, height
        self.shown = 0.0
        round_rect(self, 0, 0, width, height, height / 2, fill=T.SURFACE2, outline="")
        self.fill = round_rect(self, 0, 0, height, height, height / 2, fill=T.ACCENT, outline="", state="hidden")

    def set(self, value):
        start = self.shown
        target = max(0.0, min(100.0, float(value)))

        def step(t):
            self.shown = start + (target - start) * t
            self._draw()
        ANIM.tween(('pb', id(self)), 0.45, step)

    def _draw(self):
        if self.shown <= 0.2:
            self.itemconfig(self.fill, state="hidden")
            return
        w = max(self.h, self.w * self.shown / 100)
        self.coords(self.fill, *rounded_points(0, 0, w, self.h, self.h / 2))
        self.itemconfig(self.fill, state="normal", fill=mix(T.ACCENT, T.ACCENT2, self.shown / 100))


class NavBar(tk.Canvas):
    """Yan menyu — aktiv element arxasında sürüşən göstərici."""
    ROW = 48

    def __init__(self, parent, items, on_select, width=236):
        h = len(items) * self.ROW + 8
        super().__init__(parent, width=width, height=h, bg=T.SIDEBAR, highlightthickness=0)
        self.items = items
        self.on_select = on_select
        self.current = 0
        self.hover = -1
        self.sel_y = 4.0
        rh = self.ROW - 6
        self.hover_rect = round_rect(self, 14, 4, width - 14, 4 + rh, 11, fill=T.SIDEBAR, outline="")
        round_rect(self, 14, 4, width - 14, 4 + rh, 11, fill=T.SURFACE2, outline="", tags="sel")
        round_rect(self, 14, 4 + 11, 18, 4 + rh - 11, 2, fill=T.ACCENT, outline="", tags="sel")
        self.icons, self.labels = [], []
        for i, (icon, label) in enumerate(items):
            y = 4 + i * self.ROW + rh / 2
            self.icons.append(self.create_text(42, y, text=icon, fill=T.MUTED, font=fnt(12)))
            self.labels.append(self.create_text(66, y, text=label, anchor="w", fill=T.MUTED, font=fnt(10, 'bold')))
        self.config(cursor="hand2")
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda e: self._set_hover(-1))
        self.bind("<Button-1>", self._on_click)
        self._paint()

    def _index_at(self, y):
        i = int((y - 4) // self.ROW)
        return i if 0 <= i < len(self.items) else -1

    def _on_motion(self, e):
        self._set_hover(self._index_at(e.y))

    def _set_hover(self, i):
        if i == self.hover:
            return
        self.hover = i
        if i < 0 or i == self.current:
            self.itemconfig(self.hover_rect, fill=T.SIDEBAR)
            return
        y = 4 + i * self.ROW
        self.coords(self.hover_rect, *rounded_points(14, y, int(self.cget('width')) - 14, y + self.ROW - 6, 11))
        ANIM.tween(('navhover', id(self)), 0.15,
                   lambda t: self.itemconfig(self.hover_rect, fill=mix(T.SIDEBAR, T.HOVER, t)))

    def _on_click(self, e):
        i = self._index_at(e.y)
        if i >= 0:
            self.on_select(i)

    def select(self, i, animate=True):
        self.current = i
        self.itemconfig(self.hover_rect, fill=T.SIDEBAR)
        start, target = self.sel_y, 4.0 + i * self.ROW

        def step(t):
            ny = start + (target - start) * t
            self.move("sel", 0, ny - self.sel_y)
            self.sel_y = ny
        if animate:
            ANIM.tween(('nav', id(self)), 0.3, step, ease=ease_out_back)
        else:
            step(1.0)
        self._paint()

    def _paint(self):
        for i in range(len(self.items)):
            active = i == self.current
            self.itemconfig(self.icons[i], fill=T.ACCENT_HI if active else T.DIM)
            self.itemconfig(self.labels[i], fill=T.TEXT if active else T.MUTED)


class Toast:
    """Sağ-aşağı küncdə sürüşərək görünən bildiriş."""
    COLORS = {'info': T.ACCENT_HI, 'success': T.SUCCESS, 'error': T.DANGER, 'warning': T.WARNING}

    def __init__(self, root):
        self.root = root
        self.canvas = None
        self.hide_job = None

    def show(self, text, kind='info'):
        self._destroy()
        f = fnt(10, 'bold')
        w, h = f.measure(text) + 64, 48
        c = tk.Canvas(self.root, width=w, height=h, bg=T.BG, highlightthickness=0)
        round_rect(c, 1, 1, w - 1, h - 1, 14, fill=T.SURFACE2, outline=T.BORDER)
        col = self.COLORS.get(kind, T.ACCENT_HI)
        c.create_oval(18, h / 2 - 5, 28, h / 2 + 5, fill=col, outline="")
        c.create_text(40, h / 2, text=text, anchor="w", fill=T.TEXT, font=f)
        self.canvas = c
        start, end = h + 40, -24
        c.place(relx=1.0, rely=1.0, x=-24, y=start, anchor="se")
        tk.Misc.lift(c)  # Canvas.lift() elementləri qaldırır, vidjeti yox
        ANIM.tween('toast', 0.38, lambda t: c.place_configure(y=int(start + (end - start) * t)),
                   ease=ease_out_back)
        self.hide_job = self.root.after(2800, self._hide)

    def _hide(self):
        c = self.canvas
        if c is None:
            return
        h = int(c.cget('height'))
        ANIM.tween('toast', 0.3, lambda t: c.place_configure(y=int(-24 + (h + 64) * t)),
                   done=self._destroy)

    def _destroy(self):
        if self.hide_job:
            self.root.after_cancel(self.hide_job)
            self.hide_job = None
        ANIM.cancel('toast')
        if self.canvas is not None:
            self.canvas.destroy()
            self.canvas = None


def card(parent, **kw):
    """Kənarlı səth (kart) çərçivəsi."""
    return tk.Frame(parent, bg=T.SURFACE, highlightthickness=1,
                    highlightbackground=T.BORDER, highlightcolor=T.BORDER, **kw)


# =====================================================================
#  Proqram
# =====================================================================
class DualShockTester:
    PAGES = [
        ("◉", "Bağlantı", "Pultu USB kabeli və ya Bluetooth ilə qoşun"),
        ("✛", "Pult Yoxlama", "Düymələri basın, analoqları hərəkət etdirin — hər şey real vaxtda görünür"),
        ("▶", "Avtomatik Test", "16 addımlıq ardıcıl yoxlama"),
        ("≋", "Vibrasiya", "Pultun vibrasiya mühərriklərini yoxlayın"),
        ("▭", "Batareya", "Klub dəftəri üçün batareya səviyyəsini qeyd edin"),
        ("☰", "Nəticələr", "Testin xülasəsi və detallı cədvəl"),
        ("⊞", "Düymə Xəritəsi", "Fərqli pult sxemləri üçün düymə indekslərini təyin edin"),
    ]

    def __init__(self, root):
        global ANIM
        self.root = root
        self.root.title("DualShock Pult Yoxlama — PlayStation Klub")
        self.root.geometry("1240x840")
        self.root.minsize(1140, 800)
        self.root.configure(bg=T.BG)
        setup_fonts(root)
        ANIM = Animator(root)
        self.anim = ANIM
        self.toast = Toast(root)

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
        self.step_status = ['pending'] * len(self.TEST_SEQUENCE)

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

        # ---------- Animasiya vəziyyəti ----------
        self.stick_target = {'left': (0.0, 0.0), 'right': (0.0, 0.0)}
        self.stick_pos = {'left': (0.0, 0.0), 'right': (0.0, 0.0)}
        self.trigger_target = {'l2': 0.0, 'r2': 0.0}
        self.trigger_val = {'l2': 0.0, 'r2': 0.0}
        self.battery_value = None
        self.bat_level = 0.0
        self.phase = 0.0
        self._last_tick = time.perf_counter()
        self.current_page = None
        self._shake_off = 0.0

        # ---------- Qurulma ----------
        self.build_ui()
        if os.path.exists(MAPPING_PATH):
            self.load_mapping(silent=True)
        self.show_page(0, animate=False)
        self.poll_controller()
        self._tick()

    # ==================== UI: karkas ====================
    def build_ui(self):
        self._setup_ttk()

        # ---------- Yan menyu ----------
        sidebar = tk.Frame(self.root, bg=T.SIDEBAR, width=236)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        logo = tk.Canvas(sidebar, width=236, height=92, bg=T.SIDEBAR, highlightthickness=0)
        logo.pack(fill=tk.X)
        gradient_round_rect(logo, 22, 26, 66, 70, 12, T.ACCENT, T.ACCENT2)
        logo.create_text(44, 48, text="DS4", fill="#ffffff", font=fnt(11, 'bold'))
        logo.create_text(80, 40, text="DualShock", anchor="w", fill=T.TEXT, font=fnt(13, 'bold'))
        logo.create_text(80, 60, text="Pult Yoxlama", anchor="w", fill=T.MUTED, font=fnt(9))

        tk.Frame(sidebar, bg=T.BORDER, height=1).pack(fill=tk.X, padx=18, pady=(0, 12))
        tk.Label(sidebar, text="MENYU", bg=T.SIDEBAR, fg=T.DIM, font=fnt(8, 'bold')).pack(anchor="w", padx=26, pady=(0, 4))

        self.nav = NavBar(sidebar, [(p[0], p[1]) for p in self.PAGES], self.show_page)
        self.nav.pack(fill=tk.X)

        bottom = tk.Frame(sidebar, bg=T.SIDEBAR)
        bottom.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=20)
        ModernButton(bottom, "Nəticəni saxla (TXT)", self.export_results, 'primary', width=200).pack(pady=(0, 8))
        ModernButton(bottom, "Yenidən yoxla", self.reset_all, 'ghost', width=200).pack()
        tk.Label(bottom, text="PlayStation Klub", bg=T.SIDEBAR, fg=T.DIM, font=fnt(8)).pack(pady=(14, 0))

        tk.Frame(self.root, bg=T.BORDER, width=1).pack(side=tk.LEFT, fill=tk.Y)

        # ---------- Əsas sahə ----------
        main = tk.Frame(self.root, bg=T.BG)
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        header = tk.Frame(main, bg=T.BG, height=92)
        header.pack(fill=tk.X, padx=32)
        header.pack_propagate(False)
        titles = tk.Frame(header, bg=T.BG)
        titles.pack(side=tk.LEFT, pady=(22, 0), anchor="n")
        self.title_lbl = tk.Label(titles, text="", bg=T.BG, fg=T.TEXT, font=fnt(20, 'bold'))
        self.title_lbl.pack(anchor="w")
        self.subtitle_lbl = tk.Label(titles, text="", bg=T.BG, fg=T.MUTED, font=fnt(10))
        self.subtitle_lbl.pack(anchor="w")

        pills = tk.Frame(header, bg=T.BG)
        pills.pack(side=tk.RIGHT, pady=(28, 0), anchor="n")
        self.conn_pill = Pill(pills, "Pult gözlənilir...", T.WARNING)
        self.conn_pill.set("Pult gözlənilir...", T.WARNING, pulse=True)
        self.conn_pill.pack(side=tk.RIGHT)
        self.bat_pill = Pill(pills, "Batareya: --", T.DIM)
        self.bat_pill.pack(side=tk.RIGHT, padx=(0, 10))

        self.content = tk.Frame(main, bg=T.BG)
        self.content.pack(fill=tk.BOTH, expand=True, padx=32, pady=(4, 24))

        self.pages = []
        builders = [self.build_connect_page, self.build_controller_page, self.build_test_page,
                    self.build_vibration_page, self.build_battery_page, self.build_results_page,
                    self.build_map_page]
        for build in builders:
            page = tk.Frame(self.content, bg=T.BG)
            self.pages.append(page)
            build(page)

    def _setup_ttk(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Dark.Treeview", background=T.SURFACE, fieldbackground=T.SURFACE,
                        foreground=T.TEXT, rowheight=34, borderwidth=0, relief="flat", font=fnt(10))
        style.map("Dark.Treeview", background=[('selected', "#262b66")], foreground=[('selected', "#ffffff")])
        style.layout("Dark.Treeview", [('Treeview.treearea', {'sticky': 'nswe'})])
        style.configure("Dark.Treeview.Heading", background=T.SURFACE2, foreground=T.MUTED,
                        relief="flat", borderwidth=0, font=fnt(9, 'bold'), padding=(10, 8))
        style.map("Dark.Treeview.Heading", background=[('active', T.SURFACE2)])
        style.configure("Dark.Vertical.TScrollbar", troughcolor=T.SURFACE, background=T.SURFACE2,
                        bordercolor=T.SURFACE, arrowcolor=T.MUTED, lightcolor=T.SURFACE2,
                        darkcolor=T.SURFACE2, gripcount=0)
        style.map("Dark.Vertical.TScrollbar", background=[('active', T.BORDER)])
        style.configure("Dark.TCombobox", fieldbackground=T.SURFACE2, background=T.SURFACE2,
                        foreground=T.TEXT, arrowcolor=T.MUTED, bordercolor=T.BORDER,
                        lightcolor=T.SURFACE2, darkcolor=T.SURFACE2, padding=(8, 4))
        style.map("Dark.TCombobox",
                  fieldbackground=[('readonly', T.SURFACE2)],
                  foreground=[('readonly', T.TEXT)],
                  selectbackground=[('readonly', T.SURFACE2)],
                  selectforeground=[('readonly', T.TEXT)],
                  bordercolor=[('focus', T.ACCENT), ('hover', T.ACCENT)],
                  arrowcolor=[('hover', T.ACCENT_HI)])
        self.root.option_add('*TCombobox*Listbox.background', T.SURFACE2)
        self.root.option_add('*TCombobox*Listbox.foreground', T.TEXT)
        self.root.option_add('*TCombobox*Listbox.selectBackground', T.ACCENT)
        self.root.option_add('*TCombobox*Listbox.selectForeground', "#ffffff")
        self.root.option_add('*TCombobox*Listbox.font', fnt(10))

    def show_page(self, i, animate=True):
        if i == self.current_page:
            return
        if self.current_page is not None:
            self.pages[self.current_page].place_forget()
        page = self.pages[i]
        self.current_page = i
        self.nav.select(i, animate=animate)
        _, title, subtitle = self.PAGES[i]
        self.title_lbl.config(text=title)
        self.subtitle_lbl.config(text=subtitle)
        if not animate:
            page.place(x=0, y=0, relwidth=1, relheight=1)
            return
        page.place(x=48, y=0, relwidth=1, relheight=1)
        ANIM.tween('page', 0.32, lambda t: page.place_configure(x=int(48 * (1 - t))))
        ANIM.tween('title', 0.35, lambda t: (self.title_lbl.config(fg=mix(T.BG, T.TEXT, t)),
                                              self.subtitle_lbl.config(fg=mix(T.BG, T.MUTED, t))))

    # ==================== Səhifə 1: Bağlantı ====================
    def build_connect_page(self, page):
        box = card(page)
        box.place(relx=0.5, rely=0.46, anchor=tk.CENTER)
        inner = tk.Frame(box, bg=T.SURFACE)
        inner.pack(padx=56, pady=40)

        self.radar = tk.Canvas(inner, width=220, height=200, bg=T.SURFACE, highlightthickness=0)
        self.radar.pack()
        cx, cy = 110, 100
        self.radar_rings = [self.radar.create_oval(cx, cy, cx, cy, outline=T.ACCENT, width=2) for _ in range(3)]
        self.radar_core = self.radar.create_oval(cx - 34, cy - 34, cx + 34, cy + 34, fill=T.SURFACE2, outline=T.ACCENT, width=2)
        self.radar_icon = self.radar.create_text(cx, cy, text="DS4", fill=T.ACCENT_HI, font=fnt(13, 'bold'))
        self.radar_check = self.radar.create_line(cx - 14, cy, cx - 4, cy + 11, cx + 16, cy - 12,
                                                  fill="#ffffff", width=5, capstyle=tk.ROUND,
                                                  joinstyle=tk.ROUND, state="hidden")

        self.connect_title = tk.Label(inner, text="Pultu qoşun", bg=T.SURFACE, fg=T.TEXT, font=fnt(22, 'bold'))
        self.connect_title.pack(pady=(10, 2))
        self.connect_desc = tk.Label(inner, text="Proqram pultu avtomatik tapacaq.",
                                     bg=T.SURFACE, fg=T.MUTED, font=fnt(11))
        self.connect_desc.pack()

        steps = tk.Frame(inner, bg=T.SURFACE)
        steps.pack(pady=22, anchor="w")
        for n, txt in [("1", "Pultu USB kabeli və ya Bluetooth ilə kompüterə qoşun"),
                       ("2", "Bluetooth üçün: PS + Share düymələrini işıq yanıb-sönənə qədər basıb saxlayın"),
                       ("3", "Qoşulan kimi pult yoxlama ekranına keçin")]:
            row = tk.Frame(steps, bg=T.SURFACE)
            row.pack(anchor="w", pady=4)
            b = tk.Canvas(row, width=26, height=26, bg=T.SURFACE, highlightthickness=0)
            b.create_oval(1, 1, 25, 25, fill=T.SURFACE2, outline=T.BORDER)
            b.create_text(13, 13, text=n, fill=T.ACCENT_HI, font=fnt(9, 'bold'))
            b.pack(side=tk.LEFT)
            tk.Label(row, text=txt, bg=T.SURFACE, fg=T.TEXT, font=fnt(10)).pack(side=tk.LEFT, padx=10)

        btns = tk.Frame(inner, bg=T.SURFACE)
        btns.pack()
        ModernButton(btns, "Pulta Bağlan", self.connect_controller, 'primary', width=190, height=44,
                     font_size=11).pack(side=tk.LEFT, padx=6)
        ModernButton(btns, "Pult yoxlamasına keç  →", lambda: self.show_page(1), 'ghost',
                     height=44, font_size=11).pack(side=tk.LEFT, padx=6)

        tk.Label(inner, text="Qeyd: PS (Home) düyməsi bəzi sistemlərdə əməliyyat sistemi tərəfindən tutulduğu üçün görünməyə bilər.",
                 bg=T.SURFACE, fg=T.DIM, font=fnt(9)).pack(pady=(22, 0))

    # ==================== Səhifə 2: Pult vizual ====================
    def build_controller_page(self, page):
        top = tk.Frame(page, bg=T.BG)
        top.pack(fill=tk.X)
        self._build_controller_canvas(top)

        row = tk.Frame(page, bg=T.BG)
        row.pack(fill=tk.BOTH, expand=True, pady=(16, 0))
        for col in range(3):
            row.grid_columnconfigure(col, weight=1, uniform="info")

        c1 = card(row)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self._card_title(c1, "ANALOQLAR")
        self.dir_left_lbl = tk.Label(c1, text="Sol: mərkəzdə", bg=T.SURFACE, fg=T.TEXT, font=fnt(11), anchor="w")
        self.dir_left_lbl.pack(fill=tk.X, padx=16)
        self.dir_right_lbl = tk.Label(c1, text="Sağ: mərkəzdə", bg=T.SURFACE, fg=T.TEXT, font=fnt(11), anchor="w")
        self.dir_right_lbl.pack(fill=tk.X, padx=16, pady=(2, 14))

        c2 = card(row)
        c2.grid(row=0, column=1, sticky="nsew", padx=8)
        self._card_title(c2, "BASILI DÜYMƏLƏR")
        self.pressed_lbl = tk.Label(c2, text="—", bg=T.SURFACE, fg=T.ACCENT_HI, font=fnt(13, 'bold'),
                                    anchor="w", wraplength=260, justify=tk.LEFT)
        self.pressed_lbl.pack(fill=tk.X, padx=16, pady=(0, 14))

        c3 = card(row)
        c3.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        self._card_title(c3, "RAW DATA")
        self.raw_btn_lbl = tk.Label(c3, text="Düymələr: —", bg=T.SURFACE, fg=T.TEXT,
                                    font=fnt(9, mono=True), anchor="w")
        self.raw_btn_lbl.pack(fill=tk.X, padx=16)
        self.raw_axis_lbl = tk.Label(c3, text="Axis: — | Hat: (0, 0)", bg=T.SURFACE, fg=T.TEXT,
                                     font=fnt(9, mono=True), anchor="w", wraplength=300, justify=tk.LEFT)
        self.raw_axis_lbl.pack(fill=tk.X, padx=16, pady=(2, 0))
        tk.Label(c3, text="0-3 üz · 4/5 L1/R1 · 6/7 L2/R2\n8 Share · 9 Options · 10/11 L3/R3\n12-15 D-pad · 16 PS · 17 Touchpad",
                 bg=T.SURFACE, fg=T.DIM, font=fnt(8, mono=True), anchor="w", justify=tk.LEFT).pack(fill=tk.X, padx=16, pady=(6, 14))

    def _card_title(self, parent, text):
        tk.Label(parent, text=text, bg=T.SURFACE, fg=T.DIM, font=fnt(8, 'bold'),
                 anchor="w").pack(fill=tk.X, padx=16, pady=(14, 6))

    def _build_controller_canvas(self, parent):
        W, H = 760, 450
        CX = W / 2
        c = tk.Canvas(parent, width=W, height=H, bg=T.BG, highlightthickness=0)
        c.pack()
        self.canvas = c
        round_rect(c, 1, 1, W - 1, H - 1, 22, fill=T.SURFACE, outline=T.BORDER)
        for x in range(36, W - 20, 26):
            for y in range(36, H - 20, 26):
                c.create_oval(x, y, x + 2, y + 2, fill="#172036", outline="")

        # Pult gövdəsi (sol yarı, sonra güzgü)
        left = [(0, 100), (-90, 100), (-135, 86), (-190, 84), (-232, 100), (-254, 134),
                (-270, 190), (-280, 258), (-284, 330), (-276, 386), (-250, 416), (-212, 421),
                (-177, 399), (-147, 356), (-117, 329), (-70, 320), (0, 320)]
        pts = left + [(-dx, y) for dx, y in reversed(left[1:-1])]
        flat = []
        for dx, y in pts:
            flat += [CX + dx, y]
        shadow = []
        for dx, y in pts:
            shadow += [CX + dx, y + 12]
        c.create_polygon(shadow, smooth=True, splinesteps=24, fill="#0c111d", outline="")
        c.create_polygon(flat, smooth=True, splinesteps=24, fill=T.BODY, outline=T.BODY_EDGE, width=2)

        # İşıq paneli (lightbar)
        self.lightbar_glow = c.create_line(CX - 84, 95, CX + 84, 95, fill=T.BODY, width=10, capstyle=tk.ROUND)
        self.lightbar = c.create_line(CX - 80, 95, CX + 80, 95, fill=T.KEY_EDGE, width=4, capstyle=tk.ROUND)

        self.btn_items = {}

        def add_key(key, shape, base, active, glyphs=(), center=None, ring_r=None,
                    msg_pos=None, msg_text="basıldı", edge=None):
            item = {'shape': shape, 'base': base, 'active': active, 'glyphs': list(glyphs),
                    'center': center, 'ring_r': ring_r, 'edge': edge, 'p': 0.0,
                    'msg_color': active if active not in (T.KEY,) else T.ACCENT, 'msg_off': 0.0}
            if msg_pos:
                mx, my = msg_pos
                f = fnt(8, 'bold')
                mw = f.measure(msg_text) + 20
                tag = 'msg_' + key
                item['msg_tag'] = tag
                item['msg_pill'] = round_rect(c, mx - mw / 2, my - 10, mx + mw / 2, my + 10, 10,
                                              fill=T.SURFACE, outline="", state="hidden", tags=(tag,))
                item['msg_text'] = c.create_text(mx, my, text=msg_text, fill="#ffffff", font=f,
                                                 state="hidden", tags=(tag,))
            self.btn_items[key] = item

        # ---- L2 / R2 (analoq göstərici) ----
        self.gauges = {}
        for key, sx in (('l2', -1), ('r2', 1)):
            x0, x1 = CX + sx * 232, CX + sx * 155
            x0, x1 = min(x0, x1), max(x0, x1)
            shape = round_rect(c, x0, 16, x1, 58, 11, fill=T.KEY, outline=T.KEY_EDGE, width=2)
            fill = round_rect(c, x0 + 4, 54, x1 - 4, 54, 7, fill=T.ACCENT, outline="", state="hidden")
            lbl = c.create_text((x0 + x1) / 2, 37, text=key.upper(), fill=T.MUTED, font=fnt(10, 'bold'))
            self.gauges[key] = (fill, x0 + 4, x1 - 4, 20, 54)
            add_key(key, shape, T.KEY, T.KEY, [(lbl, 'fill', T.MUTED, "#ffffff")],
                    msg_pos=(CX + sx * 300, 37), edge=(T.KEY_EDGE, T.ACCENT2))
            self.btn_items[key]['msg_color'] = T.ACCENT

        # ---- L1 / R1 ----
        for key, sx in (('l1', -1), ('r1', 1)):
            x0, x1 = sorted((CX + sx * 236, CX + sx * 150))
            shape = round_rect(c, x0, 66, x1, 84, 8, fill=T.KEY, outline=T.KEY_EDGE, width=2)
            lbl = c.create_text((x0 + x1) / 2, 75, text=key.upper(), fill=T.MUTED, font=fnt(8, 'bold'))
            add_key(key, shape, T.KEY, T.ACCENT, [(lbl, 'fill', T.MUTED, "#ffffff")],
                    msg_pos=(CX + sx * 300, 75))

        # ---- Touchpad ----
        tp = round_rect(c, CX - 96, 108, CX + 96, 198, 14, fill=T.KEY, outline=T.KEY_EDGE, width=2)
        tpl = c.create_text(CX, 153, text="TOUCHPAD", fill=T.DIM, font=fnt(8, 'bold'))
        add_key('touchpad', tp, T.KEY, "#3b3fae", [(tpl, 'fill', T.DIM, "#ffffff")], msg_pos=(CX, 128))

        # ---- Share / Options ----
        for key, sx, text in (('share', -1, "SHARE"), ('options', 1, "OPTIONS")):
            x = CX + sx * 120
            shape = round_rect(c, x - 7, 112, x + 7, 140, 7, fill=T.KEY, outline=T.KEY_EDGE, width=2)
            lbl = c.create_text(x, 152, text=text, fill=T.DIM, font=fnt(7, 'bold'))
            add_key(key, shape, T.KEY, T.ACCENT, [(lbl, 'fill', T.DIM, T.ACCENT_HI)],
                    msg_pos=(x + sx * 4, 172))

        # ---- PS ----
        px, py = CX, 262
        ps = c.create_oval(px - 16, py - 16, px + 16, py + 16, fill=T.KEY, outline=T.KEY_EDGE, width=2)
        psl = c.create_text(px, py, text="PS", fill=T.MUTED, font=fnt(8, 'bold'))
        add_key('ps', ps, T.KEY, T.PS_BLUE, [(psl, 'fill', T.MUTED, "#ffffff")],
                center=(px, py), ring_r=16, msg_pos=(px, 292))

        # ---- D-pad ----
        dx, dy = CX - 186, 212
        c.create_oval(dx - 54, dy - 54, dx + 54, dy + 54, fill=T.RECESS, outline="")
        g, L, hw = 5, 32, 13
        arms = {
            'dpadUp': ((dx - hw, dy - g - L, dx + hw, dy - g), (dx, dy - g - L / 2), 'up', (dx, dy - 66), "yuxarı"),
            'dpadDown': ((dx - hw, dy + g, dx + hw, dy + g + L), (dx, dy + g + L / 2), 'down', (dx, dy + 66), "aşağı"),
            'dpadLeft': ((dx - g - L, dy - hw, dx - g, dy + hw), (dx - g - L / 2, dy), 'left', (dx - 84, dy), "sola"),
            'dpadRight': ((dx + g, dy - hw, dx + g + L, dy + hw), (dx + g + L / 2, dy), 'right', (dx + 84, dy), "sağa"),
        }
        for key, (rect, (ax, ay), d, mpos, word) in arms.items():
            shape = round_rect(c, *rect, 5, fill=T.KEY, outline=T.KEY_EDGE, width=2)
            s = 5
            tri = {'up': (ax, ay - s, ax - s, ay + s * 0.7, ax + s, ay + s * 0.7),
                   'down': (ax, ay + s, ax - s, ay - s * 0.7, ax + s, ay - s * 0.7),
                   'left': (ax - s, ay, ax + s * 0.7, ay - s, ax + s * 0.7, ay + s),
                   'right': (ax + s, ay, ax - s * 0.7, ay - s, ax - s * 0.7, ay + s)}[d]
            arrow = c.create_polygon(tri, fill=T.MUTED, outline="")
            add_key(key, shape, T.KEY, T.ACCENT, [(arrow, 'fill', T.MUTED, "#ffffff")],
                    msg_pos=mpos, msg_text=word)

        # ---- Üz düymələri ----
        fx, fy, off, r = CX + 186, 212, 38, 18
        c.create_oval(fx - 64, fy - 64, fx + 64, fy + 64, fill=T.RECESS, outline="")
        faces = {
            'triangle': ((fx, fy - off), T.TRIANGLE, (fx, fy - off - 32)),
            'circle': ((fx + off, fy), T.CIRCLE, (fx + off + 62, fy)),
            'cross': ((fx, fy + off), T.CROSS, (fx, fy + off + 32)),
            'square': ((fx - off, fy), T.SQUARE, (fx - off - 62, fy)),
        }
        for key, ((bx, by), col, mpos) in faces.items():
            shape = c.create_oval(bx - r, by - r, bx + r, by + r, fill=T.KEY, outline=T.KEY_EDGE, width=2)
            gl = []
            if key == 'triangle':
                gl.append((c.create_polygon(bx, by - 8, bx - 8, by + 6, bx + 8, by + 6,
                                            fill="", outline=col, width=2), 'outline'))
            elif key == 'circle':
                gl.append((c.create_oval(bx - 7, by - 7, bx + 7, by + 7, outline=col, width=2), 'outline'))
            elif key == 'cross':
                gl.append((c.create_line(bx - 6, by - 6, bx + 6, by + 6, fill=col, width=2.5), 'fill'))
                gl.append((c.create_line(bx - 6, by + 6, bx + 6, by - 6, fill=col, width=2.5), 'fill'))
            else:
                gl.append((c.create_rectangle(bx - 6, by - 6, bx + 6, by + 6, outline=col, width=2), 'outline'))
            add_key(key, shape, T.KEY, col, [(gid, attr, col, "#ffffff") for gid, attr in gl],
                    center=(bx, by), ring_r=r, msg_pos=mpos)

        # ---- Analoqlar ----
        self.stick_items = {}
        for side, sx, key in (('left', -1, 'l3'), ('right', 1, 'r3')):
            scx, scy = CX + sx * 96, 272
            c.create_oval(scx - 44, scy - 44, scx + 44, scy + 44, fill=T.RECESS, outline="")
            c.create_oval(scx - 40, scy - 40, scx + 40, scy + 40, fill="#121827", outline=T.KEY_EDGE, width=2)
            c.create_line(scx - 30, scy, scx + 30, scy, fill="#1d2539")
            c.create_line(scx, scy - 30, scx, scy + 30, fill="#1d2539")
            arc = c.create_arc(scx - 40, scy - 40, scx + 40, scy + 40, start=0, extent=60,
                               style=tk.ARC, outline=T.ACCENT2, width=3, state="hidden")
            trail = c.create_line(scx, scy, scx, scy, fill=T.KEY_EDGE, width=3, capstyle=tk.ROUND)
            knob = c.create_oval(scx - 22, scy - 22, scx + 22, scy + 22, fill="#273049", outline="#3b4763", width=2)
            inner = c.create_oval(scx - 13, scy - 13, scx + 13, scy + 13, fill="#1f2638", outline="")
            txt = c.create_text(scx, 352, text="X +0.00   Y +0.00", fill=T.MUTED, font=fnt(9, mono=True))
            c.create_text(scx, 372, text="Sol analoq" if side == 'left' else "Sağ analoq",
                          fill=T.DIM, font=fnt(8, 'bold'))
            self.stick_items[side] = {'c': (scx, scy), 'knob': knob, 'inner': inner, 'arc': arc,
                                      'trail': trail, 'txt': txt, 'drawn': None}
            add_key(key, knob, "#273049", T.ACCENT, [(inner, 'fill', "#1f2638", "#4f52d6")],
                    msg_pos=(scx + sx * 4, scy - 60), msg_text=f"{key.upper()} basıldı")

    # ==================== Səhifə 3: Test ====================
    def build_test_page(self, page):
        main = card(page)
        main.pack(fill=tk.X)

        top = tk.Frame(main, bg=T.SURFACE)
        top.pack(fill=tk.X, padx=28, pady=(26, 10))

        self.ring_c = tk.Canvas(top, width=170, height=170, bg=T.SURFACE, highlightthickness=0)
        self.ring_c.pack(side=tk.LEFT)
        self.ring_c.create_oval(14, 14, 156, 156, outline=T.SURFACE2, width=10)
        self.ring_arc = self.ring_c.create_arc(14, 14, 156, 156, start=90, extent=0, style=tk.ARC,
                                               outline=T.ACCENT, width=10)
        self.ring_txt = self.ring_c.create_text(85, 78, text="—", fill=T.TEXT, font=fnt(24, 'bold'))
        self.ring_sub = self.ring_c.create_text(85, 108, text="saniyə", fill=T.MUTED, font=fnt(9))

        info = tk.Frame(top, bg=T.SURFACE)
        info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(28, 0))
        self.step_counter = tk.Label(info, text="HAZIRKI ADDIM", bg=T.SURFACE, fg=T.DIM, font=fnt(9, 'bold'))
        self.step_counter.pack(anchor="w", pady=(18, 0))
        self.step_lbl = tk.Label(info, text="Test başlamayıb", bg=T.SURFACE, fg=T.TEXT, font=fnt(28, 'bold'))
        self.step_lbl.pack(anchor="w")
        self.step_hint = tk.Label(info, text="Başlamaq üçün \"Testi başlat\" düyməsinə klikləyin.",
                                  bg=T.SURFACE, fg=T.MUTED, font=fnt(11))
        self.step_hint.pack(anchor="w", pady=(2, 14))
        btns = tk.Frame(info, bg=T.SURFACE)
        btns.pack(anchor="w")
        self.start_btn = ModernButton(btns, "▶  Testi başlat", self.start_test, 'success', height=42, font_size=11)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        ModernButton(btns, "Bu elementi keç", self.skip_test, 'ghost', height=42, font_size=11).pack(side=tk.LEFT)

        # Addım nöqtələri
        n = len(self.TEST_SEQUENCE)
        self.dots_c = tk.Canvas(main, width=n * 46 + 10, height=44, bg=T.SURFACE, highlightthickness=0)
        self.dots_c.pack(padx=28, pady=(8, 0))
        self.dots_c.create_line(28, 20, 28 + (n - 1) * 46, 20, fill=T.SURFACE2, width=3)
        self.dot_ids = []
        for i in range(n):
            x = 28 + i * 46
            self.dot_ids.append(self.dots_c.create_oval(x - 9, 11, x + 9, 29, fill=T.SURFACE2, outline=T.BORDER, width=2))
        self.dot_ring = self.dots_c.create_oval(0, 0, 0, 0, outline="", width=2)

        self.test_progress = ProgressBar(main, width=n * 46 - 26, height=8)
        self.test_progress.pack(pady=(10, 6))

        self.test_result_lbl = tk.Label(main, text="", bg=T.SURFACE, fg=T.SUCCESS, font=fnt(12, 'bold'))
        self.test_result_lbl.pack(pady=(4, 20))

        # Kalibrasiya
        cal = card(page)
        cal.pack(fill=tk.X, pady=(16, 0))
        self._card_title(cal, "DÜYMƏ KALİBRASİYASI")
        tk.Label(cal, text="Düymə indeksləri fərqli olduqda: kalibrasiyanı başladın və ekrandakı düymələri ardıcıl basın.",
                 bg=T.SURFACE, fg=T.MUTED, font=fnt(10), anchor="w").pack(fill=tk.X, padx=16)
        self.cal_lbl = tk.Label(cal, text="Kalibrasiya başlanmayıb.", bg=T.SURFACE,
                                fg=T.TEXT, font=fnt(11, 'bold'), anchor="w")
        self.cal_lbl.pack(fill=tk.X, padx=16, pady=(8, 8))
        cb = tk.Frame(cal, bg=T.SURFACE)
        cb.pack(anchor="w", padx=16, pady=(0, 16))
        ModernButton(cb, "Kalibrasiyanı başlat", self.start_calibration, 'warning').pack(side=tk.LEFT, padx=(0, 10))
        ModernButton(cb, "Standart sxemə qayıt", self.reset_calibration, 'ghost').pack(side=tk.LEFT)

    # ==================== Səhifə 4: Vibrasiya ====================
    def build_vibration_page(self, page):
        box = card(page)
        box.place(relx=0.5, rely=0.42, anchor=tk.CENTER)
        inner = tk.Frame(box, bg=T.SURFACE)
        inner.pack(padx=60, pady=36)

        self.mini_c = tk.Canvas(inner, width=460, height=230, bg=T.SURFACE, highlightthickness=0)
        self.mini_c.pack()
        cx, cy, s = 230, 110, 0.5
        left = [(0, -60), (-90, -60), (-135, -74), (-190, -76), (-232, -60), (-254, -26),
                (-270, 30), (-280, 98), (-284, 170), (-276, 226), (-250, 256), (-212, 261),
                (-177, 239), (-147, 196), (-117, 169), (-70, 160), (0, 160)]
        pts = left + [(-dx, y) for dx, y in reversed(left[1:-1])]
        flat = []
        for dx, y in pts:
            flat += [cx + dx * s, cy - 40 + y * s]
        self.mini_c.create_polygon(flat, smooth=True, fill=T.BODY, outline=T.BODY_EDGE, width=2, tags="mini")
        for sx in (-1, 1):
            self.mini_c.create_oval(cx + sx * 93 - 16, cy - 16, cx + sx * 93 + 16, cy + 16,
                                    fill=T.RECESS, outline=T.KEY_EDGE, width=2, tags="mini")
            self.mini_c.create_oval(cx + sx * 48 - 12, cy + 22 - 12, cx + sx * 48 + 12, cy + 22 + 12,
                                    fill="#273049", outline="#3b4763", width=2, tags="mini")
        self.mini_c.create_line(cx - 40, cy - 72, cx + 40, cy - 72, fill=T.ACCENT, width=3,
                                capstyle=tk.ROUND, tags="mini")
        self.waves = []
        for i, r in enumerate((24, 40, 56)):
            for sx, start in ((-1, 150), (1, -30)):
                x = cx + sx * 160
                self.waves.append(self.mini_c.create_arc(x - r, cy - r, x + r, cy + r, start=start, extent=60,
                                                         style=tk.ARC, outline=T.BORDER, width=3))

        tk.Label(inner, text="Pultun vibrasiyasını yoxlayın", bg=T.SURFACE, fg=T.TEXT,
                 font=fnt(16, 'bold')).pack(pady=(14, 2))
        tk.Label(inner, text="Düyməni basın və pultun titrədiyini əlinizlə hiss edin.",
                 bg=T.SURFACE, fg=T.MUTED, font=fnt(10)).pack()

        btns = tk.Frame(inner, bg=T.SURFACE)
        btns.pack(pady=(20, 0))
        ModernButton(btns, "Qısa (200ms)", self.vib_short, 'primary', height=42).pack(side=tk.LEFT, padx=5)
        ModernButton(btns, "Uzun (800ms)", self.vib_long, 'primary', height=42).pack(side=tk.LEFT, padx=5)
        ModernButton(btns, "Dayandır", self.vib_stop, 'danger', height=42).pack(side=tk.LEFT, padx=5)

        self.vib_status = tk.Label(inner, text="", bg=T.SURFACE, fg=T.MUTED, font=fnt(10))
        self.vib_status.pack(pady=(16, 0))

    # ==================== Səhifə 5: Batareya ====================
    def build_battery_page(self, page):
        box = card(page)
        box.place(relx=0.5, rely=0.42, anchor=tk.CENTER)
        inner = tk.Frame(box, bg=T.SURFACE)
        inner.pack(padx=60, pady=36)

        self.bat_c = tk.Canvas(inner, width=340, height=160, bg=T.SURFACE, highlightthickness=0)
        self.bat_c.pack()
        round_rect(self.bat_c, 20, 20, 300, 140, 22, fill=T.SURFACE2, outline=T.BORDER, width=3)
        round_rect(self.bat_c, 304, 58, 320, 102, 6, fill=T.BORDER, outline="")
        self.bat_fill = round_rect(self.bat_c, 30, 30, 40, 130, 14, fill=T.SUCCESS, outline="", state="hidden")
        self.bat_txt = self.bat_c.create_text(160, 80, text="--%", fill=T.TEXT, font=fnt(30, 'bold'))

        tk.Label(inner, text="Batareya səviyyəsini seçin", bg=T.SURFACE, fg=T.TEXT,
                 font=fnt(16, 'bold')).pack(pady=(16, 2))
        tk.Label(inner, text="pygame DS4 batareyasını oxuya bilmir — klub dəftəri üçün əl ilə qeyd edin.",
                 bg=T.SURFACE, fg=T.MUTED, font=fnt(10)).pack()

        chips = tk.Frame(inner, bg=T.SURFACE)
        chips.pack(pady=(20, 0))
        self.bat_buttons = {}
        for val in ["100", "75", "50", "25", "10", "0"]:
            b = ModernButton(chips, val + "%", lambda v=val: self.set_battery(v), 'ghost', width=74, height=40)
            b.pack(side=tk.LEFT, padx=4)
            self.bat_buttons[val] = b

        self.bat_result = tk.Label(inner, text="", bg=T.SURFACE, fg=T.SUCCESS, font=fnt(11, 'bold'))
        self.bat_result.pack(pady=(16, 0))

    # ==================== Səhifə 6: Nəticələr ====================
    def build_results_page(self, page):
        stats = tk.Frame(page, bg=T.BG)
        stats.pack(fill=tk.X)
        self.stat_cards = {}
        for i, (key, label, col) in enumerate([('working', "İŞLƏYƏN", T.SUCCESS),
                                               ('problems', "PROBLEM", T.DANGER),
                                               ('all', "ÜMUMİ YOXLANAN", T.ACCENT_HI)]):
            stats.grid_columnconfigure(i, weight=1, uniform="stat")
            cv = tk.Canvas(stats, height=104, bg=T.BG, highlightthickness=0)
            cv.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0 if i == 2 else 8))
            self.stat_cards[key] = {'c': cv, 'col': col, 'label': label, 'n': 0}
            cv.bind("<Configure>", lambda e, k=key: self._draw_stat(k))

        seg_row = tk.Frame(page, bg=T.BG)
        seg_row.pack(fill=tk.X, pady=(18, 10))
        self.seg_names = ['working', 'problems', 'all']
        seg_labels = ["İşləyənlər", "Problemlər", "Bütün elementlər"]
        sw = 170
        self.seg = tk.Canvas(seg_row, width=sw * 3 + 8, height=44, bg=T.BG, highlightthickness=0, cursor="hand2")
        self.seg.pack(side=tk.LEFT)
        round_rect(self.seg, 1, 1, sw * 3 + 7, 43, 14, fill=T.SURFACE, outline=T.BORDER)
        self.seg_x = 4.0
        round_rect(self.seg, 4, 4, 4 + sw, 40, 11, fill=T.ACCENT, outline="", tags="segsel")
        self.seg_txt = [self.seg.create_text(4 + sw * i + sw / 2, 22, text=t, fill=T.MUTED, font=fnt(10, 'bold'))
                        for i, t in enumerate(seg_labels)]
        self.seg_w = sw
        self.seg.bind("<Button-1>", lambda e: self.show_result_tab(self.seg_names[max(0, min(2, int((e.x - 4) // sw)))]))

        table = card(page)
        table.pack(fill=tk.BOTH, expand=True)
        self.tbl_frames = {}
        headings = {'working': ('Element', 'Status', 'Qeyd'),
                    'problems': ('Element', 'Problem növü', 'Təsvir'),
                    'all': ('Element', 'Status', 'Son dəyər')}
        for name in self.seg_names:
            fr = tk.Frame(table, bg=T.SURFACE)
            self.tbl_frames[name] = fr
            cols = ('element', 'status', 'note')
            tree = ttk.Treeview(fr, columns=cols, show='headings', style="Dark.Treeview")
            for col, text in zip(cols, headings[name]):
                tree.heading(col, text=text, anchor="w")
            tree.column('element', width=220, anchor="w")
            tree.column('status', width=150, anchor="w")
            tree.column('note', width=420, anchor="w")
            tree.tag_configure('odd', background="#151c2c")
            tree.tag_configure('ok', foreground=T.SUCCESS)
            tree.tag_configure('problem', foreground=T.CIRCLE)
            tree.tag_configure('skip', foreground=T.WARNING)
            scroll = ttk.Scrollbar(fr, orient=tk.VERTICAL, command=tree.yview, style="Dark.Vertical.TScrollbar")
            tree.configure(yscrollcommand=scroll.set)
            scroll.pack(side=tk.RIGHT, fill=tk.Y)
            tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
            self.tbl_frames[name + '_tree'] = tree

        self.empty_lbl = tk.Label(self.tbl_frames['problems'], text="✓  Heç bir problem tapılmadı! Pult tam işləkdir.",
                                  bg=T.SURFACE, fg=T.SUCCESS, font=fnt(12, 'bold'))
        self.empty_lbl.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        self.current_result_tab = None
        self.show_result_tab('working', animate=False)

    def _draw_stat(self, key):
        s = self.stat_cards[key]
        cv = s['c']
        cv.delete("all")
        w = max(cv.winfo_width(), 120)
        round_rect(cv, 1, 1, w - 1, 103, 16, fill=T.SURFACE, outline=T.BORDER)
        round_rect(cv, 1, 22, 5, 82, 2, fill=s['col'], outline="")
        cv.create_text(26, 30, text=s['label'], anchor="w", fill=T.DIM, font=fnt(8, 'bold'))
        s['num'] = cv.create_text(26, 66, text=str(s['n']), anchor="w", fill=T.TEXT, font=fnt(26, 'bold'))
        cv.create_oval(w - 58, 32, w - 22, 68, fill=mix(T.SURFACE, s['col'], 0.15), outline="")
        cv.create_oval(w - 46, 44, w - 34, 56, fill=s['col'], outline="")

    def _set_stat(self, key, value):
        s = self.stat_cards[key]
        start = s['n']

        def step(t):
            s['n'] = int(round(start + (value - start) * t))
            if 'num' in s:
                s['c'].itemconfig(s['num'], text=str(s['n']))
        ANIM.tween(('stat', key), 0.7, step)

    # ==================== Səhifə 7: Düymə Xəritəsi ====================
    def build_map_page(self, page):
        top = card(page)
        top.pack(fill=tk.X)
        self._card_title(top, "HAZIR SXEMLƏR")
        tk.Label(top, text="Pult yoxlama ekranındakı Raw Data panelində basdığınız düymənin indeksini görün, sonra aşağıda seçin.",
                 bg=T.SURFACE, fg=T.MUTED, font=fnt(10), anchor="w").pack(fill=tk.X, padx=16)
        presets = tk.Frame(top, bg=T.SURFACE)
        presets.pack(fill=tk.X, padx=16, pady=(12, 8))
        ModernButton(presets, "DS4 Standart", self.apply_standard_map, 'primary').pack(side=tk.LEFT, padx=(0, 8))
        ModernButton(presets, "Alternativ (sizin pult)", self.apply_alternative_map, 'warning').pack(side=tk.LEFT, padx=(0, 8))
        ModernButton(presets, "Yadda saxla (mapping.json)", self.save_mapping, 'success').pack(side=tk.LEFT, padx=(0, 8))
        ModernButton(presets, "Yüklə", self.load_mapping, 'ghost').pack(side=tk.LEFT)
        self.map_msg = tk.Label(top, text="", bg=T.SURFACE, fg=T.MUTED, font=fnt(10), anchor="w")
        self.map_msg.pack(fill=tk.X, padx=16, pady=(0, 14))

        grid_card = card(page)
        grid_card.pack(fill=tk.BOTH, expand=True, pady=(16, 0))
        self._card_title(grid_card, "DÜYMƏ → İNDEKS")
        grid = tk.Frame(grid_card, bg=T.SURFACE)
        grid.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

        labels = {
            'cross': '× Cross', 'circle': '○ Circle', 'square': '□ Square', 'triangle': '△ Triangle',
            'l1': 'L1', 'r1': 'R1', 'l2': 'L2 Triqer', 'r2': 'R2 Triqer',
            'l3': 'L3 (sol analoq bas)', 'r3': 'R3 (sağ analoq bas)',
            'share': 'Share', 'options': 'Options', 'ps': 'PS (Home)', 'touchpad': 'Touchpad',
            'dpadUp': 'D-Pad Yuxarı', 'dpadDown': 'D-Pad Aşağı',
            'dpadLeft': 'D-Pad Sola', 'dpadRight': 'D-Pad Sağa',
        }
        values = ['—'] + [str(i) for i in range(24)]
        for col in range(3):
            grid.grid_columnconfigure(col, weight=1, uniform="map")
        for n, (key, text) in enumerate(labels.items()):
            cell = tk.Frame(grid, bg=T.SURFACE2, highlightthickness=1, highlightbackground=T.BORDER)
            cell.grid(row=n // 3, column=n % 3, padx=5, pady=5, sticky="ew")
            tk.Label(cell, text=text, bg=T.SURFACE2, fg=T.TEXT, font=fnt(10), anchor="w").pack(
                side=tk.LEFT, padx=12, pady=8, fill=tk.X, expand=True)
            combo = ttk.Combobox(cell, values=values, width=4, state="readonly", style="Dark.TCombobox",
                                 font=fnt(10, 'bold'))
            combo.pack(side=tk.RIGHT, padx=8)
            val = self.active_map.get(key)
            combo.set(str(val) if val is not None else '—')
            combo.bind('<<ComboboxSelected>>', lambda e, k=key: self.on_map_change(k))
            self.map_combos[key] = combo

    # ==================== Animasiya döngüsü ====================
    def _tick(self):
        if not self.running:
            return
        now = time.perf_counter()
        self.phase += now - self._last_tick
        self._last_tick = now
        try:
            self._animate_frame()
        except tk.TclError:
            return
        self.root.after(16, self._tick)

    def _animate_frame(self):
        self.conn_pill.animate(self.phase)
        page = self.current_page

        if page == 0:
            cx, cy = 110, 100
            for i, ring in enumerate(self.radar_rings):
                if self.connected:
                    self.radar.itemconfig(ring, state="hidden")
                    continue
                p = ((self.phase * 0.55) + i / 3) % 1.0
                r = 34 + 62 * p
                self.radar.coords(ring, cx - r, cy - r, cx + r, cy + r)
                self.radar.itemconfig(ring, state="normal", outline=mix(T.ACCENT, T.SURFACE, p))

        elif page == 1:
            c = self.canvas
            if self.connected:
                s = (math.sin(self.phase * 2.2) + 1) / 2
                col = mix(T.ACCENT, T.ACCENT2, s)
                c.itemconfig(self.lightbar, fill=col)
                c.itemconfig(self.lightbar_glow, fill=mix(T.BODY, col, 0.25 + 0.15 * s))
            else:
                c.itemconfig(self.lightbar, fill=T.KEY_EDGE)
                c.itemconfig(self.lightbar_glow, fill=T.BODY)

            for side, it in self.stick_items.items():
                tx, ty = self.stick_target[side]
                px, py = self.stick_pos[side]
                px += (tx - px) * 0.35
                py += (ty - py) * 0.35
                self.stick_pos[side] = (px, py)
                key = (round(px, 3), round(py, 3))
                if key == it['drawn']:
                    continue
                it['drawn'] = key
                scx, scy = it['c']
                kx, ky = scx + px * 18, scy + py * 18
                c.coords(it['knob'], kx - 22, ky - 22, kx + 22, ky + 22)
                c.coords(it['inner'], kx - 13, ky - 13, kx + 13, ky + 13)
                c.coords(it['trail'], scx, scy, kx, ky)
                m = min(1.0, math.hypot(px, py))
                c.itemconfig(it['trail'], fill=mix(T.KEY_EDGE, T.ACCENT2, m))
                if m > self.DEADZONE:
                    ang = math.degrees(math.atan2(-py, px))
                    c.itemconfig(it['arc'], state="normal", start=ang - 30,
                                 outline=mix(T.KEY_EDGE, T.ACCENT2, m))
                else:
                    c.itemconfig(it['arc'], state="hidden")

            for key, (fid, x0, x1, ytop, ybot) in self.gauges.items():
                v = self.trigger_val[key]
                v += (self.trigger_target[key] - v) * 0.3
                if abs(v) < 0.002:
                    v = 0.0
                self.trigger_val[key] = v
                if v <= 0.01:
                    c.itemconfig(fid, state="hidden")
                else:
                    top = ybot - (ybot - ytop) * v
                    c.coords(fid, *rounded_points(x0, min(top, ybot - 8), x1, ybot, 7))
                    c.itemconfig(fid, state="normal", fill=mix(T.ACCENT, T.ACCENT2, v))

        elif page == 2:
            if self.test_mode and self.test_index < len(self.TEST_SEQUENCE):
                el = time.time() * 1000 - self.test_started_at
                rem = max(0.0, 1.0 - el / self.TEST_TIMEOUT_MS)
                col = T.ACCENT if rem > 0.5 else mix(T.DANGER, T.ACCENT, rem * 2)
                self.ring_c.itemconfig(self.ring_arc, extent=-359.9 * rem, outline=col)
                self.ring_c.itemconfig(self.ring_txt, text=f"{rem * self.TEST_TIMEOUT_MS / 1000:.1f}")
                x = 28 + self.test_index * 46
                p = (self.phase * 1.2) % 1.0
                r = 9 + 9 * p
                self.dots_c.coords(self.dot_ring, x - r, 20 - r, x + r, 20 + r)
                self.dots_c.itemconfig(self.dot_ring, outline=mix(T.ACCENT_HI, T.SURFACE, p))
            else:
                self.dots_c.itemconfig(self.dot_ring, outline="")

    # ==================== Bağlantı vəziyyəti ====================
    def _set_connected_ui(self, name=None, mode=None):
        if name is not None:
            short = name if len(name) <= 34 else name[:32] + "…"
            self.conn_pill.set(f"Qoşulub · {short}", T.SUCCESS)
            self.connect_title.config(text="Pult qoşuldu!")
            self.connect_desc.config(text=f"{name}  ({mode})")
            self.radar.itemconfig(self.radar_core, fill=T.SUCCESS, outline=T.SUCCESS)
            self.radar.itemconfig(self.radar_icon, state="hidden")
            self.radar.itemconfig(self.radar_check, state="normal")
            cx, cy = 110, 100

            def pop(t):
                r = 34 * t
                self.radar.coords(self.radar_core, cx - r, cy - r, cx + r, cy + r)
            ANIM.tween('radarpop', 0.45, pop, ease=ease_out_back)
        else:
            self.conn_pill.set("Pult gözlənilir...", T.WARNING, pulse=True)
            self.connect_title.config(text="Pultu qoşun")
            self.connect_desc.config(text="Proqram pultu avtomatik tapacaq.")
            self.radar.itemconfig(self.radar_core, fill=T.SURFACE2, outline=T.ACCENT)
            self.radar.itemconfig(self.radar_icon, state="normal")
            self.radar.itemconfig(self.radar_check, state="hidden")

    # ==================== Düymə xəritəsi ====================
    def refresh_map_combos(self):
        for key, combo in self.map_combos.items():
            val = self.active_map.get(key)
            combo.set(str(val) if val is not None else '—')

    def on_map_change(self, key):
        val = self.map_combos[key].get()
        self.active_map[key] = None if val == '—' else int(val)
        self.map_msg.config(text=f"{key} → {val} təyin edildi.", fg=T.SUCCESS)

    def apply_standard_map(self):
        self.active_map = {key: idx for idx, key in self.DEFAULT_BTN_MAP.items()}
        self.refresh_map_combos()
        self.map_msg.config(text="Standart DS4 sxemi tətbiq edildi.", fg=T.SUCCESS)
        self.toast.show("Standart DS4 sxemi tətbiq edildi", 'success')

    def apply_alternative_map(self):
        self.active_map = dict(self.ALTERNATIVE_MAP)
        self.refresh_map_combos()
        self.map_msg.config(text="Alternativ sxem tətbiq edildi (sizin pultunuz üçün).", fg=T.WARNING)
        self.toast.show("Alternativ sxem tətbiq edildi", 'warning')

    def save_mapping(self):
        with open(MAPPING_PATH, 'w', encoding='utf-8') as f:
            json.dump(self.active_map, f, ensure_ascii=False, indent=2)
        self.map_msg.config(text="mapping.json faylına yadda saxlandı.", fg=T.SUCCESS)
        self.toast.show("Xəritə mapping.json faylına saxlandı", 'success')

    def load_mapping(self, silent=False):
        if not os.path.exists(MAPPING_PATH):
            self.map_msg.config(text="mapping.json tapılmadı.", fg=T.DANGER)
            if not silent:
                self.toast.show("mapping.json tapılmadı", 'error')
            return
        try:
            with open(MAPPING_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.active_map = {k: (None if v in ('—', None) else int(v)) for k, v in data.items()}
            self.refresh_map_combos()
            self.map_msg.config(text="mapping.json yükləndi.", fg=T.SUCCESS)
            if not silent:
                self.toast.show("mapping.json yükləndi", 'success')
        except Exception as e:
            self.map_msg.config(text=f"Xəta: {e}", fg=T.DANGER)

    # ==================== Pult məntiqi ====================
    def connect_controller(self):
        if not self._do_connect(show_message=True) and self.joystick is None:
            self.toast.show("Pult tapılmadı — USB / Bluetooth bağlantısını yoxlayın", 'error')

    def _do_connect(self, show_message=False):
        """Pultu qoşur. show_message=False olduqda avtomatik (sessiz) qoşulur."""
        if self.joystick is not None:
            if show_message:
                self.show_page(1)
            return True
        if pygame.joystick.get_count() == 0:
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
        self._set_connected_ui(js.get_name(), mode)
        self.toast.show(f"Pult qoşuldu: {js.get_name()}", 'success')
        if show_message:
            self.show_page(1)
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
            # Avtomatik qoşulma — DS4 qoşulduqda proqram özü algılayır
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
        self._set_connected_ui(None)
        self.toast.show("Pult ayrıldı — yenidən qoşun", 'error')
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
                    self.cal_lbl.config(text="Kalibrasiya tamamlandı! İndi test edə bilərsiniz.", fg=T.SUCCESS)
                    self.toast.show("Kalibrasiya tamamlandı", 'success')
                else:
                    nxt = self.calibration_keys[self.calibration_index]
                    self.cal_lbl.config(text=f"{self.calibration_index + 1}/16 — {nxt} düyməsini basın", fg=T.WARNING)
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
        l2_btn = bool(buttons[l2_idx]) if l2_idx is not None and l2_idx < len(buttons) else False
        l2_axis = (axes[4] if len(axes) > 4 else 0) > self.TRIGGER_THRESHOLD
        l2_pressed = l2_btn or l2_axis
        if l2_pressed != self.state['l2']:
            self.state['l2'] = l2_pressed
            self.update_visual('l2', l2_pressed)
            if l2_pressed and l2_idx not in pressed_indices:
                pressed_indices.append(l2_idx)

        r2_btn = bool(buttons[r2_idx]) if r2_idx is not None and r2_idx < len(buttons) else False
        r2_axis = (axes[5] if len(axes) > 5 else 0) > self.TRIGGER_THRESHOLD
        r2_pressed = r2_btn or r2_axis
        if r2_pressed != self.state['r2']:
            self.state['r2'] = r2_pressed
            self.update_visual('r2', r2_pressed)
            if r2_pressed and r2_idx not in pressed_indices:
                pressed_indices.append(r2_idx)

        # Triqer göstəricisi: standart rejimdə analoq dəyər, raw rejimdə basılı/buraxılmış
        for key, ai, pr in (('l2', 4, l2_pressed), ('r2', 5, r2_pressed)):
            if self.controller is not None and len(axes) > ai:
                v = max(0.0, min(1.0, axes[ai]))
                if pr and v < 0.05:
                    v = 1.0
            else:
                v = 1.0 if pr else 0.0
            self.trigger_target[key] = v

        # Analoqlar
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

    # ==================== Vizual yeniləmələr ====================
    def update_visual(self, key, pressed):
        it = self.btn_items.get(key)
        if not it:
            return
        c = self.canvas
        start, target = it['p'], 1.0 if pressed else 0.0

        def step(t):
            p = start + (target - start) * t
            it['p'] = p
            c.itemconfig(it['shape'], fill=mix(it['base'], it['active'], p))
            if it['edge']:
                c.itemconfig(it['shape'], outline=mix(it['edge'][0], it['edge'][1], p))
            for gid, attr, gb, ga in it['glyphs']:
                c.itemconfig(gid, **{attr: mix(gb, ga, p)})
        ANIM.tween(('vis', key), 0.12, step)

        tag = it.get('msg_tag')
        if tag:
            pill, txt, col = it['msg_pill'], it['msg_text'], it['msg_color']
            if pressed:
                c.itemconfig(tag, state="normal")
                c.tag_raise(tag)
                c.move(tag, 0, 8 - it['msg_off'])
                it['msg_off'] = 8.0

                def mstep(t):
                    off = 8 * (1 - t)
                    c.move(tag, 0, off - it['msg_off'])
                    it['msg_off'] = off
                    c.itemconfig(pill, fill=mix(T.SURFACE, col, t))
                    c.itemconfig(txt, fill=mix(T.SURFACE, "#ffffff", t))
                ANIM.tween(('msg', key), 0.25, mstep, ease=ease_out_back)
            else:
                def hstep(t):
                    c.itemconfig(pill, fill=mix(col, T.SURFACE, t))
                    c.itemconfig(txt, fill=mix("#ffffff", T.SURFACE, t))
                ANIM.tween(('msg', key), 0.18, hstep, done=lambda: c.itemconfig(tag, state="hidden"))

        if pressed and it['ring_r']:
            cx, cy = it['center']
            r0 = it['ring_r']
            ring = c.create_oval(cx - r0, cy - r0, cx + r0, cy + r0, outline=it['active'], width=3)
            c.tag_lower(ring, it['shape'])

            def rstep(t):
                r = r0 + 18 * t
                c.coords(ring, cx - r, cy - r, cx + r, cy + r)
                c.itemconfig(ring, outline=mix(it['active'], T.BODY, t), width=max(1.0, 3 * (1 - t)))
            ANIM.tween(('ring', key, ring), 0.45, rstep, done=lambda: c.delete(ring))

    def _dir_text(self, x, y):
        parts = []
        if y < -self.DEADZONE:
            parts.append("yuxarı")
        elif y > self.DEADZONE:
            parts.append("aşağı")
        if x < -self.DEADZONE:
            parts.append("sola")
        elif x > self.DEADZONE:
            parts.append("sağa")
        return " + ".join(parts) + " sürülür" if parts else "mərkəzdə"

    def update_stick(self, side, x, y):
        self.stick_target[side] = (x, y)
        it = self.stick_items[side]
        ax = x if abs(x) > self.DEADZONE else 0
        ay = y if abs(y) > self.DEADZONE else 0
        self.canvas.itemconfig(it['txt'], text=f"X {ax:+.2f}   Y {ay:+.2f}",
                               fill=T.ACCENT2 if (ax or ay) else T.MUTED)
        lbl = self.dir_left_lbl if side == 'left' else self.dir_right_lbl
        name = "Sol" if side == 'left' else "Sağ"
        lbl.config(text=f"{name}: {self._dir_text(x, y)}", fg=T.ACCENT2 if (ax or ay) else T.TEXT)

    def update_raw_data(self, buttons, axes, hat):
        active = [str(i) for i, v in enumerate(buttons) if v]
        self.raw_btn_lbl.config(text=("Düymələr: " + ", ".join(active)) if active else "Düymələr: —")
        av = [f"{i}:{v:.2f}" for i, v in enumerate(axes) if abs(v) > self.DEADZONE]
        axis_text = ("Axis: " + ", ".join(av)) if av else "Axis: —"
        self.raw_axis_lbl.config(text=axis_text + f" | Hat: {hat}")

    def update_pressed_list(self, indices):
        self.pressed_lbl.config(text="  ·  ".join(map(str, indices)) if indices else "—")

    def clear_all_visuals(self):
        for key in self.state:
            self.state[key] = False
            self.update_visual(key, False)
        self.stick_target = {'left': (0.0, 0.0), 'right': (0.0, 0.0)}
        self.trigger_target = {'l2': 0.0, 'r2': 0.0}
        for side in ('left', 'right'):
            self.update_stick(side, 0, 0)
        self.pressed_lbl.config(text="—")

    # ==================== Test Modu ====================
    def _paint_dots(self):
        colors = {'pending': (T.SURFACE2, T.BORDER), 'ok': (T.SUCCESS, T.SUCCESS),
                  'fail': (T.DANGER, T.DANGER), 'skip': (T.WARNING, T.WARNING)}
        for i, st in enumerate(self.step_status):
            fill, outline = colors[st]
            if st == 'pending' and self.test_mode and i == self.test_index:
                fill, outline = T.ACCENT, T.ACCENT_HI
            self.dots_c.itemconfig(self.dot_ids[i], fill=fill, outline=outline)

    def _record_step(self, status):
        self.step_status[self.test_index] = status
        x = 28 + self.test_index * 46
        dot = self.dot_ids[self.test_index]
        col = {'ok': T.SUCCESS, 'fail': T.DANGER, 'skip': T.WARNING}[status]

        def pop(t):
            r = 9 + 5 * math.sin(math.pi * t)
            self.dots_c.coords(dot, x - r, 20 - r, x + r, 20 + r)
        ANIM.tween(('dot', self.test_index), 0.35, pop, ease=linear)
        ANIM.tween('stepflash', 0.5, lambda t: self.step_lbl.config(fg=mix(col, T.TEXT, t)))

    def check_test_step(self, buttons, axes, hat):
        if self.test_index >= len(self.TEST_SEQUENCE):
            self.finish_test()
            return

        step = self.TEST_SEQUENCE[self.test_index]
        # state artıq process_inputs tərəfindən düzgün hesablanıb
        # (kalibrasiya, axis və hat fallback daxil)
        pressed = self.state.get(step['id'], False)
        now = time.time() * 1000

        if pressed:
            self.results['working'].append({'name': step['name'], 'status': '✓ İşləyir', 'note': 'basıldı'})
            self.results['all'].append({'name': step['name'], 'status': '✓ İşləyir', 'value': 'basıldı', 'kind': 'ok'})
            self._record_step('ok')
            self.test_index += 1
            self.test_started_at = now
            self.update_test_ui()
        elif now - self.test_started_at > self.TEST_TIMEOUT_MS:
            self.results['problems'].append({
                'name': step['name'],
                'type': 'Cavab vermir',
                'note': f"{step['name']} {self.TEST_TIMEOUT_MS / 1000:.0f} saniyə ərzində basılmadı — cavab vermir."
            })
            self.results['all'].append({'name': step['name'], 'status': '✗ Problem', 'value': 'cavab verməyib', 'kind': 'problem'})
            self._record_step('fail')
            self.test_index += 1
            self.test_started_at = now
            self.update_test_ui()

    def update_test_ui(self):
        if self.test_index >= len(self.TEST_SEQUENCE):
            self.finish_test()
            return

        step = self.TEST_SEQUENCE[self.test_index]
        self.step_lbl.config(text=step['name'])
        self.step_counter.config(text=f"ADDIM {self.test_index + 1} / {len(self.TEST_SEQUENCE)}")
        self.step_hint.config(text="Bu düyməni basın", fg=T.MUTED)
        self.test_progress.set((self.test_index / len(self.TEST_SEQUENCE)) * 100)
        self.test_result_lbl.config(text="")
        self._paint_dots()

    def start_calibration(self):
        if not self.joystick:
            self.toast.show("Əvvəlcə pultu qoşun", 'warning')
            return
        self.calibrating = True
        self.calibration_index = 0
        self.cal_held = False
        self.cal_lbl.config(text="1/16 — × Cross düyməsini basın", fg=T.WARNING)
        self.toast.show("Kalibrasiya başladı — düymələri ardıcıl basın", 'info')

    def reset_calibration(self):
        self.calibrating = False
        self.active_map = {key: idx for idx, key in self.DEFAULT_BTN_MAP.items()}
        self.refresh_map_combos()
        self.cal_lbl.config(text="Standart DS4 sxemi işlədilir.", fg=T.SUCCESS)

    def start_test(self):
        if not self.joystick:
            self.toast.show("Əvvəlcə pultu qoşun", 'warning')
            return
        self.test_mode = True
        self.test_index = 0
        self.test_started_at = time.time() * 1000
        self.results = {'working': [], 'problems': [], 'all': []}
        self.step_status = ['pending'] * len(self.TEST_SEQUENCE)
        self.start_btn.set_text("↻  Yenidən başlat")
        self.update_test_ui()
        self.show_page(2)

    def skip_test(self):
        if self.test_mode and self.test_index < len(self.TEST_SEQUENCE):
            step = self.TEST_SEQUENCE[self.test_index]
            self.results['problems'].append({
                'name': step['name'],
                'type': 'Keçilib',
                'note': 'Operator bu elementi yoxlamayı buraxdı.'
            })
            self.results['all'].append({'name': step['name'], 'status': '! Keçildi', 'value': '—', 'kind': 'skip'})
            self._record_step('skip')
            self.test_index += 1
            self.test_started_at = time.time() * 1000
            self.update_test_ui()

    def finish_test(self):
        if not self.test_mode:
            return
        self.test_mode = False
        self.test_progress.set(100)
        self._paint_dots()
        self.ring_c.itemconfig(self.ring_arc, extent=-359.9, outline=T.SUCCESS)
        self.ring_c.itemconfig(self.ring_txt, text="✓")
        self.step_counter.config(text="TEST BİTDİ")
        self.start_btn.set_text("▶  Testi başlat")
        count = len(self.results['problems'])

        if count == 0:
            self.step_lbl.config(text="Hamısı işləyir!")
            self.step_hint.config(text="Bütün testlər uğurla keçdi.", fg=T.SUCCESS)
            self.test_result_lbl.config(text="Heç bir problem tapılmadı.", fg=T.SUCCESS)
            self.toast.show("Test bitdi — problem yoxdur", 'success')
        else:
            self.step_lbl.config(text=f"{count} problem")
            self.step_hint.config(text="Nəticələr səhifəsində detallara baxın.", fg=T.DANGER)
            self.test_result_lbl.config(text=f"Test bitdi. {count} elementdə problem tapıldı.", fg=T.DANGER)
            self.toast.show(f"Test bitdi — {count} problem", 'error')

        self.render_results()
        self.root.after(900, lambda: self.show_page(5))

    # ==================== Nəticələr ====================
    def render_results(self):
        def fill(tree, rows):
            for i in tree.get_children():
                tree.delete(i)
            for n, (values, tags) in enumerate(rows):
                tree.insert('', tk.END, values=values, tags=tags + (('odd',) if n % 2 else ()))

        fill(self.tbl_frames['working_tree'],
             [((i['name'], i['status'], i['note']), ('ok',)) for i in self.results['working']])
        fill(self.tbl_frames['problems_tree'],
             [((i['name'], i['type'], i['note']), ('problem',)) for i in self.results['problems']])
        fill(self.tbl_frames['all_tree'],
             [((i['name'], i['status'], i['value']), (i.get('kind', 'ok'),)) for i in self.results['all']])

        if self.results['problems']:
            self.empty_lbl.place_forget()
        else:
            self.empty_lbl.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        self._set_stat('working', len(self.results['working']))
        self._set_stat('problems', len(self.results['problems']))
        self._set_stat('all', len(self.results['all']))

    def show_result_tab(self, name, animate=True):
        if name == self.current_result_tab:
            return
        for n in self.seg_names:
            self.tbl_frames[n].pack_forget()
        self.tbl_frames[name].pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        self.current_result_tab = name
        idx = self.seg_names.index(name)
        start, target = self.seg_x, 4.0 + idx * self.seg_w

        def step(t):
            nx = start + (target - start) * t
            self.seg.move("segsel", nx - self.seg_x, 0)
            self.seg_x = nx
        if animate:
            ANIM.tween('seg', 0.3, step, ease=ease_out_back)
        else:
            step(1.0)
        for i, tid in enumerate(self.seg_txt):
            self.seg.itemconfig(tid, fill="#ffffff" if i == idx else T.MUTED)

    # ==================== Batareya / Vibrasiya ====================
    def set_battery(self, val):
        self.battery_value = val
        for v, b in self.bat_buttons.items():
            b.set_variant('selected' if v == val else 'ghost')

        level = int(val) / 100
        if level == 0:
            col, msg = T.DANGER, "Batareya kritik səviyyədədir — pultu dərhal şarj edin."
        elif level < 0.25:
            col, msg = T.WARNING, "Batareya azdır, şarja qoyun."
        else:
            col, msg = T.SUCCESS, "Batareya səviyyəsi normaldır."
        self.bat_result.config(text=msg, fg=col)
        self.bat_pill.set(f"Batareya: {val}%", col)

        start = self.bat_level

        def step(t):
            lv = start + (level - start) * t
            self.bat_level = lv
            pct = int(round(lv * 100))
            self.bat_c.itemconfig(self.bat_txt, text=f"{pct}%")
            if lv < 0.04:
                self.bat_c.itemconfig(self.bat_fill, state="hidden")
            else:
                self.bat_c.coords(self.bat_fill, *rounded_points(30, 30, 30 + 260 * lv, 130, 14))
                self.bat_c.itemconfig(self.bat_fill, state="normal", fill=mix(T.SURFACE2, col, 0.85))
        ANIM.tween('battery', 0.6, step)

    def _shake(self, duration, strength):
        self._shake_reset()

        def step(t):
            el = t * duration
            off = math.sin(el * 2 * math.pi * 26) * strength * (1 - 0.5 * t)
            self.mini_c.move("mini", off - self._shake_off, 0)
            self._shake_off = off
            inten = abs(math.sin(el * 2 * math.pi * 5)) * (1 - 0.4 * t)
            for i, w in enumerate(self.waves):
                self.mini_c.itemconfig(w, outline=mix(T.BORDER, T.ACCENT2, max(0.0, inten - 0.22 * (i // 2))))
        ANIM.tween('shake', duration, step, done=self._shake_reset, ease=linear)

    def _shake_reset(self):
        ANIM.cancel('shake')
        self.mini_c.move("mini", -self._shake_off, 0)
        self._shake_off = 0.0
        for w in self.waves:
            self.mini_c.itemconfig(w, outline=T.BORDER)

    def _stop_rumble_hw(self):
        """Pultun fiziki vibrasiyasını dərhal dayandırır."""
        if not self.joystick:
            return
        try:
            if hasattr(self.joystick, 'stop_rumble'):
                self.joystick.stop_rumble()
            elif hasattr(self.joystick, 'rumble'):
                self.joystick.rumble(0.0, 0.0, 1)
        except Exception:
            pass

    def _rumble(self, low, high, ms, label):
        if not self.joystick:
            self.vib_status.config(text="Pult qoşulmayıb.", fg=T.DANGER)
            self.toast.show("Əvvəlcə pultu qoşun", 'warning')
            return
        try:
            if hasattr(self.joystick, 'rumble'):
                self._stop_rumble_hw()
                ok = self.joystick.rumble(low, high, ms)
                self._shake(ms / 1000 + 0.15, 4 if ms < 500 else 6)
                if ok is False:
                    self.vib_status.config(text="Bu pult vibrasiyanı dəstəkləmir.", fg=T.WARNING)
                else:
                    self.vib_status.config(text=f"{label} vibrasiya göndərildi ({ms}ms).", fg=T.SUCCESS)
            else:
                self.vib_status.config(text="Bu pult vibrasiyanı dəstəkləmir.", fg=T.DANGER)
        except Exception as e:
            self.vib_status.config(text=f"Vibrasiya xətası: {e}", fg=T.DANGER)

    def vib_short(self):
        self._rumble(1.0, 1.0, 200, "Qısa")

    def vib_long(self):
        self._rumble(0.8, 1.0, 800, "Uzun")

    def vib_stop(self):
        self._stop_rumble_hw()
        self._shake_reset()
        self.vib_status.config(text="Vibrasiya dayandırıldı.", fg=T.MUTED)

    # ==================== Export / Reset ====================
    def export_results(self):
        lines = []
        lines.append("=== DualShock Pult Yoxlama Nəticəsi ===")
        lines.append("Tarix: " + datetime.now().strftime("%d.%m.%Y %H:%M:%S"))
        lines.append("----------------------------------------")
        lines.append("İşləyən elementlər:")
        if not self.results['working']:
            lines.append("  (yoxdur)")
        for i in self.results['working']:
            lines.append(f"  - {i['name']}: {i['note']}")
        lines.append("")
        lines.append("Problemlər:")
        if not self.results['problems']:
            lines.append("  Heç bir problem tapılmadı.")
        else:
            for i in self.results['problems']:
                lines.append(f"  - {i['name']}: {i['type']} — {i['note']}")
        lines.append("")
        lines.append("Bütün elementlər:")
        for i in self.results['all']:
            lines.append(f"  - {i['name']}: {i['status']} ({i['value']})")
        lines.append("")
        lines.append("Batareya (əl ilə): " + (f"{self.battery_value}%" if self.battery_value else "--"))

        content = "\n".join(lines)
        file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                                 filetypes=[("Text files", "*.txt")],
                                                 initialfile=f"dualshock_yoxlama_{datetime.now().strftime('%Y%m%d')}.txt")
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.toast.show("Nəticə fayla yadda saxlandı", 'success')

    def reset_all(self):
        self.test_mode = False
        self.test_index = 0
        self.results = {'working': [], 'problems': [], 'all': []}
        self.step_status = ['pending'] * len(self.TEST_SEQUENCE)
        self.clear_all_visuals()
        self.step_lbl.config(text="Test başlamayıb", fg=T.TEXT)
        self.step_counter.config(text="HAZIRKI ADDIM")
        self.step_hint.config(text="Başlamaq üçün \"Testi başlat\" düyməsinə klikləyin.", fg=T.MUTED)
        self.start_btn.set_text("▶  Testi başlat")
        self.ring_c.itemconfig(self.ring_arc, extent=0, outline=T.ACCENT)
        self.ring_c.itemconfig(self.ring_txt, text="—")
        self.test_progress.set(0)
        self.test_result_lbl.config(text="")
        self._paint_dots()
        self.render_results()
        self.show_page(1)
        self.toast.show("Hər şey sıfırlandı", 'info')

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

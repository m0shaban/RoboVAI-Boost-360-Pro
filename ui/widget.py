"""
FloatingWidget — Modern Glassmorphism-style Desktop Widget for RoboVAI
Shows real-time CPU / RAM / Disk usage with animated progress bars
and quick AI chat access.
"""
import os
import sys
import threading

import customtkinter as ctk
import psutil
from PIL import Image

from ui.theme import _GLB_FONT

# ── Colour Palette ─────────────────────────────────────────────────────────
BG        = "#0E1117"
BORDER    = "#1F2535"
ACCENT    = "#00C9A7"   # teal
WARN      = "#F39C12"   # amber
DANGER    = "#E74C3C"   # red
TEXT_DIM  = "#7F8EA3"


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def _pct_color(pct: float) -> str:
    if pct >= 85:  return DANGER
    if pct >= 65:  return WARN
    return ACCENT


class _MiniBar(ctk.CTkFrame):
    """Tiny labelled progress bar row."""
    def __init__(self, master, label: str, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.columnconfigure(1, weight=1)

        self.lbl = ctk.CTkLabel(self, text=label, width=36,
                                font=ctk.CTkFont(family=_GLB_FONT, size=9),
                                text_color=TEXT_DIM, anchor="w")
        self.lbl.grid(row=0, column=0, padx=(0, 4))

        self.bar = ctk.CTkProgressBar(self, height=6, corner_radius=3,
                                      progress_color=ACCENT)
        self.bar.set(0)
        self.bar.grid(row=0, column=1, sticky="ew")

        self.val = ctk.CTkLabel(self, text="0%", width=32,
                                font=ctk.CTkFont(family=_GLB_FONT, size=9),
                                text_color=TEXT_DIM, anchor="e")
        self.val.grid(row=0, column=2, padx=(4, 0))

    def update(self, pct: float):
        colour = _pct_color(pct)
        self.bar.configure(progress_color=colour)
        self.bar.set(pct / 100)
        self.val.configure(text=f"{pct:.0f}%", text_color=colour)


class FloatingWidget(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)

        # ── Window chrome ──────────────────────────────────────────────
        self.title("")
        self.geometry("220x200+20+60")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.92)
        self.configure(fg_color=BG)

        # Round border effect via outer frame
        outer = ctk.CTkFrame(self, fg_color=BORDER, corner_radius=14,
                             border_width=1, border_color="#2A3550")
        outer.pack(fill="both", expand=True, padx=1, pady=1)

        # ── Drag support ───────────────────────────────────────────────
        for w in (self, outer):
            w.bind("<ButtonPress-1>",   self._start_move)
            w.bind("<ButtonRelease-1>", self._stop_move)
            w.bind("<B1-Motion>",       self._do_move)

        # ── Header row ────────────────────────────────────────────────
        header = ctk.CTkFrame(outer, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 4))

        try:
            logo_path = resource_path("robovai boost.png")
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                self.widget_logo_image = ctk.CTkImage(light_image=img, dark_image=img, size=(16, 16))
                ctk.CTkLabel(header, image=self.widget_logo_image, text="").pack(side="left", padx=(0, 5))
        except Exception:
            pass

        ctk.CTkLabel(header, text="⚡ RoboVAI",
                     font=ctk.CTkFont(family=_GLB_FONT, size=11, weight="bold"),
                     text_color=ACCENT).pack(side="left")

        self.btn_close = ctk.CTkButton(
            header, text="✕", width=22, height=22, corner_radius=11,
            fg_color="#2A3550", hover_color=DANGER,
            font=ctk.CTkFont(size=9),
            command=self.withdraw)
        self.btn_close.pack(side="right")

        # ── Divider ───────────────────────────────────────────────────
        ctk.CTkFrame(outer, height=1, fg_color="#232B40").pack(
            fill="x", padx=10, pady=(0, 8))

        # ── Stats bars ────────────────────────────────────────────────
        stats = ctk.CTkFrame(outer, fg_color="transparent")
        stats.pack(fill="x", padx=12)

        self.bar_cpu  = _MiniBar(stats, "CPU")
        self.bar_cpu.pack(fill="x", pady=2)

        self.bar_ram  = _MiniBar(stats, "RAM")
        self.bar_ram.pack(fill="x", pady=2)

        self.bar_disk = _MiniBar(stats, "Disk")
        self.bar_disk.pack(fill="x", pady=2)

        # ── AI Credits row ────────────────────────────────────────────
        credit_row = ctk.CTkFrame(outer, fg_color="transparent")
        credit_row.pack(fill="x", padx=12, pady=(6, 0))

        ctk.CTkLabel(credit_row, text="🤖 AI Credits",
                     font=ctk.CTkFont(family=_GLB_FONT, size=9),
                     text_color=TEXT_DIM).pack(side="left")

        self.credit_lbl = ctk.CTkLabel(
            credit_row, text="...",
            font=ctk.CTkFont(family=_GLB_FONT, size=9, weight="bold"),
            text_color=ACCENT)
        self.credit_lbl.pack(side="right")

        # ── Action buttons ────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(outer, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=(8, 10))

        ctk.CTkButton(
            btn_frame, text="🏠 فتح", height=26,
            font=ctk.CTkFont(family=_GLB_FONT, size=10, weight="bold"),
            fg_color="#1A2A4A", hover_color="#243456",
            command=self._open_main).pack(side="left", expand=True, fill="x", padx=(0, 4))

        ctk.CTkButton(
            btn_frame, text="🧹 تنظيف", height=26,
            font=ctk.CTkFont(family=_GLB_FONT, size=10, weight="bold"),
            fg_color=ACCENT, hover_color="#00A88E", text_color="#000000",
            command=self._quick_clean).pack(side="left", expand=True, fill="x")

        # ── Start update loop ─────────────────────────────────────────
        self._update_stats()
        self._update_credits()

    # ── Internals ──────────────────────────────────────────────────────────

    def _update_stats(self):
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage("C:\\")
            self.bar_cpu.update(cpu)
            self.bar_ram.update(ram.percent)
            self.bar_disk.update(disk.percent)
        except Exception:
            pass
        self.after(2000, self._update_stats)

    def _update_credits(self):
        try:
            from core.auth import get_ai_credits, is_byok_active
            if is_byok_active():
                self.credit_lbl.configure(text="∞ BYOK", text_color=ACCENT)
            else:
                c = get_ai_credits()
                color = DANGER if c <= 10 else (WARN if c <= 25 else ACCENT)
                self.credit_lbl.configure(text=f"{c} متبقية", text_color=color)
        except Exception:
            pass
        self.after(10000, self._update_credits)

    def _open_main(self):
        self.master.deiconify()
        self.master.lift()
        self.master.focus_force()

    def _quick_clean(self):
        def do():
            try:
                from core.cleaner import clean_junk_files, get_temp_paths
                paths = get_temp_paths()
                freed = clean_junk_files(paths, log_callback=lambda *a: None)
                mb = freed / (1024 * 1024)
                self.master.after(0, lambda: self.master.notify_os(
                    "RoboVAI", f"✅ تم تحرير {mb:.1f} ميجابايت!"))
            except Exception:
                pass
        threading.Thread(target=do, daemon=True).start()

    # ── Drag ───────────────────────────────────────────────────────────────
    def _start_move(self, e): self._ox, self._oy = e.x, e.y
    def _stop_move(self, e):  self._ox = self._oy = None

    def _do_move(self, e):
        if not hasattr(self, "_ox") or self._ox is None:
            return
        x = self.winfo_x() + (e.x - self._ox)
        y = self.winfo_y() + (e.y - self._oy)
        self.geometry(f"+{x}+{y}")

"""
ui/tabs/home_tab.py — Home Dashboard
Fixed: feature cards were built inside the stats update loop (every 2s).
Now: __init__ builds UI once, update_live_stats() only updates labels/bars.
"""
import customtkinter as ctk
from PIL import Image
import os
import webbrowser
import sys

from ui.theme import _GLB_FONT
from core.i18n import _, is_rtl
from core.logger import get_logger

log = get_logger("robovai.home_tab")


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, relative_path)


class HomeTab(ctk.CTkScrollableFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.grid_columnconfigure(0, weight=1)
        self._after_id = None   # track scheduled callback for cleanup

        # ── Logo ──────────────────────────────────────────────────────────────
        try:
            logo_path = resource_path("robovai boost.png")
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                self.logo_image = ctk.CTkImage(light_image=img, dark_image=img, size=(190, 190))
                logo_widget = ctk.CTkLabel(self, image=self.logo_image, text="")
            else:
                raise FileNotFoundError
        except Exception:
            logo_widget = ctk.CTkLabel(self, text="🛡️",
                                       font=ctk.CTkFont(family=_GLB_FONT, size=100))
        logo_widget.grid(row=0, column=0, pady=(40, 5))

        # ── Title ─────────────────────────────────────────────────────────────
        ctk.CTkLabel(self, text=_("tab_home_title"),
                     font=ctk.CTkFont(family="Cairo", size=32, weight="bold"),
                     text_color="#3B82F6").grid(row=1, column=0, pady=(0, 4))

        ctk.CTkLabel(self, text=_("tab_home_overview"),
                     font=ctk.CTkFont(family="Cairo", size=15),
                     text_color="#9CA3AF").grid(row=2, column=0, pady=(0, 24))

        # ── Live Stats (CPU + RAM + Disk) ─────────────────────────────────────
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.grid(row=3, column=0, pady=(0, 20))

        self._stat_widgets = {}
        pairs = [
            ("cpu",  "CPU",  "#3498DB",  0 if not is_rtl() else 2),
            ("ram",  "RAM",  "#9B59B6",  1),
            ("disk", "Disk", "#E67E22",  2 if not is_rtl() else 0),
        ]
        for key, label, color, col in pairs:
            card = ctk.CTkFrame(stats_frame, fg_color="#181824",
                                corner_radius=15, border_width=1, border_color="#2A2A3A")
            card.grid(row=0, column=col, padx=12)

            lbl = ctk.CTkLabel(card, text=f"{label}\n0%",
                               font=ctk.CTkFont(family="Cairo", size=16, weight="bold"))
            lbl.pack(pady=(15, 5), padx=20)

            bar = ctk.CTkProgressBar(card, width=140, height=10,
                                     progress_color=color, corner_radius=5)
            bar.pack(pady=(0, 15), padx=20)
            bar.set(0)

            self._stat_widgets[key] = (lbl, bar, label)

        # ── Feature Cards ─────────────────────────────────────────────────────
        feat_frame = ctk.CTkFrame(self, fg_color="transparent")
        feat_frame.grid(row=4, column=0, sticky="ew", padx=30, pady=10)
        feat_frame.grid_columnconfigure((0, 1, 2), weight=1)

        features = [
            ("🧠 " + _("nav_ai"),      _("home_feat_ai_desc"),      self.app.show_ai),
            ("🧹 " + _("nav_cleanup"), _("home_feat_clean_desc"),   self.app.show_clean),
            ("🚀 " + _("nav_startup"), _("home_feat_startup_desc"), self.app.show_startup),
        ]
        for i, (title, desc, cmd) in enumerate(features):
            col_pos = 2 - i if is_rtl() else i
            card = ctk.CTkFrame(feat_frame, fg_color="#181824",
                                corner_radius=18, border_width=1, border_color="#2A2A3A")
            card.grid(row=0, column=col_pos, padx=15, pady=10, sticky="nsew")

            ctk.CTkLabel(card, text=title,
                         font=ctk.CTkFont(family="Cairo", size=20, weight="bold"),
                         text_color="#10B981").pack(pady=(25, 10), padx=10)

            if desc:
                ctk.CTkLabel(card, text=desc,
                             font=ctk.CTkFont(family="Cairo", size=13),
                             text_color="#AAB7B8", wraplength=180,
                             justify="center").pack(pady=(0, 20), padx=10)

            ctk.CTkButton(card, text="▶  افتح",
                          command=cmd,
                          fg_color="#3B82F6", hover_color="#2563EB",
                          corner_radius=8, width=140, height=35,
                          font=ctk.CTkFont(family="Cairo", size=13, weight="bold")
                          ).pack(pady=(0, 25))

        # ── Support CTA ───────────────────────────────────────────────────────
        support_frame = ctk.CTkFrame(self, fg_color="#1F2430",
                                     corner_radius=15, border_width=1, border_color="#2A303C")
        support_frame.grid(row=5, column=0, sticky="ew", padx=40, pady=(30, 20))

        ctk.CTkLabel(support_frame, text="💬 تواصل معنا أو احصل على مساعدة",
                     font=ctk.CTkFont(family="Cairo", size=14, weight="bold"),
                     text_color="#E5E7EB").pack(pady=(16, 6))

        ctk.CTkButton(support_frame, text="Telegram @robovainova_bot",
                      command=self._open_support, height=40, corner_radius=10,
                      font=ctk.CTkFont(family="Cairo", size=13, weight="bold"),
                      fg_color="#10B981", hover_color="#059669").pack(pady=(0, 16))

        # ── Start live stats loop ─────────────────────────────────────────────
        self._update_live_stats()

    # ── Stats loop (ONLY updates labels, never builds widgets) ────────────────

    def _update_live_stats(self):
        """Update CPU / RAM / Disk labels every 3 seconds. Runs on main thread."""
        try:
            import psutil
            cpu  = psutil.cpu_percent(interval=None)
            ram  = psutil.virtual_memory().percent
            try:
                disk = psutil.disk_usage("C:\\").percent
            except Exception:
                disk = 0.0

            for key, pct in [("cpu", cpu), ("ram", ram), ("disk", disk)]:
                lbl, bar, label = self._stat_widgets[key]
                color = "#E74C3C" if pct >= 85 else ("#F39C12" if pct >= 65 else None)
                lbl.configure(text=f"{label}\n{pct:.1f}%")
                bar.set(pct / 100.0)
                if color:
                    bar.configure(progress_color=color)

        except Exception as e:
            log.debug(f"Stats update skipped: {e}")

        self._after_id = self.after(3000, self._update_live_stats)

    def _open_support(self):
        webbrowser.open("https://t.me/robovainova_bot")

    def destroy(self):
        """Cancel the scheduled callback before destroying the widget."""
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        super().destroy()

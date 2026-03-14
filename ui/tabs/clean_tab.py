"""
ui/tabs/clean_tab.py — Junk File Cleaner Tab
Hardened version: all UI updates routed through `self.after` for thread-safety.
"""
import threading
import customtkinter as ctk
from tkinter import messagebox
from core.cleaner import get_temp_paths, scan_junk_files, clean_junk_files
from core.i18n import _, is_rtl
from core.logger import get_logger
from ui.theme import _GLB_FONT

log = get_logger("robovai.clean_tab")

# ── Colour helpers ─────────────────────────────────────────────────────────────
_C_IDLE    = "#3B82F6"
_C_WARN    = "#F39C12"
_C_OK      = "#2ECC71"
_C_ERR     = "#E74C3C"


class CleanTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self._busy = False   # prevents double-click races

        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#0A1628", corner_radius=0)
        hdr.pack(fill="x")

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left", padx=16, pady=12)

        ctk.CTkLabel(left,
                     text="🧹  " + _("nav_cleanup"),
                     font=ctk.CTkFont(family=_GLB_FONT, size=22, weight="bold"),
                     text_color="#3B82F6").pack(anchor="w")
        ctk.CTkLabel(left,
                     text="احذف الملفات المؤقتة وحرّر مساحة القرص",
                     font=ctk.CTkFont(family=_GLB_FONT, size=11),
                     text_color="#7F8EA3").pack(anchor="w")

        # ── Options card ──────────────────────────────────────────────────────
        opts_card = ctk.CTkFrame(self, fg_color="#141921", corner_radius=12)
        opts_card.pack(fill="x", padx=16, pady=(14, 4))

        ctk.CTkLabel(opts_card, text="اختر ما تريد تنظيفه:",
                     font=ctk.CTkFont(family=_GLB_FONT, size=12, weight="bold"),
                     text_color="#A0AEC0").pack(anchor="w", padx=16, pady=(10, 4))

        chk_style = dict(
            font=ctk.CTkFont(family=_GLB_FONT, size=13),
            fg_color="#3B82F6", hover_color="#2563EB"
        )

        self.chk_win_temp  = ctk.CTkCheckBox(opts_card, text="🌡️  Windows Temp",    **chk_style)
        self.chk_user_temp = ctk.CTkCheckBox(opts_card, text="👤  User Temp",        **chk_style)
        self.chk_prefetch  = ctk.CTkCheckBox(opts_card, text="⚡  Prefetch (Admin)", **chk_style)

        for chk in (self.chk_win_temp, self.chk_user_temp, self.chk_prefetch):
            chk.pack(anchor="w", padx=16, pady=4)
            chk.select()

        # ── Action buttons ─────────────────────────────────────────────────────
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=10)

        self.btn_scan = ctk.CTkButton(
            btn_row,
            text="🔍  " + _("btn_quick_scan"),
            command=self.scan,
            fg_color="#10B981", hover_color="#059669",
            font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold"),
            height=40, corner_radius=10)
        self.btn_scan.pack(side="left", padx=(0, 10))

        self.btn_clean = ctk.CTkButton(
            btn_row,
            text="🗑️  " + _("btn_deep_clean"),
            command=self.clean,
            fg_color="#EF4444", hover_color="#DC2626",
            font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold"),
            height=40, corner_radius=10)
        self.btn_clean.pack(side="left")

        # ── Status label ──────────────────────────────────────────────────────
        self.info_lbl = ctk.CTkLabel(
            self, text="اضغط 'فحص سريع' لمعرفة حجم الملفات المؤقتة",
            font=ctk.CTkFont(family=_GLB_FONT, size=13),
            text_color="#7F8EA3")
        self.info_lbl.pack(pady=8)

        # ── Progress bar ──────────────────────────────────────────────────────
        self.progress = ctk.CTkProgressBar(
            self, height=10, corner_radius=5,
            progress_color="#3B82F6")
        self.progress.pack(fill="x", padx=16, pady=4)
        self.progress.set(0)

        # ── Log textbox ───────────────────────────────────────────────────────
        self.log_box = ctk.CTkTextbox(
            self,
            font=ctk.CTkFont(family="Consolas", size=11),
            height=180, corner_radius=10,
            border_color="#1F2937", border_width=1,
            state="disabled")
        self.log_box.pack(fill="both", expand=True, padx=16, pady=(4, 16))

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _get_paths(self):
        return get_temp_paths(
            include_win_temp  = self.chk_win_temp.get()  == 1,
            include_user_temp = self.chk_user_temp.get() == 1,
            include_prefetch  = self.chk_prefetch.get()  == 1,
        )

    def _ui(self, fn, *args, **kwargs):
        """Schedule a UI update on the main thread (thread-safe)."""
        self.after(0, lambda: fn(*args, **kwargs))

    def _log(self, msg: str):
        """Append a line to the log box (thread-safe)."""
        def _do():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.after(0, _do)

    def _set_busy(self, busy: bool):
        self._busy = busy
        state = "disabled" if busy else "normal"
        self.btn_scan.configure(state=state)
        self.btn_clean.configure(state=state)

    # ── Scan ──────────────────────────────────────────────────────────────────

    def scan(self):
        if self._busy:
            return
        paths = self._get_paths()
        if not paths:
            messagebox.showinfo("تنبيه", "يرجى تحديد خيار واحد على الأقل.")
            return

        self._set_busy(True)
        self.info_lbl.configure(text="🔍  جاري حساب المساحة...", text_color="white")
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        threading.Thread(target=self._scan_worker, args=(paths,), daemon=True).start()

    def _scan_worker(self, paths):
        try:
            total = scan_junk_files(paths)
            mb    = total / (1024 * 1024)
            self._log(f"فحص انتهى — حجم الملفات المهدرة: {mb:.2f} MB")
            self._ui(self.info_lbl.configure,
                     text=f"📦  يمكن توفير ~ {mb:.2f} MB",
                     text_color=_C_WARN)
        except Exception as e:
            log.error(f"Scan failed: {e}", exc_info=True)
            self._ui(self.info_lbl.configure,
                     text=f"⚠️  خطأ أثناء الفحص: {str(e)[:80]}",
                     text_color=_C_ERR)
        finally:
            def _done():
                self.progress.stop()
                self.progress.configure(mode="determinate")
                self.progress.set(0)
                self._set_busy(False)
            self.after(0, _done)

    # ── Clean ─────────────────────────────────────────────────────────────────

    def clean(self):
        if self._busy:
            return
        paths = self._get_paths()
        if not paths:
            messagebox.showinfo("تنبيه", "يرجى تحديد خيار واحد على الأقل.")
            return
        if not messagebox.askyesno(
                "تأكيد التنظيف",
                "سيتم حذف الملفات المؤقتة المحددة.\n"
                "لا يمكن التراجع عن هذه العملية.\n\n"
                "هل تريد المتابعة؟"):
            return

        self._set_busy(True)
        self.info_lbl.configure(text="🧹  جاري التنظيف...", text_color="white")
        self.progress.configure(mode="determinate")
        self.progress.set(0)
        threading.Thread(target=self._clean_worker, args=(paths,), daemon=True).start()

    def _clean_worker(self, paths):
        try:
            freed = clean_junk_files(
                paths,
                log_callback=self._log,
                progress_callback=lambda cur, tot: self._ui(
                    self.progress.set, cur / tot)
            )
            mb  = freed / (1024 * 1024)
            msg = f"✅  تم التنظيف — تم توفير {mb:.2f} MB"
            self._log(msg)
            self._ui(self.info_lbl.configure, text=msg, text_color=_C_OK)
            try:
                self.app.log(f"Cleanup: saved {mb:.2f} MB")
                self.app.notify_os("RoboVAI 🧹", msg)
            except Exception:
                pass
        except Exception as e:
            log.error(f"Clean failed: {e}", exc_info=True)
            self._ui(self.info_lbl.configure,
                     text=f"⚠️  خطأ أثناء التنظيف: {str(e)[:80]}",
                     text_color=_C_ERR)
        finally:
            def _done():
                self.progress.set(1)
                self._set_busy(False)
            self.after(0, _done)

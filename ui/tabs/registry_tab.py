import threading
import customtkinter as ctk
from tkinter import messagebox
from core.registry import scan_registry, clean_registry, backup_registry
from core.i18n import _

class RegistryTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.found_keys = []

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_registry_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        # --- Warning ---
        self.warn_frame = ctk.CTkFrame(self, fg_color="#3D1A1A", border_color="#E74C3C", border_width=1)
        self.warn_frame.pack(fill="x", padx=20, pady=5)
        self.warn_lbl = ctk.CTkLabel(self.warn_frame, text=_("reg_warn"), text_color="#E74C3C", justify="left")
        self.warn_lbl.pack(padx=10, pady=10, anchor="w")

        # --- Actions ---
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.pack(fill="x", padx=20, pady=15)

        self.btn_scan = ctk.CTkButton(self.action_frame, text=_("btn_scan_reg"), command=self.scan, fg_color="#F39C12", hover_color="#D68910", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_scan.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_clean = ctk.CTkButton(self.action_frame, text=_("btn_clean_reg"), command=self.clean, fg_color="#E74C3C", hover_color="#C0392B", state="disabled", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_clean.pack(side="left", fill="x", expand=True)

        # --- Progress ---
        self.info_lbl = ctk.CTkLabel(self, text=_("reg_info_default"), text_color="gray")
        self.info_lbl.pack(pady=10)

        self.progress = ctk.CTkProgressBar(self)
        self.progress.pack(fill="x", padx=20, pady=10)
        self.progress.set(0)

        # --- Results ---
        self.results_text = ctk.CTkTextbox(self, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.results_text.pack(fill="both", expand=True, padx=20, pady=10)

    def scan(self):
        if not self.app.admin_mode:
            messagebox.showerror("صلاحيات مطلوبة", "يرجى تفعيل وضع المسؤول من الإعدادات أولاً.")
            return

        self.btn_scan.configure(state="disabled")
        self.btn_clean.configure(state="disabled")
        self.info_lbl.configure(text=_("reg_scan_wait"), text_color="white")
        self.progress.set(0)
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        self.found_keys = []
        threading.Thread(target=self._scan_thread, daemon=True).start()

    def _scan_thread(self):
        self.found_keys = scan_registry(log_callback=self.app.log)

        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1)
        self.btn_scan.configure(state="normal")

        if self.found_keys:
            self.btn_clean.configure(state="normal")
            self.info_lbl.configure(text=_("reg_scan_success").format(count=len(self.found_keys)), text_color="#F39C12")
            report = _("reg_report_title").format(count=len(self.found_keys))
            for _, path in self.found_keys:
                report += f"  HKCU\\{path}\n"
            self._update_results(report)
        else:
            self.info_lbl.configure(text=_("reg_scan_fail"), text_color="green")
            self._update_results(_("reg_scan_fail"))

    def clean(self):
        if not self.found_keys:
            return
        if not messagebox.askyesno("تأكيد التنظيف", _("reg_clean_confirm").format(count=len(self.found_keys))):
            return

        self.btn_clean.configure(state="disabled")
        self.btn_scan.configure(state="disabled")
        self.info_lbl.configure(text=_("reg_clean_wait"), text_color="white")
        threading.Thread(target=self._clean_thread, daemon=True).start()

    def _clean_thread(self):
        # Backup first
        backup_ok, backup_info = backup_registry(log_callback=self.app.log)
        if not backup_ok:
            self.info_lbl.configure(text=_("reg_clean_fail"), text_color="red")
            self.btn_scan.configure(state="normal")
            return

        success, msg = clean_registry(self.found_keys, log_callback=self.app.log)
        self.btn_scan.configure(state="normal")
        color = "green" if success else "red"
        self.info_lbl.configure(text=msg, text_color=color)
        self.found_keys = []
        self._update_results(msg)
        messagebox.showinfo("تنبيه", msg)

    def _update_results(self, text):
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.insert("end", text)
        self.results_text.configure(state="disabled")

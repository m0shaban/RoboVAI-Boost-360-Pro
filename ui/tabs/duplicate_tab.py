import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from core.duplicates import find_duplicates, delete_duplicates
from core.utils import format_size
from core.i18n import _

class DuplicateTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.found_duplicates = {}

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_duplicate_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        # --- Controls ---
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.pack(fill="x", padx=20, pady=5)

        self.path_var = ctk.StringVar()
        self.entry = ctk.CTkEntry(self.control_frame, textvariable=self.path_var, placeholder_text=_("dup_placeholder"))
        self.entry.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=10)

        self.btn_browse = ctk.CTkButton(self.control_frame, text=_("btn_browse"), width=80, command=self.browse)
        self.btn_browse.pack(side="left", padx=(0, 10), pady=10)

        # --- Actions ---
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.pack(fill="x", padx=20, pady=10)

        self.btn_scan = ctk.CTkButton(self.action_frame, text=_("btn_scan_dup"), command=self.scan, fg_color="#F39C12", hover_color="#D68910", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_scan.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_delete = ctk.CTkButton(self.action_frame, text=_("btn_delete_dup"), command=self.delete, fg_color="#E74C3C", hover_color="#C0392B", state="disabled", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_delete.pack(side="left", fill="x", expand=True)

        # --- Progress ---
        self.info_lbl = ctk.CTkLabel(self, text=_("dup_info_default"), text_color="gray")
        self.info_lbl.pack(pady=10)

        self.progress = ctk.CTkProgressBar(self)
        self.progress.pack(fill="x", padx=20, pady=10)
        self.progress.set(0)

        # --- Results ---
        self.results_text = ctk.CTkTextbox(self, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.results_text.pack(fill="both", expand=True, padx=20, pady=10)

    def browse(self):
        path = filedialog.askdirectory()
        if path:
            self.path_var.set(path)

    def scan(self):
        path = self.path_var.get()
        if not path:
            messagebox.showerror(_("error_title"), _("error_no_path"))
            return

        self.btn_scan.configure(state="disabled")
        self.btn_delete.configure(state="disabled")
        self.info_lbl.configure(text=_("dup_scan_wait").format(path=path), text_color="white")
        self.progress.set(0)
        self.found_duplicates = {}
        threading.Thread(target=self._scan_thread, args=(path,), daemon=True).start()

    def _update_progress(self, current, total):
        if total > 0:
            self.progress.set(current / total)

    def _scan_thread(self, path):
        self.found_duplicates = find_duplicates(path, log_callback=self.app.log, progress_callback=self._update_progress)

        self.progress.set(1)
        self.btn_scan.configure(state="normal")

        if self.found_duplicates:
            total_groups = len(self.found_duplicates)
            total_files = sum(len(v) for v in self.found_duplicates.values())
            total_wasted = 0
            report = _("dup_report_title").format(groups=total_groups, files=total_files)

            for i, (h, paths) in enumerate(self.found_duplicates.items()):
                import os
                size = 0
                try:
                    size = os.path.getsize(paths[0])
                except:
                    pass
                wasted = size * (len(paths) - 1)
                total_wasted += wasted

                report += _("dup_report_group").format(i=i+1, size=format_size(size), extra=len(paths)-1)
                report += _("dup_report_keep").format(path=paths[0])
                for p in paths[1:]:
                    report += _("dup_report_del").format(path=p)
                report += "\n"

            self.info_lbl.configure(text=_("dup_scan_success").format(groups=total_groups, wasted=format_size(total_wasted)), text_color="#F39C12")
            self.btn_delete.configure(state="normal")
            self._update_results(report)
        else:
            self.info_lbl.configure(text=_("dup_scan_fail"), text_color="green")
            self._update_results(_("dup_scan_fail"))

    def delete(self):
        if not self.found_duplicates:
            return
        total_files = sum(len(v) - 1 for v in self.found_duplicates.values())
        if not messagebox.askyesno("تأكيد الحذف", _("dup_delete_confirm").format(count=total_files)):
            return

        self.btn_delete.configure(state="disabled")
        self.btn_scan.configure(state="disabled")
        self.info_lbl.configure(text="", text_color="white") # Text updated by delete thread
        threading.Thread(target=self._delete_thread, daemon=True).start()

    def _delete_thread(self):
        deleted, freed = delete_duplicates(self.found_duplicates, keep_first=True, log_callback=self.app.log)

        self.btn_scan.configure(state="normal")
        self.found_duplicates = {}
        msg = _("dup_delete_success").format(count=deleted, freed=format_size(freed))
        self.info_lbl.configure(text=msg, text_color="green")
        self._update_results(msg)
        messagebox.showinfo("نجاح", msg)

    def _update_results(self, text):
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.insert("end", text)
        self.results_text.configure(state="disabled")

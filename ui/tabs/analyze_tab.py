import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from core.analyzer import get_drive_info, analyze_path
from core.i18n import _

class AnalyzeTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_analyze_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        # --- Controls ---
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.pack(fill="x", padx=20, pady=5)
        
        self.path_var = ctk.StringVar()
        self.entry = ctk.CTkEntry(self.control_frame, textvariable=self.path_var, placeholder_text=_("analyze_placeholder"))
        self.entry.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=10)
        
        self.btn_browse = ctk.CTkButton(self.control_frame, text=_("btn_browse"), width=80, command=self.browse)
        self.btn_browse.pack(side="left", padx=(0, 10), pady=10)
        
        self.btn_start = ctk.CTkButton(self.control_frame, text=_("btn_start_analyze"), command=self.start)
        self.btn_start.pack(side="left", padx=10, pady=10)

        # --- Info & Progress ---
        self.info_lbl = ctk.CTkLabel(self, text="", text_color="gray")
        self.info_lbl.pack(anchor="w", padx=20, pady=(5, 0))
        
        self.progress = ctk.CTkProgressBar(self)
        self.progress.pack(fill="x", padx=20, pady=10)
        self.progress.set(0)

        # --- Results Area (Using Textbox as strict Grid/Treeview replacement in CTk) ---
        self.results_frame = ctk.CTkFrame(self)
        self.results_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.results_text = ctk.CTkTextbox(self.results_frame, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.results_text.pack(fill="both", expand=True, padx=5, pady=5)

    def browse(self):
        path = filedialog.askdirectory()
        if path:
            self.path_var.set(path)

    def start(self):
        path = self.path_var.get()
        if not path:
            messagebox.showerror(_("error_title"), _("error_no_path"))
            return
            
        self.btn_start.configure(state="disabled")
        self.progress.set(0)
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        
        self.info_lbl.configure(text=_("analyze_wait").format(path=path))
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.configure(state="disabled")
        
        threading.Thread(target=self._analyze_thread, args=(path,), daemon=True).start()

    def _update_progress(self, current, total, phase="folders"):
        # Not fully utilized due to deep nested nature, but we keep indeterminate for simplicity in UI
        pass
        
    def _format_size(self, d_size):
        if d_size >= 1024**3: return f"{d_size / (1024**3):.2f} GB"
        if d_size >= 1024**2: return f"{d_size / (1024**2):.2f} MB"
        if d_size >= 1024: return f"{d_size / 1024:.2f} KB"
        return f"{d_size} B"

    def _analyze_thread(self, path):
        drive_info = get_drive_info(path)
        
        results = analyze_path(path, log_callback=self.app.log)
        
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1)
        
        self.btn_start.configure(state="normal")
        
        if not results:
            self.info_lbl.configure(text=_("analyze_fail"))
            return
            
        d_info_str = ""
        if drive_info:
            d_info_str = f"{_('analyze_total')} {self._format_size(drive_info['total'])} | {_('analyze_used')} {self._format_size(drive_info['used'])} | {_('analyze_free')} {self._format_size(drive_info['free'])}\n\n"
        
        msg = _("analyze_success")
        self.info_lbl.configure(text=msg)
        self.app.notify_os("RoboVAI Boost 360", msg)
        
        # Build text report
        report = d_info_str
        report += f"{_('analyze_top_dirs')}\n"
        for p, s in results['top_dirs'][:15]:
            report += f"{self._format_size(s).ljust(10)} : {p}\n"
            
        report += f"\n{_('analyze_top_files')}\n"
        for p, s in results['top_files'][:15]:
            report += f"{self._format_size(s).ljust(10)} : {p}\n"
            
        report += f"\n{_('analyze_types')}\n"
        for t, s in results['type_distribution']:
            if s > 0:
                report += f"{t.ljust(15)} : {self._format_size(s)}\n"
                
        self.results_text.configure(state="normal")
        self.results_text.insert("end", report)
        self.results_text.configure(state="disabled")

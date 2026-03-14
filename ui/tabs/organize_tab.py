import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from core.organizer import scan_folder, organize_files
from core.undo import undo_last_action
from core.utils import get_available_drives
from core.i18n import _

class OrganizeTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.files_to_move = []

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_organize_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        # --- Control bar ---
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.pack(fill="x", padx=20, pady=5)
        
        self.path_var = ctk.StringVar()
        self.entry = ctk.CTkEntry(self.control_frame, textvariable=self.path_var, placeholder_text=_("org_placeholder"))
        self.entry.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=10)
        
        self.btn_browse = ctk.CTkButton(self.control_frame, text=_("btn_browse"), width=80, command=self.browse)
        self.btn_browse.pack(side="left", padx=(0, 10), pady=10)
        
        self.btn_scan = ctk.CTkButton(self.control_frame, text=_("btn_scan_folder"), command=self.scan, fg_color="#F39C12", hover_color="#D68910")
        self.btn_scan.pack(side="left", padx=10, pady=10)

        # --- Progress ---
        self.info_lbl = ctk.CTkLabel(self, text=_("org_info_default"), text_color="gray")
        self.info_lbl.pack(pady=(10, 5))
        
        self.progress = ctk.CTkProgressBar(self)
        self.progress.pack(fill="x", padx=20, pady=10)
        self.progress.set(0)

        # --- Backup Option ---
        self.backup_var = ctk.BooleanVar(value=True)
        self.chk_backup = ctk.CTkCheckBox(self, text=_("chk_auto_backup"), variable=self.backup_var)
        self.chk_backup.pack(pady=5, padx=20, anchor="w")

        # --- Action (Single Folder) ---
        self.action_btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_btn_frame.pack(fill="x", padx=20, pady=10)
        
        self.btn_start = ctk.CTkButton(self.action_btn_frame, text=_("btn_start_org"), command=self.start_organize, state="disabled", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_start.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.btn_undo = ctk.CTkButton(self.action_btn_frame, text=_("btn_undo"), command=self.undo, fg_color="#E74C3C", hover_color="#C0392B", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_undo.pack(side="right", fill="x", expand=True)

        # --- Organize All Partitions ---
        self.all_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.all_frame.pack(fill="x", padx=20, pady=5)
        
        self.lbl_all = ctk.CTkLabel(self.all_frame, text=_("org_all_title"), font=ctk.CTkFont(size=14, weight="bold"))
        self.lbl_all.pack(anchor="w")
        
        self.lbl_all_desc = ctk.CTkLabel(self.all_frame, text=_("org_all_desc"), text_color="gray")
        self.lbl_all_desc.pack(anchor="w", pady=(0, 10))
        
        self.btn_org_all = ctk.CTkButton(self.all_frame, text=_("btn_org_all"), command=self.organize_all_partitions, fg_color="#8E44AD", hover_color="#732D91", height=40)
        self.btn_org_all.pack(fill="x")

        # --- Dashboard/Preview ---
        self.preview_frame = ctk.CTkFrame(self)
        self.preview_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.preview_text = ctk.CTkTextbox(self.preview_frame, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.preview_text.pack(fill="both", expand=True, padx=5, pady=5)

    def browse(self):
        path = filedialog.askdirectory()
        if path:
            self.path_var.set(path)
            self.scan()

    def scan(self):
        path = self.path_var.get()
        if not path:
            messagebox.showerror("خطأ", _("error_no_path"))
            return
            
        self.btn_scan.configure(state="disabled")
        self.btn_start.configure(state="disabled")
        self.info_lbl.configure(text=_("org_scan_wait").format(path=path), text_color="white")
        self.files_to_move = []
        
        threading.Thread(target=self._scan_thread, args=(path,), daemon=True).start()

    def _scan_thread(self, path):
        self.files_to_move = scan_folder(path)
        
        self.btn_scan.configure(state="normal")
        
        if not self.files_to_move:
            self.info_lbl.configure(text=_("org_scan_fail"), text_color="red")
            self._update_preview(_("org_scan_fail_preview"))
            return
            
        self.info_lbl.configure(text=_("org_scan_success").format(count=len(self.files_to_move)), text_color="green")
        self.btn_start.configure(state="normal")
        
        # Build preview string
        preview_report = _("org_preview_title")
        preview_dict = {}
        for f in self.files_to_move:
            cat = f['category']
            preview_dict[cat] = preview_dict.get(cat, 0) + 1
            
        for cat, count in preview_dict.items():
            preview_report += f"[{cat}]: {count} file(s)\n"
            
        self._update_preview(preview_report)

    def _update_preview(self, text):
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("end", text)
        self.preview_text.configure(state="disabled")

    def start_organize(self):
        path = self.path_var.get()
        if not path or not self.files_to_move:
            return
            
        self.btn_start.configure(state="disabled")
        self.btn_scan.configure(state="disabled")
        self.progress.set(0)
        self.info_lbl.configure(text=_("org_organize_wait"), text_color="white")
        
        threading.Thread(target=self._organize_thread, args=(path,), daemon=True).start()

    def _update_progress(self, current, total):
        self.progress.set(current / total)

    def _organize_thread(self, path):
        moved = organize_files(self.files_to_move, path, backup=self.backup_var.get(), progress_callback=self._update_progress, log_callback=self.app.log)
        
        self.progress.set(1)
        self.btn_scan.configure(state="normal")
        
        msg = _("org_organize_done").format(count=moved)
        self.info_lbl.configure(text=msg, text_color="green")
        self.files_to_move = []
        self._update_preview(_("org_organized_preview"))
        self.app.log(f"Successfully moved {moved} files in {path}.")
        self.app.notify_os("RoboVAI Boost 360", msg)

    def organize_all_partitions(self):
        if messagebox.askyesno("تأكيد", _("org_all_confirm")):
            self.btn_org_all.configure(state="disabled")
            self.btn_scan.configure(state="disabled")
            self.btn_start.configure(state="disabled")
            self.info_lbl.configure(text=_("org_all_wait"), text_color="white")
            self.progress.set(0)
            self.progress.configure(mode="indeterminate")
            self.progress.start()
            threading.Thread(target=self._organize_all_thread, daemon=True).start()

    def _organize_all_thread(self):
        drives = get_available_drives()
        total_moved = 0
        
        for drive in drives:
            self.app.log(_("org_scan_drive").format(drive=drive))
            files_to_move = scan_folder(drive)
            if files_to_move:
                moved = organize_files(files_to_move, drive, backup=self.backup_var.get(), log_callback=self.app.log)
                total_moved += moved
                
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1)
        self.btn_org_all.configure(state="normal")
        self.btn_scan.configure(state="normal")
        
        self.info_lbl.configure(text=_("org_all_done").format(count=total_moved), text_color="green")
        self._update_preview(_("org_all_preview").format(count=total_moved))
        self.app.log(f"Finished organizing all partitions. Total files moved: {total_moved}.")
        
        msg = _("org_all_success").format(count=total_moved)
        self.app.notify_os("RoboVAI Boost 360", msg)
        messagebox.showinfo("نجاح", msg)

    def undo(self):
        if messagebox.askyesno("التراجع", _("org_undo_confirm")):
            self.btn_undo.configure(state="disabled")
            self.info_lbl.configure(text=_("org_undo_wait"), text_color="white")
            threading.Thread(target=self._undo_thread, daemon=True).start()

    def _undo_thread(self):
        success, msg = undo_last_action(log_callback=self.app.log)
        self.btn_undo.configure(state="normal")
        color = "green" if success else "red"
        self.info_lbl.configure(text=msg, text_color=color)
        messagebox.showinfo("تنبيه", msg)

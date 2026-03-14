import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from core.mover import move_program
from core.i18n import _

class MoverTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_mover_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        # --- Warning ---
        self.warn_frame = ctk.CTkFrame(self, fg_color="#3D1A1A", border_color="#E74C3C", border_width=1)
        self.warn_frame.pack(fill="x", padx=20, pady=5)
        
        self.warn_lbl = ctk.CTkLabel(self.warn_frame, text=_("mover_warn"), text_color="#E74C3C", justify="left")
        self.warn_lbl.pack(padx=10, pady=10, anchor="w")

        # --- Inputs ---
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.pack(fill="x", padx=20, pady=15)
        
        # Source
        self.src_lbl = ctk.CTkLabel(self.input_frame, text=_("mover_src_lbl"))
        self.src_lbl.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        
        self.src_var = ctk.StringVar()
        self.src_entry = ctk.CTkEntry(self.input_frame, textvariable=self.src_var, width=300)
        self.src_entry.grid(row=0, column=1, padx=10, pady=10, sticky="we")
        
        self.src_btn = ctk.CTkButton(self.input_frame, text=_("btn_browse"), width=80, command=lambda: self.src_var.set(filedialog.askdirectory()))
        self.src_btn.grid(row=0, column=2, padx=10, pady=10)
        
        # Destination
        self.dest_lbl = ctk.CTkLabel(self.input_frame, text=_("mover_dest_lbl"))
        self.dest_lbl.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        
        self.dest_var = ctk.StringVar()
        self.dest_entry = ctk.CTkEntry(self.input_frame, textvariable=self.dest_var, width=300)
        self.dest_entry.grid(row=1, column=1, padx=10, pady=10, sticky="we")
        
        self.dest_btn = ctk.CTkButton(self.input_frame, text=_("btn_browse"), width=80, command=lambda: self.dest_var.set(filedialog.askdirectory()))
        self.dest_btn.grid(row=1, column=2, padx=10, pady=10)
        
        self.input_frame.columnconfigure(1, weight=1)

        # --- Action ---
        self.btn_move = ctk.CTkButton(self, text=_("btn_move_app"), command=self.move, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_move.pack(pady=20, padx=20, fill="x")

        # --- Status ---
        self.status_lbl = ctk.CTkLabel(self, text="", text_color="gray")
        self.status_lbl.pack(pady=5)

    def move(self):
        if not is_pro_active():
            messagebox.showwarning("تنبيه", "عذراً، ميزة (App Mover) الحصرية متاحة فقط في النسخة المدفوعة (PRO).\nيرجى الترقية لإلغاء القفل.")
            return

        if not self.app.admin_mode:
            messagebox.showerror(_("admin_required"), _("admin_required_msg"))
            return
            
        src = self.src_var.get()
        dest = self.dest_var.get()
        
        if not src or not dest:
            self.status_lbl.configure(text=_("mover_fill_fields"), text_color="red")
            return
            
        if not messagebox.askyesno("تأكيد النقل", _("mover_confirm").format(src=src, dest=dest)):
            return
            
        self.btn_move.configure(state="disabled")
        self.status_lbl.configure(text=_("mover_wait"), text_color="white")
        
        threading.Thread(target=self._move_thread, args=(src, dest), daemon=True).start()

    def _move_thread(self, src, dest):
        success, msg = move_program(src, dest, log_callback=self.app.log)
        
        self.btn_move.configure(state="normal")
        if success:
            self.status_lbl.configure(text=msg, text_color="green")
            self.src_var.set("")
            self.dest_var.set("")
            messagebox.showinfo("نجاح", msg)
        else:
            self.status_lbl.configure(text=_("mover_fail"), text_color="red")
            messagebox.showerror("خطأ", msg)

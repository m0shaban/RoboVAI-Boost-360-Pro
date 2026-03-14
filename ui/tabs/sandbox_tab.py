import customtkinter as ctk
import os
from tkinter import filedialog, messagebox
from core.sandbox_manager import create_wsb_file, launch_sandbox
from core.i18n import _

class SandboxTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.mapped_folders = []

        # --- Grid Config ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Main Container ---
        self.container = ctk.CTkFrame(self, fg_color="#1E1E2A", corner_radius=15)
        self.container.grid(row=0, column=0, padx=30, pady=30, sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)

        # --- Header ---
        self.header_lbl = ctk.CTkLabel(self.container, text=_("tab_sandbox_title"), font=ctk.CTkFont(size=24, weight="bold"), text_color="#3498DB")
        self.header_lbl.grid(row=0, column=0, pady=(20, 5), padx=20, sticky="w")

        self.desc_lbl = ctk.CTkLabel(self.container, text=_("sandbox_desc"), font=ctk.CTkFont(size=14), text_color="gray", wraplength=500, justify="left")
        self.desc_lbl.grid(row=1, column=0, pady=(0, 20), padx=20, sticky="w")

        # --- Folders Section ---
        self.folders_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.folders_frame.grid(row=2, column=0, padx=20, sticky="nsew")
        self.folders_frame.grid_columnconfigure(0, weight=1)
        
        self.folders_lbl = ctk.CTkLabel(self.folders_frame, text=_("sandbox_map_folders"), font=ctk.CTkFont(size=14, weight="bold"))
        self.folders_lbl.grid(row=0, column=0, sticky="w", pady=(0, 10))

        # Add Folder Button
        self.btn_add = ctk.CTkButton(self.folders_frame, text=_("btn_add_folder"), fg_color="#2ECC71", hover_color="#27AE60", command=self.add_folder, width=150)
        self.btn_add.grid(row=0, column=1, sticky="e", pady=(0, 10))

        # Listbox for folders
        self.listbox = ctk.CTkTextbox(self.folders_frame, height=100, corner_radius=8, state="disabled")
        self.listbox.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
        
        # Clear/Remove Last
        self.btn_remove = ctk.CTkButton(self.folders_frame, text=_("btn_remove_folder"), fg_color="#E74C3C", hover_color="#C0392B", command=self.remove_last_folder, width=100)
        self.btn_remove.grid(row=2, column=1, sticky="e")

        # --- Options Section ---
        self.options_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.options_frame.grid(row=3, column=0, padx=20, pady=20, sticky="nsew")
        
        self.options_lbl = ctk.CTkLabel(self.options_frame, text=_("sandbox_options"), font=ctk.CTkFont(size=14, weight="bold"))
        self.options_lbl.grid(row=0, column=0, sticky="w", pady=(0, 10))
        
        self.network_var = ctk.StringVar(value="Enable")
        self.chk_net = ctk.CTkCheckBox(self.options_frame, text=_("chk_enable_network"), variable=self.network_var, onvalue="Enable", offvalue="Disable")
        self.chk_net.grid(row=1, column=0, sticky="w", pady=5)
        
        self.vgpu_var = ctk.StringVar(value="Disable")
        self.chk_vgpu = ctk.CTkCheckBox(self.options_frame, text=_("chk_enable_vgpu"), variable=self.vgpu_var, onvalue="Enable", offvalue="Disable")
        self.chk_vgpu.grid(row=2, column=0, sticky="w", pady=5)

        # --- Launch Button ---
        self.btn_launch = ctk.CTkButton(self.container, text=_("btn_launch_sandbox"), height=45, font=ctk.CTkFont(size=16, weight="bold"), command=self.generate_and_launch)
        self.btn_launch.grid(row=4, column=0, pady=30, padx=20, sticky="ew")

    def update_listbox(self):
        self.listbox.configure(state="normal")
        self.listbox.delete("1.0", "end")
        for i, f in enumerate(self.mapped_folders):
            self.listbox.insert("end", f"{i+1}. {f['HostFolder']} (Read-Only: {f['ReadOnly']})\n")
        self.listbox.configure(state="disabled")

    def add_folder(self):
        folder = filedialog.askdirectory(title="Choose a folder to share with Sandbox")
        if folder:
            self.mapped_folders.append({
                "HostFolder": os.path.normpath(folder),
                "ReadOnly": "false" # Keeping it writable inside sandbox can be useful, but isolated anyway
            })
            self.update_listbox()

    def remove_last_folder(self):
        if self.mapped_folders:
            self.mapped_folders.pop()
            self.update_listbox()

    def generate_and_launch(self):
        wsb_path = os.path.join(os.getenv('TEMP'), "RoboVAI_Sandbox.wsb")
        
        try:
            create_wsb_file(
                output_path=wsb_path,
                vgpu=self.vgpu_var.get(),
                networking=self.network_var.get(),
                mapped_folders=self.mapped_folders
            )
            
            success, msg = launch_sandbox(wsb_path)
            self.app.log(msg)
            if not success:
               messagebox.showerror("Sandbox Error", msg + "\n\nMake sure Windows Sandbox is installed via Optional Features.") 
        except Exception as e:
            self.app.log(f"Sandbox WSB creation failed: {e}")
            messagebox.showerror("Error", f"Failed to create WSB file: {e}")

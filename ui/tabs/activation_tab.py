import customtkinter as ctk
import webbrowser
from core.licensing import check_license_status, apply_license_key, get_machine_id
from core.i18n import _
from ui.theme import _GLB_FONT

class ActivationTab(ctk.CTkFrame):
    def __init__(self, parent, main_app):
        super().__init__(parent, fg_color="transparent")
        self.main_app = main_app
        
        # Grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Main Container
        self.container = ctk.CTkFrame(self, fg_color="#1E1E2A", corner_radius=15)
        self.container.grid(row=0, column=0, padx=40, pady=40, sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)

        # Title
        self.title_lbl = ctk.CTkLabel(self.container, text=_("tab_activation_title"), font=ctk.CTkFont(family=_GLB_FONT, size=24, weight="bold"))
        self.title_lbl.grid(row=0, column=0, pady=(30, 10))

        # Status Label
        self.status_lbl = ctk.CTkLabel(self.container, text="", font=ctk.CTkFont(family=_GLB_FONT, size=16))
        self.status_lbl.grid(row=1, column=0, pady=(0, 20))

        # Machine ID Section
        self.machine_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.machine_frame.grid(row=2, column=0, pady=10)
        
        self.machine_lbl = ctk.CTkLabel(self.machine_frame, text=_("act_machine_id_lbl"), font=ctk.CTkFont(family=_GLB_FONT, size=14))
        self.machine_lbl.grid(row=0, column=1, padx=10)
        
        self.machine_id_var = ctk.StringVar(value=get_machine_id())
        self.machine_entry = ctk.CTkEntry(self.machine_frame, textvariable=self.machine_id_var, state="readonly", width=250, justify="center")
        self.machine_entry.grid(row=0, column=0, padx=5)

        # Copy Machine ID Button
        self.copy_btn = ctk.CTkButton(self.container, text=_("btn_act_copy"), width=150, command=self.copy_machine_id)
        self.copy_btn.grid(row=3, column=0, pady=(5, 30))

        # Instructions
        self.inst_lbl = ctk.CTkLabel(self.container, text=_("act_instructions"), font=ctk.CTkFont(family=_GLB_FONT, size=13), text_color="gray")
        self.inst_lbl.grid(row=4, column=0, pady=(0, 10))
        
        self.whatsapp_btn = ctk.CTkButton(self.container, text=_("btn_act_whatsapp"), fg_color="#25D366", hover_color="#128C7E", 
                                          text_color="white", anchor="center", font=ctk.CTkFont(weight="bold"), command=self.open_whatsapp)
        self.whatsapp_btn.grid(row=5, column=0, pady=(0, 30))

        # Activation Code Entry
        self.code_lbl = ctk.CTkLabel(self.container, text=_("act_code_lbl"), font=ctk.CTkFont(family=_GLB_FONT, size=14))
        self.code_lbl.grid(row=6, column=0, pady=(10, 5))
        
        self.code_entry = ctk.CTkEntry(self.container, width=350, justify="center", placeholder_text=_("act_placeholder"))
        self.code_entry.grid(row=7, column=0, pady=(0, 15))

        # Activate Button
        self.activate_btn = ctk.CTkButton(self.container, text=_("btn_act_submit"), fg_color="#3498DB", hover_color="#2980B9", font=ctk.CTkFont(weight="bold"), command=self.apply_code)
        self.activate_btn.grid(row=8, column=0, pady=(0, 20))

        # Result Label
        self.result_lbl = ctk.CTkLabel(self.container, text="", font=ctk.CTkFont(family=_GLB_FONT, size=14))
        self.result_lbl.grid(row=9, column=0, pady=10)

        self.refresh_status()

    def refresh_status(self):
        status = check_license_status()
        self.machine_id_var.set(status['machine_id'])
        
        mode = status['mode']
        if mode == 'licensed':
            self.status_lbl.configure(text=status['message'], text_color="#2ECC71") # Green
            self.code_entry.configure(state="disabled")
            self.activate_btn.configure(state="disabled")
        elif mode == 'trial':
            self.status_lbl.configure(text=status['message'], text_color="#F39C12") # Orange
        else: # expired
            self.status_lbl.configure(text=status['message'], text_color="#E74C3C") # Red

    def copy_machine_id(self):
        self.main_app.clipboard_clear()
        self.main_app.clipboard_append(self.machine_id_var.get())
        self.main_app.update()
        self.main_app.log("Machine ID copied to clipboard.")

    def open_whatsapp(self):
        # Replace with the actual WhatsApp number
        phone = "+201234567890" # User should replace this
        text = f"مرحباً، أود شراء تفعيل للبرنامج. \nمعرف الجهاز الخاص بي هو:\n{self.machine_id_var.get()}"
        url = f"https://wa.me/{phone}?text={webbrowser.quote(text)}"
        webbrowser.open(url)

    def apply_code(self):
        code = self.code_entry.get().strip()
        if not code:
            self.result_lbl.configure(text=_("act_enter_code"), text_color="#F39C12")
            return
            
        success, message = apply_license_key(code)
        
        if success:
            self.result_lbl.configure(text=message, text_color="#2ECC71")
            self.main_app.log("Activation successful.")
            self.refresh_status()
            # Also tell the main app to refresh menus if needed
            self.main_app.update_activation_ui()
        else:
            self.result_lbl.configure(text=_("act_fail_prefix").format(msg=message), text_color="#E74C3C")
            self.main_app.log(f"Activation failed: {message}")

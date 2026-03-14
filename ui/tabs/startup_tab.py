import threading
import customtkinter as ctk
from tkinter import messagebox
from core.startup import get_startup_items, disable_startup_item
from core.i18n import _

class StartupTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.startup_items = []

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_startup_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        self.desc_lbl = ctk.CTkLabel(self, text=_("startup_desc"), text_color="gray")
        self.desc_lbl.pack(padx=20, anchor="w")

        # --- Actions ---
        self.btn_refresh = ctk.CTkButton(self, text=_("btn_refresh_startup"), command=self.refresh, height=40, font=ctk.CTkFont(size=14, weight="bold"), fg_color="#3498DB", hover_color="#2980B9")
        self.btn_refresh.pack(padx=20, pady=15, fill="x")

        # --- Info ---
        self.info_lbl = ctk.CTkLabel(self, text=_("startup_info_default"), text_color="gray")
        self.info_lbl.pack(pady=5)

        # --- Scrollable list ---
        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text=_("startup_list_title"))
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.scroll_frame.columnconfigure(0, weight=1)

        self.item_widgets = []

    def refresh(self):
        self.btn_refresh.configure(state="disabled")
        self.info_lbl.configure(text=_("startup_refresh_wait"), text_color="white")
        threading.Thread(target=self._refresh_thread, daemon=True).start()

    def _refresh_thread(self):
        self.startup_items = get_startup_items(log_callback=self.app.log)
        self.btn_refresh.configure(state="normal")
        self.info_lbl.configure(text=_("startup_refresh_success").format(count=len(self.startup_items)), text_color="green")
        # Update UI on main thread
        self.after(0, self._build_list)

    def _build_list(self):
        # Clear old widgets
        for w in self.item_widgets:
            w.destroy()
        self.item_widgets.clear()

        for i, item in enumerate(self.startup_items):
            row_frame = ctk.CTkFrame(self.scroll_frame, fg_color=("#2C2C2C" if i % 2 == 0 else "#1E1E1E"), corner_radius=8)
            row_frame.grid(row=i, column=0, sticky="ew", padx=5, pady=3)
            row_frame.columnconfigure(1, weight=1)

            name_lbl = ctk.CTkLabel(row_frame, text=item['name'], font=ctk.CTkFont(size=13, weight="bold"), anchor="w")
            name_lbl.grid(row=0, column=0, padx=10, pady=(8, 0), sticky="w")

            loc_lbl = ctk.CTkLabel(row_frame, text=f"📍 {item['location']}", font=ctk.CTkFont(size=11), text_color="gray", anchor="w")
            loc_lbl.grid(row=1, column=0, padx=10, pady=(0, 2), sticky="w")

            cmd_lbl = ctk.CTkLabel(row_frame, text=item['command'][:80], font=ctk.CTkFont(size=10), text_color="#888", anchor="w")
            cmd_lbl.grid(row=2, column=0, columnspan=2, padx=10, pady=(0, 8), sticky="w")

            btn_disable = ctk.CTkButton(row_frame, text=_("btn_disable_startup"), width=70, fg_color="#E74C3C", hover_color="#C0392B",
                                        command=lambda idx=i: self.disable_item(idx))
            btn_disable.grid(row=0, column=1, rowspan=2, padx=10, pady=8, sticky="e")

            self.item_widgets.append(row_frame)

    def disable_item(self, index):
        item = self.startup_items[index]
        if messagebox.askyesno("تأكيد", _("startup_disable_confirm").format(name=item['name'], cmd=item['command'][:100])):
            success, msg = disable_startup_item(item, log_callback=self.app.log)
            if success:
                self.info_lbl.configure(text=msg, text_color="green")
                self.refresh()  # Reload list
            else:
                self.info_lbl.configure(text=msg, text_color="red")
            messagebox.showinfo("تنبيه", msg)

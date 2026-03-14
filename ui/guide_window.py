import customtkinter as ctk
from core.i18n import _

class GuideWindow(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        
        self.title(_("btn_user_guide"))
        self.geometry("600x500")
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.lbl_title = ctk.CTkLabel(self, text=_("btn_user_guide"), font=ctk.CTkFont(size=20, weight="bold"))
        self.lbl_title.grid(row=0, column=0, pady=20, padx=20, sticky="w")

        # Scrollable textbox
        self.textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(size=14))
        self.textbox.grid(row=1, column=0, pady=(0, 20), padx=20, sticky="nsew")

        guide_content = """# RoboVAI Boost 360 Pro - 

1. (Home):
   -  
   -  (Quick Scan)  (Deep Clean).

2.  (Organize):
   -  .
   -  .

3.  (Cleanup):
   -  (Temp)  .
   -  .

4.  (Browser):
   -  .

5.  (Analyze):
   -  .

6.  (Duplicates):
   -  .

7.  (App Mover):
   -  C  (Junction)  .
   - : .

8.  (Settings):
   -  .
   -  (Run in background) .
   - .

 RoboVAI Boost 360 Pro!"""
        
        self.textbox.insert("0.0", guide_content)
        self.textbox.configure(state="disabled")

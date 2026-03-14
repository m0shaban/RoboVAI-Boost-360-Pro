import customtkinter as ctk
from PIL import Image
import os
import sys

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

class SplashScreen(ctk.CTkToplevel):
    def __init__(self, master, duration=2500, callback=None):
        super().__init__(master)
        self.callback = callback
        
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color="#10131A")
        
        # Center the splash screen
        window_width = 400
        window_height = 300
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        center_x = int(screen_width/2 - window_width/2)
        center_y = int(screen_height/2 - window_height/2)
        
        self.geometry(f"{window_width}x{window_height}+{center_x}+{center_y}")
        
        try:
            logo_path = resource_path("robovai boost.png")
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                self.logo_img = ctk.CTkImage(light_image=img, dark_image=img, size=(120, 120))
                self.logo_lbl = ctk.CTkLabel(self, image=self.logo_img, text="")
                self.logo_lbl.pack(expand=True, pady=(40, 0))
        except:
            pass

        self.title_lbl = ctk.CTkLabel(self, text="RoboVAI Boost 360 Pro", font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"))
        self.title_lbl.pack(pady=(10, 5))

        self.subtitle_lbl = ctk.CTkLabel(self, text="Initializing core components...", font=ctk.CTkFont(size=12), text_color="gray")
        self.subtitle_lbl.pack(pady=(0, 20))
        
        self.progress = ctk.CTkProgressBar(self, width=250, height=4, progress_color="#2ECC71")
        self.progress.pack(pady=10)
        self.progress.set(0)
        
        self.update_progress()
        
        # Destroy and call main after duration
        self.after(duration, self.finish)

    def update_progress(self):
        current = self.progress.get()
        if current < 1.0:
            self.progress.set(current + 0.05)
            self.after(100, self.update_progress)

    def finish(self):
        self.destroy()
        if self.callback:
            self.callback()

import os
import sys
import threading
import webbrowser
from datetime import datetime

import customtkinter as ctk
import pystray
from PIL import Image

# ── Crash safety: install before anything else ────────────────────────────────
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.logger import (
    get_logger,
    install_global_exception_handler,
    install_thread_exception_handler,
)

install_global_exception_handler()
install_thread_exception_handler()
log = get_logger("robovai.main")
log.info("RoboVAI Boost 360 Pro starting up...")


from core.auth import load_config
from core.i18n import get_text as _
from core.i18n import init_i18n, is_rtl

# Init language early
config = load_config()
init_i18n(config.get('lang', 'ar'))

from core.licensing import check_license_status
from ui.tabs.activation_tab import ActivationTab
from ui.tabs.ai_tab import AITab
from ui.tabs.analyze_tab import AnalyzeTab
from ui.tabs.browser_tab import BrowserTab
from ui.tabs.clean_tab import CleanTab
from ui.tabs.duplicate_tab import DuplicateTab
from ui.tabs.home_tab import HomeTab
from ui.tabs.mover_tab import MoverTab
from ui.tabs.organize_tab import OrganizeTab
from ui.tabs.registry_tab import RegistryTab
from ui.tabs.sandbox_tab import SandboxTab
from ui.tabs.settings_tab import SettingsTab
from ui.tabs.startup_tab import StartupTab

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ── Global Arabic-capable font ─────────────────────────────────────────────
import tkinter.font as tkfont

import ui.theme as theme
from ui.theme import _GLB_FONT


def _apply_global_fonts(root_widget):
    """
    Load Cairo TTF files into CustomTkinter's font registry and detect
    which font family to use globally.

    ⚠️  We do NOT touch TkDefaultFont / TkTextFont etc. because Tk stores
    multi-word family names (e.g. "Segoe UI") as a plain string. When Tcl
    later parses that string it sees:
        word-0 = "Segoe"  → family
        word-1 = "UI"     → expected integer size → TclError ✗
    CustomTkinter manages its own font objects via CTkFont; those work fine.
    """
    try:
        cairo_reg = resource_path("assets/Cairo-Regular.ttf")
        cairo_bld = resource_path("assets/Cairo-Bold.ttf")

        if os.path.exists(cairo_reg):
            ctk.FontManager.load_font(cairo_reg)
        if os.path.exists(cairo_bld):
            ctk.FontManager.load_font(cairo_bld)

        available = set(tkfont.families(root_widget))
        if "Cairo" in available:
            theme._GLB_FONT = "Cairo"
        elif "Segoe UI" in available:
            theme._GLB_FONT = "Segoe UI"
        else:
            theme._GLB_FONT = "Arial"

    except Exception:
        pass



def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(_("app_title"))
        self.geometry("1000x700")
        self.minsize(800, 600)
        
        # Set App Window Icon Logo
        try:
            icon_path = resource_path("icon.ico")
            self.iconbitmap(icon_path)
        except:
            pass

        # Apply Arabic-capable font globally
        _apply_global_fonts(self)
        
        # System Tray logic
        self.protocol('WM_DELETE_WINDOW', self.hide_window)
        self.tray_icon = None
        
        # State
        self.admin_mode = False
        self.widget_window = None

        # --- Dark Titlebar (Windows 10/11) ---
        self.apply_dark_titlebar()

        # Hide main window initially for splash screen
        self.withdraw()

        # --- Dynamic Layout for RTL/LTR ---
        sidebar_col = 1 if is_rtl() else 0
        main_col = 0 if is_rtl() else 1

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(main_col, weight=1) # Main Frame Content
        self.grid_columnconfigure(sidebar_col, weight=0, minsize=260) # Sidebar

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkScrollableFrame(self, width=260, corner_radius=0, fg_color="#10131A")
        self.sidebar_frame.grid(row=0, column=sidebar_col, sticky="nsew")
        self.sidebar_frame.grid_columnconfigure(0, weight=1)

        # Sidebar Logo Image
        try:
            logo_path = resource_path("robovai boost.png")
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                self.sidebar_logo_img = ctk.CTkImage(light_image=img, dark_image=img, size=(110, 110))
                self.sidebar_logo_lbl = ctk.CTkLabel(self.sidebar_frame, image=self.sidebar_logo_img, text="")
                self.sidebar_logo_lbl.grid(row=0, column=0, padx=20, pady=(30, 10))
        except:
            pass

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="RoboVAI\nBoost 360", font=ctk.CTkFont(family=_GLB_FONT, size=22, weight="bold"))
        self.logo_label.grid(row=1, column=0, padx=20, pady=(0, 20))

        # Sidebar Navigation Buttons
        self.nav_buttons = []
        nav_items = [
            (_("nav_home"), 2, self.show_home),
            (_("nav_organize"), 3, self.show_organize),
            (_("nav_cleanup"), 4, self.show_clean),
            (_("nav_browser"), 5, self.show_browser),
            (_("nav_analyze"), 6, self.show_analyze),
            (_("nav_duplicates"), 7, self.show_duplicates),
            (_("nav_registry"), 8, self.show_registry),
            (_("nav_startup"), 9, self.show_startup),
            (_("nav_mover"), 10, self.show_mover),
            (_("nav_ai"), 11, self.show_ai),
            (_("nav_sandbox"), 12, self.show_sandbox),
            (_("nav_settings"), 13, self.show_settings),
            (_("nav_activation"), 14, self.show_activation),
        ]
        for text, row, cmd in nav_items:
            btn = self.create_nav_button(text, row, cmd)
            self.nav_buttons.append(btn)

        # Bottom of sidebar (Branding)
        self.brand_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.brand_frame.grid(row=15, column=0, pady=(15, 8), sticky="s")
        
        self.brand_lbl = ctk.CTkLabel(self.brand_frame, text=_("developed_by"), font=ctk.CTkFont(family=_GLB_FONT, size=11), text_color="gray")
        self.brand_lbl.grid(row=0, column=0)
        
        self.company_btn = ctk.CTkButton(self.brand_frame, text="RoboVAI.tech", fg_color="transparent", text_color="#2ECC71", hover_color="#27AE60", font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold"), width=120, command=self.open_website)
        self.company_btn.grid(row=1, column=0)

        self.bot_btn = ctk.CTkButton(self.brand_frame, text="@robovainova_bot", fg_color="transparent", text_color="#3498DB", hover_color="#2980B9", font=ctk.CTkFont(family=_GLB_FONT, size=12), width=140, command=self.open_telegram)
        self.bot_btn.grid(row=2, column=0)

        # --- Main Content Area ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=15, fg_color="#181B26")
        self.main_frame.grid(row=0, column=main_col, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Main content logo badge (top-right / top-left in RTL)
        try:
            main_logo_path = resource_path("robovai boost.png")
            if os.path.exists(main_logo_path):
                main_logo_img = Image.open(main_logo_path)
                self.main_logo_image = ctk.CTkImage(
                    light_image=main_logo_img,
                    dark_image=main_logo_img,
                    size=(42, 42)
                )
                self.main_logo_badge = ctk.CTkLabel(
                    self.main_frame,
                    image=self.main_logo_image,
                    text="",
                    fg_color="transparent"
                )
                if is_rtl():
                    self.main_logo_badge.place(x=12, y=12, anchor="nw")
                else:
                    self.main_logo_badge.place(relx=1.0, x=-12, y=12, anchor="ne")
        except Exception:
            pass

        # Init all Tabs
        self.frames = {}
        tab_classes = [
            (HomeTab, "home"),
            (OrganizeTab, "organize"),
            (CleanTab, "clean"),
            (BrowserTab, "browser"),
            (AnalyzeTab, "analyze"),
            (DuplicateTab, "duplicates"),
            (RegistryTab, "registry"),
            (StartupTab, "startup"),
            (MoverTab, "mover"),
            (AITab, "ai"),
            (SandboxTab, "sandbox"),
            (SettingsTab, "settings"),
            (ActivationTab, "activation"),
        ]
        for F, name in tab_classes:
            try:
                frame = F(self.main_frame, self)
                self.frames[name] = frame
            except Exception as e:
                log.error(f"Tab '{name}' failed to initialize: {e}", exc_info=True)
                # Create a polite error placeholder so the rest of the app still works
                err_frame = ctk.CTkFrame(self.main_frame, corner_radius=0, fg_color="transparent")
                ctk.CTkLabel(
                    err_frame,
                    text=f"⚠️  تعذّر تحميل هذا التبويب\n({name})\n\n{str(e)[:120]}",
                    font=ctk.CTkFont(family=_GLB_FONT, size=14),
                    text_color="#E74C3C",
                    justify="center"
                ).place(relx=0.5, rely=0.5, anchor="center")
                self.frames[name] = err_frame


        # --- Log Console (Bottom) ---
        self.log_frame = ctk.CTkFrame(self, height=130, corner_radius=0, fg_color="#0D1017")
        self.log_frame.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.log_frame.grid_propagate(False)
        self.log_frame.grid_columnconfigure(0, weight=1)
        self.log_frame.grid_rowconfigure(1, weight=1)

        log_anchor = "e" if is_rtl() else "w"
        self.log_title = ctk.CTkLabel(self.log_frame, text=_("log_title"), font=ctk.CTkFont(family=_GLB_FONT, size=14, weight="bold"), anchor=log_anchor)
        self.log_title.grid(row=0, column=0, sticky=log_anchor, padx=15, pady=(8, 0))

        self.log_text = ctk.CTkTextbox(self.log_frame, font=ctk.CTkFont(family="Consolas", size=12), text_color="#00FFAA", fg_color="#11151E", corner_radius=8)
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=(5, 10))
        self.log_text.configure(state="disabled")

        # Initialize Default View
        self.show_home()
        self.log(_("app_loaded", app_name="RoboVAI Boost 360 Pro v3.0"))
        
        # Check License
        self.check_activation_on_startup()
        
        # Check Widget
        self.update_widget_visibility()

    def check_activation_on_startup(self):
        status = check_license_status()
        self.log(f"License Status: {status['message']}")
        
        # Update Activation button color based on status
        if status['is_active']:
            self.nav_buttons[11].configure(text_color="#2ECC71" if status['mode'] == 'licensed' else "#F39C12")
        else:
            self.nav_buttons[11].configure(text_color="#E74C3C")
            # Force show Activation tab if inactive
            self.show_activation()

    def update_activation_ui(self):
        self.check_activation_on_startup()

    def create_nav_button(self, text, row, command):
        anchor_val = "e" if is_rtl() else "w"
        btn = ctk.CTkButton(self.sidebar_frame, text=text, fg_color="transparent", 
                            text_color="gray80", hover_color="#2A3245",
                            corner_radius=10, anchor=anchor_val, font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), command=command)
        btn.grid(row=row, column=0, sticky="ew", padx=15, pady=4)
        return btn

    def reset_nav_buttons(self):
        for btn in self.nav_buttons:
            btn.configure(fg_color="transparent", text_color="gray80")

    def select_nav_button(self, btn):
        self.reset_nav_buttons()
        btn.configure(fg_color="#3B82F6", text_color="#FFFFFF")

    def show_frame(self, name):
        for frame_name, frame in self.frames.items():
            if frame_name == name:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()

    def show_home(self):         self.select_nav_button(self.nav_buttons[0]); self.show_frame("home")
    def show_organize(self):     self.select_nav_button(self.nav_buttons[1]); self.show_frame("organize")
    def show_clean(self):        self.select_nav_button(self.nav_buttons[2]); self.show_frame("clean")
    def show_browser(self):      self.select_nav_button(self.nav_buttons[3]); self.show_frame("browser")
    def show_analyze(self):      self.select_nav_button(self.nav_buttons[4]); self.show_frame("analyze")
    def show_duplicates(self):   self.select_nav_button(self.nav_buttons[5]); self.show_frame("duplicates")
    def show_registry(self):     self.select_nav_button(self.nav_buttons[6]); self.show_frame("registry")
    def show_startup(self):      self.select_nav_button(self.nav_buttons[7]); self.show_frame("startup")
    def show_mover(self):        self.select_nav_button(self.nav_buttons[8]); self.show_frame("mover")
    def show_ai(self):           self.select_nav_button(self.nav_buttons[9]); self.show_frame("ai")
    def show_sandbox(self):      self.select_nav_button(self.nav_buttons[10]); self.show_frame("sandbox")
    def show_settings(self):     self.select_nav_button(self.nav_buttons[11]); self.show_frame("settings")
    def show_activation(self):   self.select_nav_button(self.nav_buttons[12]); self.show_frame("activation")

    def log(self, message):
        """Add a timestamped message to the system log."""
        timestamp = datetime.now().strftime("[%H:%M:%S]")
        formatted_msg = f"{timestamp} {message}\n"
        
        self.log_text.configure(state="normal")
        self.log_text.insert("end", formatted_msg)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
        self.update_idletasks()

    def finish_splash(self):
        self.deiconify()
        
    def notify_os(self, title, msg):
        """Show native Windows 10/11 toast notification"""
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            # Run in thread to prevent blocking the GUI
            import threading
            threading.Thread(target=toaster.show_toast, args=(title, msg), kwargs={"icon_path": "icon.ico", "duration": 5, "threaded": True}, daemon=True).start()
        except:
            pass # Fallback if library is not installed

    def apply_dark_titlebar(self):
        """Force Windows to use a dark titlebar matching the theme."""
        try:
            import ctypes
            # DWMWA_USE_IMMERSIVE_DARK_MODE is 20 in newer Windows 10/11 builds
            HWND = ctypes.windll.user32.GetParent(self.winfo_id())
            value = ctypes.c_int(2)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(HWND, 20, ctypes.byref(value), ctypes.sizeof(value))
        except:
            pass

    def open_website(self):
        webbrowser.open("https://robovai.tech")
        
    def open_telegram(self):
        webbrowser.open("https://t.me/robovainova_bot")

    def update_widget_visibility(self):
        from ui.widget import FloatingWidget
        config = load_config()
        if config.get('show_widget', False):
            if not self.widget_window or not self.widget_window.winfo_exists():
                self.widget_window = FloatingWidget(self)
                self.widget_window.update_stats()
            else:
                self.widget_window.deiconify()
        else:
            if self.widget_window and self.widget_window.winfo_exists():
                self.widget_window.withdraw()

    # --- System Tray Methods ---
    def hide_window(self):
        """Hide window and show system tray icon if enabled."""
        config = load_config()
        if config.get('run_in_background', True):
            self.withdraw()
            if not self.tray_icon:
                self.show_tray_icon()
        else:
            self.destroy()

    def show_tray_icon(self):
        """Setup and run the system tray icon in a separate thread."""
        try:
            icon_path = resource_path("icon.ico")
            if os.path.exists(icon_path):
                image = Image.open(icon_path)
            else:
                image = Image.new('RGB', (64, 64), color=(46, 204, 113))
        except:
            image = Image.new('RGB', (64, 64), color=(46, 204, 113))

        menu = pystray.Menu(
            pystray.MenuItem('Show Tracker', self.restore_window),
            pystray.MenuItem('Exit', self.quit_app)
        )
        self.tray_icon = pystray.Icon("RoboVAI_Organizer", image, "RoboVAI Boost 360", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def restore_window(self, icon, item):
        """Restore window from system tray."""
        self.tray_icon.stop()
        self.tray_icon = None
        self.after(0, self.deiconify)

    def quit_app(self, icon, item):
        """Exit the application completely."""
        self.tray_icon.stop()
        self.after(0, self.destroy)

if __name__ == "__main__":
    from ui.splash import SplashScreen
    app = App()
    splash = SplashScreen(app, duration=2500, callback=app.finish_splash)
    app.mainloop()

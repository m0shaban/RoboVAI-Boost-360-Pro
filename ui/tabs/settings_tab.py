import os
import sys
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

from core.auth import (
    activate_license,
    get_user_groq_api_key,
    is_admin_password_set,
    is_byok_active,
    is_pro_active,
    load_config,
    save_config,
    set_admin_password,
    set_groq_api_key,
    verify_admin_password,
)
from core.i18n import _
from ui.theme import _GLB_FONT


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, relative_path)


class SettingsTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance

        # --- Title (fixed, not inside scroll) ---
        title_bar = ctk.CTkFrame(self, fg_color="transparent")
        title_bar.pack(fill="x", padx=20, pady=(20, 5))
        try:
            logo_path = resource_path("robovai boost.png")
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                self.settings_logo_img = ctk.CTkImage(light_image=img, dark_image=img, size=(38, 38))
                ctk.CTkLabel(title_bar, image=self.settings_logo_img, text="").pack(anchor="w", pady=(0, 6))
        except Exception:
            pass
        ctk.CTkLabel(title_bar, text=_(
            "tab_settings_title"), font=ctk.CTkFont(family=_GLB_FONT, size=24, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(title_bar, text="إدارة جميع إعدادات التطبيق والذكاء الاصطناعي والترخيص",
                     font=ctk.CTkFont(family=_GLB_FONT, size=12), text_color="gray").pack(anchor="w")

        # ── Scrollable content ──────────────────────────────────────────────
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=10, pady=5)

        self._build_license_banner()
        self._build_language_section()
        self._build_theme_section()
        self._build_groq_section()
        self._build_pro_license_section()
        self._build_admin_section()
        self._build_behavior_section()

    # ── Sections ────────────────────────────────────────────────────────────

    def _make_section(self, title, subtitle=None, icon=""):
        frame = ctk.CTkFrame(self.scroll, corner_radius=12)
        frame.pack(fill="x", padx=5, pady=8)
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(header, text=f"{icon}  {title}",
                     font=ctk.CTkFont(family=_GLB_FONT, size=15, weight="bold")).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(header, text=subtitle, font=ctk.CTkFont(family=_GLB_FONT, size=11),
                         text_color="gray").pack(anchor="w")
        sep = ctk.CTkFrame(frame, height=1, fg_color=("#CCCCCC", "#333333"))
        sep.pack(fill="x", padx=14, pady=(0, 8))
        return frame

    def _build_license_banner(self):
        """Top banner showing PRO / Free status."""
        if is_pro_active():
            bg = "#1A3A2A"
            txt = "✅  نسخة PRO مفعّلة — جميع الميزات متاحة بلا حدود!"
            color = "#2ECC71"
        else:
            bg = "#2A1A0A"
            txt = "🔒  النسخة المجانية — الذكاء الاصطناعي محدود بـ 50 رسالة. فعّل PRO لفتح كل شيء."
            color = "#F39C12"

        banner = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=10)
        banner.pack(fill="x", padx=5, pady=(0, 4))
        ctk.CTkLabel(banner, text=txt, font=ctk.CTkFont(
            size=12, weight="bold"), text_color=color).pack(pady=10, padx=14, anchor="w")

    def _build_language_section(self):
        frame = self._make_section(_(
            "settings_language"), _(
            "settings_language_desc"), "🌐")
        current_lang = load_config().get('lang', 'ar')
        lang_display = "العربية" if current_lang == "ar" else "English"
        self.lang_menu = ctk.CTkOptionMenu(
            frame, values=["العربية", "English"], command=self.change_language)
        self.lang_menu.set(lang_display)
        self.lang_menu.pack(anchor="w", padx=14, pady=(0, 12))

    def _build_theme_section(self):
        frame = self._make_section("المظهر", "اختر مظهر التطبيق", "🎨")
        self.theme_menu = ctk.CTkOptionMenu(
            frame,
            values=[_("theme_dark"), _("theme_light"), _("theme_system")],
            command=self.change_theme)
        self.theme_menu.set(_("theme_dark"))
        self.theme_menu.pack(anchor="w", padx=14, pady=(0, 12))

    def _build_groq_section(self):
        frame = self._make_section(
            "Groq AI — مفتاح API الخاص بك",
            "اختياري: أدخل مفتاحك لتحصل على استخدام غير محدود (BYOK)",
            "🤖")

        # Status indicator
        if is_byok_active():
            status_text = "🟢  مفتاح BYOK مفعّل — استخدام غير محدود"
            status_color = "#2ECC71"
        else:
            status_text = "🟡  تستخدم مفاتيح النظام المدمجة — 50 رسالة مجانية"
            status_color = "#F39C12"

        self.groq_status_lbl = ctk.CTkLabel(
            frame, text=status_text,
            font=ctk.CTkFont(family=_GLB_FONT, size=11, weight="bold"),
            text_color=status_color)
        self.groq_status_lbl.pack(anchor="w", padx=14, pady=(0, 6))

        self.groq_entry = ctk.CTkEntry(
            frame,
            placeholder_text=_("settings_groq_placeholder"),
            show="*", height=38)
        self.groq_entry.pack(fill="x", padx=14, pady=(0, 6))

        saved_key = get_user_groq_api_key()
        if saved_key:
            self.groq_entry.insert(0, saved_key)

        btn_row = ctk.CTkFrame(frame, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=(0, 12))
        ctk.CTkButton(btn_row, text="💾  " + _("settings_groq_save"),
                      command=self.save_groq_key, width=140).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_row, text="🗑  مسح المفتاح",
                      fg_color="#C0392B", hover_color="#922B21",
                      command=self.clear_groq_key, width=120).pack(side="left")

    def _build_pro_license_section(self):
        frame = self._make_section(
            "ترخيص RoboVAI PRO",
            "فعّل نسختك المدفوعة للوصول لكل الميزات",
            "🏆")

        if is_pro_active():
            ctk.CTkLabel(frame,
                         text="✅  النسخة المدفوعة PRO مفعّلة — شكراً لدعمك!",
                         font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold"),
                         text_color="#2ECC71").pack(anchor="w", padx=14, pady=(0, 12))
        else:
            # Pricing cards
            pricing_frame = ctk.CTkFrame(frame, fg_color="transparent")
            pricing_frame.pack(fill="x", padx=14, pady=(0, 10))

            plans = [
                ("🆓 مجاني", "Free", "50 رسالة ذكاء\nتنظيف أساسي\nتشخيص بسيط", "#555555"),
                ("⚡ PRO", "$9.99/شهر", "ذكاء غير محدود\nكل الميزات\nنقل التطبيقات", "#2980B9"),
                ("👑 مدى الحياة", "$49.99", "دفع مرة واحدة\nكل التحديثات مجاناً\nدعم أولوية", "#8E44AD"),
            ]
            for name, price, features, color in plans:
                card = ctk.CTkFrame(pricing_frame, fg_color=color, corner_radius=10)
                card.pack(side="left", expand=True, fill="both", padx=4)
                ctk.CTkLabel(card, text=name, font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold")).pack(pady=(10, 2))
                ctk.CTkLabel(card, text=price, font=ctk.CTkFont(family=_GLB_FONT, size=16, weight="bold"),
                             text_color="#FFD700").pack()
                ctk.CTkLabel(card, text=features, font=ctk.CTkFont(family=_GLB_FONT, size=10),
                             justify="center").pack(pady=(4, 10))

            # Key entry + button
            ctk.CTkLabel(frame, text="لديك مفتاح تفعيل؟ أدخله هنا:",
                         font=ctk.CTkFont(family=_GLB_FONT, size=12)).pack(anchor="w", padx=14)
            self.license_entry = ctk.CTkEntry(
                frame, placeholder_text="ROBO-VAI-PRO-XXXXXXXXXX", height=38)
            self.license_entry.pack(fill="x", padx=14, pady=6)
            ctk.CTkButton(
                frame,
                text="🔑  تفعيل PRO الآن",
                fg_color="#F39C12", hover_color="#D68910",
                font=ctk.CTkFont(weight="bold"),
                command=self.activate_pro, height=38).pack(anchor="w", padx=14, pady=(0, 12))

    def _build_admin_section(self):
        frame = self._make_section(
            _("settings_admin_title"), None, "🔐")
        self.admin_status_lbl = ctk.CTkLabel(
            frame,
            text=_("settings_admin_status_off"),
            text_color="red", font=ctk.CTkFont(family=_GLB_FONT, size=11))
        self.admin_status_lbl.pack(anchor="w", padx=14, pady=(0, 4))
        self.pass_entry = ctk.CTkEntry(
            frame, placeholder_text=_("settings_admin_placeholder"),
            show="*", height=38)
        self.pass_entry.pack(fill="x", padx=14, pady=(0, 6))
        self.btn_action = ctk.CTkButton(
            frame, text=_("settings_admin_btn_activate"),
            command=self.handle_admin_action)
        self.btn_action.pack(anchor="w", padx=14, pady=(0, 12))

    def _build_behavior_section(self):
        frame = self._make_section("سلوك التطبيق", "خيارات التشغيل التلقائي والويدجت", "⚙️")
        config = load_config()
        self.run_bg_var = ctk.BooleanVar(value=config.get('run_in_background', True))
        self.run_startup_var = ctk.BooleanVar(value=config.get('run_on_startup', False))
        self.show_widget_var = ctk.BooleanVar(value=config.get('show_widget', False))

        ctk.CTkSwitch(frame, text=_("settings_run_in_background"),
                      variable=self.run_bg_var,
                      command=self.save_action_settings).pack(anchor="w", padx=14, pady=(0, 6))
        ctk.CTkSwitch(frame, text=_("settings_run_on_startup"),
                      variable=self.run_startup_var,
                      command=self.save_action_settings).pack(anchor="w", padx=14, pady=(0, 6))
        ctk.CTkSwitch(frame, text=_("settings_show_widget"),
                      variable=self.show_widget_var,
                      command=self.save_action_settings).pack(anchor="w", padx=14, pady=(0, 6))

        ctk.CTkButton(frame, text="📖  " + _("btn_user_guide"),
                      command=self.open_user_guide).pack(anchor="w", padx=14, pady=(6, 12))

    # ── Actions ─────────────────────────────────────────────────────────────

    def save_groq_key(self):
        key = self.groq_entry.get().strip()
        if key:
            set_groq_api_key(key)
            self.groq_status_lbl.configure(
                text="🟢  مفتاح BYOK مفعّل — استخدام غير محدود",
                text_color="#2ECC71")
            messagebox.showinfo("تم الحفظ ✅", "تم حفظ مفتاح Groq API الخاص بك بنجاح!\nالذكاء الاصطناعي الآن بلا حدود. 🚀")
        else:
            messagebox.showwarning("تنبيه", _("settings_warn_no_pass"))

    def clear_groq_key(self):
        set_groq_api_key("")
        self.groq_entry.delete(0, "end")
        self.groq_status_lbl.configure(
            text="🟡  تستخدم مفاتيح النظام المدمجة — 50 رسالة مجانية",
            text_color="#F39C12")
        messagebox.showinfo("تم المسح", "تم حذف مفتاحك الخاص. سيتم استخدام المفاتيح المدمجة.")

    def activate_pro(self):
        key = self.license_entry.get().strip()
        if activate_license(key):
            messagebox.showinfo(
                "تم التفعيل! 🎉",
                "تهانينا! تم تفعيل نسخة PRO بنجاح!\nجميع الميزات أصبحت متاحة الآن.\n\nيُفضل إعادة تشغيل البرنامج.")
            self.license_entry.configure(state="disabled")
        else:
            messagebox.showerror("خطأ", "مفتاح التفعيل غير صحيح.\n\nInvalid License Key.\nتأكد من نسخ المفتاح كاملاً بدون مسافات.")

    def open_user_guide(self):
        from ui.guide_window import GuideWindow
        guide = GuideWindow(self)
        guide.focus()

    def save_action_settings(self):
        import sys

        from core.startup import disable_startup_item, enable_startup_item
        config = load_config()
        config['run_in_background'] = self.run_bg_var.get()
        config['run_on_startup'] = self.run_startup_var.get()
        config['show_widget'] = self.show_widget_var.get()
        save_config(config)
        if self.run_startup_var.get():
            enable_startup_item("RoboVAI Boost 360", sys.argv[0])
        else:
            disable_startup_item({'hkey': 2147483649,
                                  'path': r"Software\Microsoft\Windows\CurrentVersion\Run",
                                  'name': "RoboVAI Boost 360"})
        if hasattr(self.app, 'update_widget_visibility'):
            self.app.update_widget_visibility()

    def change_language(self, choice):
        new_lang = "ar" if choice == "العربية" else "en"
        config = load_config()
        if config.get('lang') != new_lang:
            config['lang'] = new_lang
            save_config(config)
            messagebox.showinfo("Restart Required",
                                "تغيير اللغة يحتاج لإعادة تشغيل البرنامج.\nLanguage change requires a restart.")

    def handle_admin_action(self):
        pwd = self.pass_entry.get()
        if not pwd:
            messagebox.showwarning("تنبيه", _("settings_warn_no_pass"))
            return
        if not is_admin_password_set():
            set_admin_password(pwd)
            self.app.admin_mode = True
            self.admin_status_lbl.configure(
                text=_("settings_admin_status_on_set"), text_color="#2ECC71")
            self.btn_action.configure(
                text=_("settings_admin_btn_logout"), command=self.logout_admin)
            self.pass_entry.delete(0, 'end')
            messagebox.showinfo("نجاح ✅", _("settings_pass_set_success"))
        else:
            if verify_admin_password(pwd):
                self.app.admin_mode = True
                self.admin_status_lbl.configure(
                    text=_("settings_admin_status_on_login"), text_color="#2ECC71")
                self.btn_action.configure(
                    text=_("settings_admin_btn_logout"), command=self.logout_admin)
                self.pass_entry.delete(0, 'end')
                messagebox.showinfo("نجاح ✅", _("settings_login_success"))
            else:
                messagebox.showerror("خطأ ❌", _("settings_wrong_pass"))

    def logout_admin(self):
        self.app.admin_mode = False
        self.admin_status_lbl.configure(
            text=_("settings_admin_status_off"), text_color="red")
        self.btn_action.configure(
            text=_("settings_admin_btn_login"), command=self.handle_admin_action)
        messagebox.showinfo("تنبيه", _("settings_logout_msg"))

    def change_theme(self, new_theme):
        if new_theme == _("theme_light"):
            val = "Light"
        elif new_theme == _("theme_system"):
            val = "System"
        else:
            val = "Dark"
        ctk.set_appearance_mode(val)

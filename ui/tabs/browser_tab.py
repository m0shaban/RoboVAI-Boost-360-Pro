import threading
import customtkinter as ctk
from tkinter import messagebox
from core.browser_cleaner import scan_browser_cache, clean_browser_cache
from core.utils import format_size
from core.i18n import _

class BrowserTab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance
        self.scan_results = {}

        # --- Title ---
        self.title_lbl = ctk.CTkLabel(self, text=_("tab_browser_title"), font=ctk.CTkFont(size=24, weight="bold"))
        self.title_lbl.pack(pady=20, padx=20, anchor="w")

        self.desc_lbl = ctk.CTkLabel(self, text=_("browser_desc"), text_color="gray")
        self.desc_lbl.pack(padx=20, anchor="w")

        # --- Options ---
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.pack(fill="x", padx=20, pady=10)

        self.chk_chrome = ctk.CTkCheckBox(self.options_frame, text="Google Chrome")
        self.chk_chrome.pack(anchor="w", padx=20, pady=8)
        self.chk_chrome.select()

        self.chk_edge = ctk.CTkCheckBox(self.options_frame, text="Microsoft Edge")
        self.chk_edge.pack(anchor="w", padx=20, pady=8)
        self.chk_edge.select()

        self.chk_firefox = ctk.CTkCheckBox(self.options_frame, text="Mozilla Firefox")
        self.chk_firefox.pack(anchor="w", padx=20, pady=8)
        self.chk_firefox.select()

        self.chk_cookies = ctk.CTkCheckBox(self.options_frame, text=_("chk_cookies"), text_color="#E74C3C")
        self.chk_cookies.pack(anchor="w", padx=20, pady=8)

        # --- Actions ---
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.pack(fill="x", padx=20, pady=10)

        self.btn_scan = ctk.CTkButton(self.action_frame, text=_("btn_scan_cache"), command=self.scan, fg_color="#F39C12", hover_color="#D68910", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_scan.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_clean = ctk.CTkButton(self.action_frame, text=_("btn_start_clean"), command=self.clean, fg_color="#E74C3C", hover_color="#C0392B", state="disabled", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_clean.pack(side="left", fill="x", expand=True)

        # --- Progress ---
        self.info_lbl = ctk.CTkLabel(self, text="", text_color="gray")
        self.info_lbl.pack(pady=10)

        self.progress = ctk.CTkProgressBar(self)
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.set(0)

        # --- Results ---
        self.results_text = ctk.CTkTextbox(self, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.results_text.pack(fill="both", expand=True, padx=20, pady=10)

    def _get_selected_browsers(self):
        browsers = []
        if self.chk_chrome.get(): browsers.append("Google Chrome")
        if self.chk_edge.get(): browsers.append("Microsoft Edge")
        if self.chk_firefox.get(): browsers.append("Mozilla Firefox")
        return browsers

    def scan(self):
        self.btn_scan.configure(state="disabled")
        self.btn_clean.configure(state="disabled")
        self.info_lbl.configure(text="جاري فحص المتصفحات...", text_color="white")
        self.progress.set(0)
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        threading.Thread(target=self._scan_thread, daemon=True).start()

    def _scan_thread(self):
        self.scan_results = scan_browser_cache(log_callback=self.app.log)

        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1)
        self.btn_scan.configure(state="normal")

        if self.scan_results:
            total = sum(v['total_size'] for v in self.scan_results.values())
            self.info_lbl.configure(text=f"إجمالي الكاش: {format_size(total)}", text_color="#F39C12")
            self.btn_clean.configure(state="normal")

            report = "--- نتائج فحص المتصفحات ---\n\n"
            for browser, data in self.scan_results.items():
                report += f"🌐 {browser}: {format_size(data['total_size'])}\n"
                for detail_name, detail_size in data['details']:
                    report += f"   📁 {detail_name}: {format_size(detail_size)}\n"
                report += "\n"
            self._update_results(report)
        else:
            self.info_lbl.configure(text="لم يتم العثور على كاش متصفحات.", text_color="green")
            self._update_results("لا توجد بيانات كاش للتنظيف.")

    def clean(self):
        browsers = self._get_selected_browsers()
        if not browsers:
            messagebox.showinfo("تنبيه", "يرجى تحديد متصفح واحد على الأقل.")
            return

        cookies = self.chk_cookies.get()
        cookie_warn = "\n⚠️ سيتم حذف الكوكيز أيضاً!" if cookies else ""
        if not messagebox.askyesno("تأكيد", f"سيتم تنظيف كاش: {', '.join(browsers)}{cookie_warn}\n\nيُفضل إغلاق المتصفحات أولاً. هل تريد المتابعة؟"):
            return

        self.btn_clean.configure(state="disabled")
        self.btn_scan.configure(state="disabled")
        self.info_lbl.configure(text="جاري التنظيف...", text_color="white")
        threading.Thread(target=self._clean_thread, args=(browsers, cookies), daemon=True).start()

    def _clean_thread(self, browsers, cookies):
        freed = clean_browser_cache(browsers, clean_cache=True, clean_cookies=cookies, log_callback=self.app.log)

        self.btn_scan.configure(state="normal")
        self.btn_clean.configure(state="disabled")
        msg = f"تم التنظيف بنجاح! تم توفير {format_size(freed)}."
        self.info_lbl.configure(text=msg, text_color="green")
        self._update_results(msg)
        self.app.log(f"Browser cleanup freed {format_size(freed)}.")
        messagebox.showinfo("نجاح", msg)

    def _update_results(self, text):
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.insert("end", text)
        self.results_text.configure(state="disabled")

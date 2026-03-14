"""
AI Chat Tab — RoboVAI Boost 360 Pro
Interactive chat interface with Groq AI, credit display, and store shortcut.
"""
import threading
import customtkinter as ctk
from tkinter import messagebox
from ui.theme import _GLB_FONT
from core.i18n import _, is_rtl


class AITab(ctk.CTkFrame):
    def __init__(self, master, app_instance):
        super().__init__(master, corner_radius=0, fg_color="transparent")
        self.app = app_instance

        # ── Top bar ──────────────────────────────────────────────────────
        top = ctk.CTkFrame(self, fg_color="#0A1628", corner_radius=0)
        top.pack(fill="x")

        left = ctk.CTkFrame(top, fg_color="transparent")
        left.pack(side="left", padx=16, pady=12)

        ctk.CTkLabel(left,
                     text="🤖  المساعد الذكي RoboVAI",
                     font=ctk.CTkFont(family=_GLB_FONT, size=22, weight="bold"),
                     text_color="#00C9A7").pack(anchor="w")
        ctk.CTkLabel(left,
                     text="اسألني أي شيء أو اطلب مني تنفيذ أوامر على جهازك",
                     font=ctk.CTkFont(family=_GLB_FONT, size=11),
                     text_color="#7F8EA3").pack(anchor="w")

        right = ctk.CTkFrame(top, fg_color="transparent")
        right.pack(side="right", padx=16, pady=12)

        # Credit display
        self.credit_lbl = ctk.CTkLabel(
            right, text="",
            font=ctk.CTkFont(family=_GLB_FONT, size=12, weight="bold"))
        self.credit_lbl.pack(anchor="e", pady=(0, 4))

        # Store button
        ctk.CTkButton(
            right,
            text="💳  شحن الرصيد",
            width=130, height=30,
            fg_color="#F39C12", hover_color="#D68910",
            text_color="#000000",
            font=ctk.CTkFont(family=_GLB_FONT, size=11, weight="bold"),
            command=self._open_store).pack(anchor="e")

        self.update_credit_display()

        # ── Quick action buttons ─────────────────────────────────────────
        qbar = ctk.CTkFrame(self, fg_color="transparent")
        qbar.pack(fill="x", padx=16, pady=(12, 4))

        actions = [
            ("🧠 تشخيص سريع", "#8E44AD", "#732D91",
             "قم بعمل فحص تشخيصي سريع لحالة النظام وأخبرني بالنتائج."),
            ("🧹 تنظيف الآن",  "#2980B9", "#1A6FAA",
             "قم بتنظيف الملفات المؤقتة وأخبرني بحجم ما تم توفيره."),
            ("⚡ تسريع الرام", "#27AE60", "#1E8449",
             "أغلق أثقل برنامج يستهلك الرام لتسريع الجهاز الآن."),
            ("📊 تقرير النظام", "#C0392B", "#922B21",
             "أعطني تقريراً شاملاً عن CPU والرام والأقراص وحالة الإنترنت."),
        ]

        for label, fg, hover, prompt in actions:
            ctk.CTkButton(qbar,
                          text=label,
                          fg_color=fg, hover_color=hover,
                          font=ctk.CTkFont(family=_GLB_FONT, size=11, weight="bold"),
                          height=34,
                          command=lambda p=prompt: self._quick_send(p)
                          ).pack(side="left", padx=4)

        # ── Chat display ──────────────────────────────────────────────────
        self.chat_display = ctk.CTkTextbox(
            self,
            state="disabled",
            font=ctk.CTkFont(family="Consolas", size=13),
            corner_radius=10,
            border_color="#1F2937",
            border_width=1,
            wrap="word")
        self.chat_display.pack(fill="both", expand=True, padx=16, pady=(8, 0))

        self.chat_display.tag_config("user",   foreground="#34C759")
        self.chat_display.tag_config("ai",     foreground="#5AC8FA")
        self.chat_display.tag_config("error",  foreground="#FF3B30")
        self.chat_display.tag_config("system", foreground="#A0AEC0")

        self._append_message("system",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            " RoboVAI AI Agent — جاهز للمساعدة\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
        self._append_message("ai",
            "مرحباً! أنا RoboVAI 🤖 مساعدك الذكي لتحسين أداء الجهاز.\n\n"
            "يمكنك أن تأمرني بـ:\n"
            "  • تنظيف الملفات المؤقتة\n"
            "  • تشخيص أداء النظام\n"
            "  • إغلاق البرامج الثقيلة\n"
            "  • أو أي سؤال تقني آخر!\n\n"
            "اضغط على أحد الأزرار السريعة أعلاه أو اكتب رسالتك 👇")

        # ── Input row ─────────────────────────────────────────────────────
        inp = ctk.CTkFrame(self, fg_color="#0A1628", corner_radius=0)
        inp.pack(fill="x", pady=(8, 0))

        inner = ctk.CTkFrame(inp, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=10)

        self.msg_entry = ctk.CTkEntry(
            inner,
            placeholder_text="اكتب رسالتك هنا... (اضغط Enter للإرسال)",
            font=ctk.CTkFont(family=_GLB_FONT, size=13),
            height=40,
            corner_radius=20,
            border_color="#1F2937")
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        self.btn_send = ctk.CTkButton(
            inner,
            text="إرسال ➤",
            width=100, height=40,
            corner_radius=20,
            fg_color="#00C9A7", hover_color="#00A88E",
            text_color="#000000",
            font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold"),
            command=self.send_message)
        self.btn_send.pack(side="right")

    # ── Display helpers ──────────────────────────────────────────────────────

    def update_credit_display(self):
        from core.auth import get_ai_credits, is_byok_active
        if is_byok_active():
            self.credit_lbl.configure(
                text="∞  BYOK — غير محدود 🚀",
                text_color="#00C9A7")
        else:
            c = get_ai_credits()
            if c <= 0:
                color = "#E74C3C"
                txt   = "⚠️  انتهى الرصيد — اشحن الآن"
            elif c <= 10:
                color = "#E74C3C"
                txt   = f"🔴  {c} رسائل متبقية"
            elif c <= 30:
                color = "#F39C12"
                txt   = f"🟡  {c} رسائل متبقية"
            else:
                color = "#00C9A7"
                txt   = f"🟢  {c} رسائل متبقية"
            self.credit_lbl.configure(text=txt, text_color=color)

    def _append_message(self, sender: str, text: str):
        self.chat_display.configure(state="normal")
        if sender == "user":
            prefix = "\n👤  أنت:\n"
        elif sender == "ai":
            prefix = "\n🤖  RoboVAI:\n"
        elif sender == "system":
            prefix = ""
        else:
            prefix = "\n⚠️  System:\n"
        self.chat_display.insert("end", f"{prefix}{text}\n", sender)
        self.chat_display.see("end")
        self.chat_display.configure(state="disabled")

    # ── Actions ─────────────────────────────────────────────────────────────

    def _open_store(self):
        from ui.store import StoreDialog
        StoreDialog(self)

    def _quick_send(self, prompt: str):
        self.msg_entry.delete(0, "end")
        self.msg_entry.insert(0, prompt)
        self.send_message()

    def send_message(self):
        msg = self.msg_entry.get().strip()
        if not msg:
            return
        self._append_message("user", msg)
        self.msg_entry.delete(0, "end")
        self.btn_send.configure(state="disabled", text="⏳ ...")
        threading.Thread(target=self._process_ai_response, args=(msg,), daemon=True).start()

    def _process_ai_response(self, msg: str):
        try:
            from core.ai_agent import AIAgent
            if not hasattr(self.app, 'ai_agent'):
                self.app.ai_agent = AIAgent(self.app)
            response = self.app.ai_agent.chat(msg)
            if response.get("error"):
                self._append_message("error", response["content"])
                # Auto-open store if credits exhausted
                if response.get("credits") == 0:
                    self.after(500, self._open_store)
            else:
                self._append_message("ai", response["content"])
        except Exception as e:
            self._append_message("error", f"فشل الاتصال بالذكاء الاصطناعي: {str(e)}")
        finally:
            self.btn_send.configure(state="normal", text="إرسال ➤")
            self.update_credit_display()

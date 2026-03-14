"""
AI Credit Store — RoboVAI Boost 360 Pro
Competitive pricing for AI credit top-ups (pay-as-you-go model).
Lifetime PRO includes a one-time gift, not recurring credits.
"""
import customtkinter as ctk
from tkinter import messagebox
from ui.theme import _GLB_FONT
from core.auth import get_ai_credits, load_config, save_config, is_pro_active


# ── Pricing Data ────────────────────────────────────────────────────────────
# Each pack: (emoji, name, credits, price_usd, price_egp, badge, color, popular)
CREDIT_PACKS = [
    ("🌱", "Starter",   100,  "$0.99",  "17 ج",  "", "#2A5C45", False),
    ("⚡", "Basic",     300,  "$1.99",  "35 ج",  "الأرخص لكل رصيد", "#1A3D6B", False),
    ("🔥", "Popular",   750,  "$3.99",  "70 ج",  "🏆 الأكثر طلباً", "#6B2FA0", True),
    ("💎", "Pro Pack",  1800, "$7.99",  "140 ج", "⚡ توفير 45%",  "#7B341E", False),
    ("🚀", "Mega",      5000, "$17.99", "320 ج", "💰 توفير 55%",  "#0B3D5E", False),
]

# Lifetime PRO gift (one-time bonus on activation, not a recurring pack)
LIFETIME_GIFT_CREDITS = 2000

# Separator — PRO subscription plans for context
PRO_PLANS = [
    ("⭐", "Pro شهري",   "$4.99",  "89 ج/شهر", "ذكاء غير محدود + كل الميزات",  "#1E3A5F"),
    ("👑", "Pro سنوي",   "$39.99", "699 ج/سنة", "توفير 33% — الأفضل قيمةً",    "#3D1265"),
    ("🏆", "مدى الحياة", "$89.99", "1,599 ج",   f"دفعة واحدة + هدية {LIFETIME_GIFT_CREDITS:,} رصيد", "#1A3D30"),
]


class StoreDialog(ctk.CTkToplevel):
    """Full-screen store pop-up."""

    def __init__(self, master):
        super().__init__(master)
        self.title("🛒 متجر RoboVAI — الرصيد والباقات")
        self.geometry("700x620")
        self.resizable(False, False)
        self.grab_set()
        self._center()

        # ── Header ─────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#0A1628", corner_radius=0)
        hdr.pack(fill="x")

        ctk.CTkLabel(hdr, text="🤖 شحن رصيد الذكاء الاصطناعي",
                     font=ctk.CTkFont(family=_GLB_FONT, size=22, weight="bold"),
                     text_color="#00C9A7").pack(pady=(18, 2))
        ctk.CTkLabel(hdr, text="ادفع مرة واحدة — لا اشتراك — الرصيد لا تنتهي صلاحيته",
                     font=ctk.CTkFont(family=_GLB_FONT, size=12),
                     text_color="#7F8EA3").pack(pady=(0, 14))

        # Current credits badge
        credits = get_ai_credits()
        badge_color = "#E74C3C" if credits <= 10 else ("#F39C12" if credits <= 50 else "#00C9A7")
        ctk.CTkLabel(hdr, text=f"رصيدك الحالي: {credits:,} رسالة",
                     font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold"),
                     text_color=badge_color).pack(pady=(0, 16))

        # ── Tabs ─────────────────────────────────────────────────────
        self.tab = ctk.CTkTabview(self, height=460)
        self.tab.pack(fill="both", expand=True, padx=16, pady=10)
        self.tab.add("💳 شحن الرصيد")
        self.tab.add("🏆 باقات PRO")

        self._build_credit_tab(self.tab.tab("💳 شحن الرصيد"))
        self._build_pro_tab(self.tab.tab("🏆 باقات PRO"))

        # ── Footer ─────────────────────────────────────────────────────
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=16, pady=(0, 12))
        ctk.CTkLabel(footer,
                     text="🔒 جميع المعاملات آمنة ومشفرة   |   ✅ رصيد لا تنتهي صلاحيته   |   📧 support@robovai.tech",
                     font=ctk.CTkFont(family=_GLB_FONT, size=9),
                     text_color="#4A5568").pack()

    # ── Credit Packs Tab ────────────────────────────────────────────────────
    def _build_credit_tab(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(scroll,
                     text="اختر الباقة الأنسب لك — الرصيد لا ينتهي وتستطيع شحنه في أي وقت",
                     font=ctk.CTkFont(family=_GLB_FONT, size=11),
                     text_color="#7F8EA3").pack(pady=(8, 10))

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x", padx=4)
        grid.columnconfigure((0, 1), weight=1)

        for i, (emoji, name, credits, price, price_egp, badge, color, popular) in enumerate(CREDIT_PACKS):
            row, col = divmod(i, 2)
            self._credit_card(grid, emoji, name, credits, price, price_egp, badge, color, popular, row, col)

        # Value note
        note_frame = ctk.CTkFrame(scroll, fg_color="#1A1A2E", corner_radius=10)
        note_frame.pack(fill="x", padx=4, pady=12)
        ctk.CTkLabel(note_frame,
                     text="💡 كل رسالة = 1 رصيد  •  كل أمر أداة (تنظيف / تشخيص) = 1 رصيد\n"
                          "رصيد BYOK: إذا أضفت مفتاح Groq الخاص بك في الإعدادات → استخدام غير محدود مجاناً",
                     font=ctk.CTkFont(family=_GLB_FONT, size=10),
                     text_color="#A0AEC0", justify="center").pack(pady=10)

    def _credit_card(self, parent, emoji, name, credits, price, price_egp, badge, color, popular, row, col):
        border = "#F39C12" if popular else color
        card = ctk.CTkFrame(parent, fg_color=color, corner_radius=14,
                            border_width=2 if popular else 1,
                            border_color=border)
        card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

        if popular:
            ctk.CTkLabel(card, text="⭐ الأكثر طلباً",
                         font=ctk.CTkFont(family=_GLB_FONT, size=9, weight="bold"),
                         fg_color="#F39C12", corner_radius=6,
                         text_color="#000000").pack(pady=(6, 0), padx=10, anchor="e")

        ctk.CTkLabel(card, text=emoji,
                     font=ctk.CTkFont(size=30)).pack(pady=(10 if not popular else 6, 0))

        ctk.CTkLabel(card, text=name,
                     font=ctk.CTkFont(family=_GLB_FONT, size=14, weight="bold")).pack()

        ctk.CTkLabel(card, text=f"{credits:,} رسالة",
                     font=ctk.CTkFont(family=_GLB_FONT, size=20, weight="bold"),
                     text_color="#00C9A7").pack(pady=(4, 0))

        # Price row
        prow = ctk.CTkFrame(card, fg_color="transparent")
        prow.pack()
        ctk.CTkLabel(prow, text=price,
                     font=ctk.CTkFont(family=_GLB_FONT, size=16, weight="bold")).pack(side="left", padx=2)
        ctk.CTkLabel(prow, text=f"/ {price_egp}",
                     font=ctk.CTkFont(family=_GLB_FONT, size=11),
                     text_color="#A0AEC0").pack(side="left")

        if badge:
            ctk.CTkLabel(card, text=badge,
                         font=ctk.CTkFont(family=_GLB_FONT, size=10),
                         text_color="#FFD700").pack(pady=(2, 0))

        # Per-credit cost note
        ppc = float(price.replace("$", "")) / credits * 100
        ctk.CTkLabel(card, text=f"{ppc:.2f}¢ / رسالة",
                     font=ctk.CTkFont(family=_GLB_FONT, size=9),
                     text_color="#A0AEC0").pack()

        ctk.CTkButton(card,
                      text=f"شراء {credits:,} رصيد",
                      fg_color="#00C9A7", hover_color="#00A88E",
                      text_color="#000000",
                      font=ctk.CTkFont(family=_GLB_FONT, size=11, weight="bold"),
                      height=32, corner_radius=8,
                      command=lambda c=credits, n=name: self._buy_credits(c, n)
                      ).pack(fill="x", padx=10, pady=(8, 12))

    # ── PRO Plans Tab ────────────────────────────────────────────────────────
    def _build_pro_tab(self, parent):
        ctk.CTkLabel(parent,
                     text="باقات PRO تفتح جميع الميزات المتقدمة",
                     font=ctk.CTkFont(family=_GLB_FONT, size=12),
                     text_color="#7F8EA3").pack(pady=(10, 14))

        # Already pro?
        if is_pro_active():
            ctk.CTkLabel(parent,
                         text="✅  أنت تستخدم نسخة PRO بالفعل!\nشكراً لدعمك لـ RoboVAI 🙏",
                         font=ctk.CTkFont(family=_GLB_FONT, size=16, weight="bold"),
                         text_color="#00C9A7").pack(expand=True)
            return

        row_frame = ctk.CTkFrame(parent, fg_color="transparent")
        row_frame.pack(fill="both", expand=True, padx=8)
        row_frame.columnconfigure((0, 1, 2), weight=1)

        for i, (emoji, name, price, price_egp, desc, color) in enumerate(PRO_PLANS):
            card = ctk.CTkFrame(row_frame, fg_color=color, corner_radius=14,
                                border_width=2,
                                border_color="#F39C12" if "الحياة" in name else color)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="nsew")

            if "الحياة" in name:
                ctk.CTkLabel(card, text="🏆 الأفضل",
                             font=ctk.CTkFont(family=_GLB_FONT, size=9, weight="bold"),
                             fg_color="#F39C12", corner_radius=6,
                             text_color="#000000").pack(pady=(6, 0), padx=8, anchor="e")

            ctk.CTkLabel(card, text=emoji, font=ctk.CTkFont(size=28)).pack(pady=(12 if "الحياة" not in name else 6, 0))
            ctk.CTkLabel(card, text=name,
                         font=ctk.CTkFont(family=_GLB_FONT, size=13, weight="bold")).pack()
            ctk.CTkLabel(card, text=price,
                         font=ctk.CTkFont(family=_GLB_FONT, size=20, weight="bold"),
                         text_color="#00C9A7").pack(pady=(4, 0))
            ctk.CTkLabel(card, text=price_egp,
                         font=ctk.CTkFont(family=_GLB_FONT, size=10),
                         text_color="#A0AEC0").pack()
            ctk.CTkLabel(card, text=desc,
                         font=ctk.CTkFont(family=_GLB_FONT, size=10),
                         text_color="#E2E8F0",
                         wraplength=140, justify="center").pack(pady=(6, 4), padx=8)

            ctk.CTkButton(card,
                          text="اشتراك الآن",
                          fg_color="#F39C12" if "الحياة" in name else "#00C9A7",
                          hover_color="#D68910" if "الحياة" in name else "#00A88E",
                          text_color="#000000",
                          font=ctk.CTkFont(family=_GLB_FONT, size=11, weight="bold"),
                          height=32,
                          command=lambda n=name: self._buy_pro(n)
                          ).pack(fill="x", padx=10, pady=(4, 12))

        # Features comparison
        features_frame = ctk.CTkFrame(parent, fg_color="#0A1628", corner_radius=10)
        features_frame.pack(fill="x", padx=8, pady=12)
        features = [
            ("🤖 رصيد ذكاء اصطناعي",     "محدود",      "∞ غير محدود",  "∞ + 2000 هدية"),
            ("🧹 تنظيف عميق",              "✅",          "✅",             "✅"),
            ("🔍 تشخيص AI",                "🔒 مقفل",    "✅",             "✅"),
            ("📦 نقل التطبيقات",            "🔒 مقفل",    "✅",             "✅"),
            ("🔔 دعم أولوية",              "❌",          "✅",             "✅ فوري"),
        ]
        # Header
        header_row = ctk.CTkFrame(features_frame, fg_color="#152035")
        header_row.pack(fill="x", padx=2, pady=2)
        for h in ["الميزة", "مجاني", "Pro شهري/سنوي", "مدى الحياة"]:
            ctk.CTkLabel(header_row, text=h,
                         font=ctk.CTkFont(family=_GLB_FONT, size=10, weight="bold"),
                         width=120, anchor="center").pack(side="left", expand=True)
        for feat, free_v, pro_v, life_v in features:
            r = ctk.CTkFrame(features_frame, fg_color="transparent")
            r.pack(fill="x", padx=2)
            for val in [feat, free_v, pro_v, life_v]:
                color = "#00C9A7" if "✅" in val or "∞" in val else ("#E74C3C" if "🔒" in val or "❌" in val else "#E2E8F0")
                ctk.CTkLabel(r, text=val,
                             font=ctk.CTkFont(family=_GLB_FONT, size=10),
                             text_color=color, width=120, anchor="center").pack(side="left", expand=True)

    # ── Actions ─────────────────────────────────────────────────────────────
    def _buy_credits(self, credits: int, name: str):
        # In production this would open a payment gateway
        # For now simulate a demo top-up
        answer = messagebox.askyesno(
            "تأكيد الشراء",
            f"هل تريد شراء {credits:,} رصيد ({name})؟\n\n"
            "⚠️ هذه نسخة تجريبية — الدفع الحقيقي قيد التطوير.\n"
            "هل تريد تفعيل الرصيد تجريبياً الآن؟")
        if answer:
            config = load_config()
            current = int(config.get('ai_credits', 0))
            config['ai_credits'] = current + credits
            save_config(config)
            messagebox.showinfo("تم! ✅", f"تم إضافة {credits:,} رصيد إلى حسابك!\nرصيدك الآن: {current + credits:,}")
            self.destroy()

    def _buy_pro(self, plan_name: str):
        messagebox.showinfo(
            "قريباً 🚀",
            f"شكراً لاهتمامك بباقة {plan_name}!\n\n"
            "نظام الدفع قيد التطوير حالياً.\n"
            "تواصل معنا على support@robovai.tech للحصول على \n"
            "مفتاح تفعيل يدوياً في الوقت الحالي.")

    def _center(self):
        self.update_idletasks()
        w, h = 700, 620
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

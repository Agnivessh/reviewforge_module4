import customtkinter as ctk
from . import theme as T

NAV = [
    ("home",    "⌂", "Home"),
    ("analyze", "⌕", "Analyze Product"),
    ("explore", "▦", "Explore Reviews"),
    ("history", "◷", "Analysis History"),
    ("about",   "ⓘ", "About"),
    ("settings","⚙", "Settings"),
]


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_navigate):
        super().__init__(master, width=250, corner_radius=0, fg_color=T.SIDEBAR)
        self.grid_propagate(False)
        self.on_navigate = on_navigate
        self.buttons = {}

        logo = ctk.CTkFrame(self, fg_color="transparent")
        logo.pack(fill="x", padx=20, pady=(26, 22))
        ctk.CTkLabel(logo, text="⚡", width=46, height=46, corner_radius=12, fg_color=T.PRIMARY,
                     font=T.font(22), text_color="white").pack(side="left")
        names = ctk.CTkFrame(logo, fg_color="transparent")
        names.pack(side="left", padx=12)
        ctk.CTkLabel(names, text="ReviewForge", font=T.font(19, "bold"), text_color=T.TEXT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(names, text="AI Review Analyzer", font=T.font(12), text_color=T.MUTED, anchor="w").pack(anchor="w")

        for key, icon, label in NAV:
            b = ctk.CTkButton(self, text=f"   {icon}    {label}", anchor="w", height=46, corner_radius=10,
                              fg_color="transparent", hover_color=T.PRIMARY_HOVER, text_color=T.TEXT,
                              font=T.font(15), command=lambda k=key: self.on_navigate(k))
            b.pack(fill="x", padx=14, pady=3)
            self.buttons[key] = b

        ctk.CTkLabel(self, text="v1.0.0", font=T.font(12), text_color=T.MUTED).pack(side="bottom", pady=(0, 16))
        pill = ctk.CTkFrame(self, fg_color=T.CARD, corner_radius=10, height=44)
        pill.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        pill.pack_propagate(False)
        self.dot = ctk.CTkLabel(pill, text="●", text_color=T.GREEN, font=T.font(14), width=20)
        self.dot.pack(side="left", padx=(14, 4))
        self.status = ctk.CTkLabel(pill, text="NLP Pipeline Ready", text_color=T.MUTED, font=T.font(13), anchor="w")
        self.status.pack(side="left", fill="x")

    def set_active(self, key):
        for k, b in self.buttons.items():
            b.configure(fg_color=T.PRIMARY if k == key else "transparent")

    def set_status(self, text, ok=True):
        self.dot.configure(text_color=T.GREEN if ok else T.STAR)
        self.status.configure(text=text)

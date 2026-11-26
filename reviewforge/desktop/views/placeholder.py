import customtkinter as ctk
from .. import theme as T


class PlaceholderView(ctk.CTkFrame):
    """Stand-in for screens built in later modules."""

    def __init__(self, master, app, title="Coming soon", subtitle="", **_):
        super().__init__(master, fg_color=T.CARD, corner_radius=20, border_width=1, border_color=T.CARD_BORDER)
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(box, text=title, font=T.font(26, "bold"), text_color=T.TEXT).pack()
        ctk.CTkLabel(box, text=subtitle, font=T.font(14), text_color=T.MUTED, wraplength=520).pack(pady=(8, 0))

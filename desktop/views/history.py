import customtkinter as ctk
from tkinter import messagebox
from .. import theme as T
from ..components import fmt_ts

STATUS_COLORS = {"done": T.GREEN, "collected": T.GREEN, "processed": T.GREEN, "running": T.STAR, "stub": T.PRIMARY_LIGHT, "failed": T.RED}


class HistoryView(ctk.CTkFrame):
    def __init__(self, master, app, **_):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        bar.grid_columnconfigure(0, weight=1)
        self.search = ctk.CTkEntry(bar, height=42, corner_radius=21, fg_color=T.CARD, border_color=T.CARD_BORDER,
                                   placeholder_text="Filter history by product name…", font=T.font(14))
        self.search.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        ctk.CTkButton(bar, text="Clear all", width=100, height=42, corner_radius=21, fg_color="transparent",
                      border_width=2, border_color=T.RED, text_color=T.RED, hover_color="#3A1020",
                      command=self.clear_all).grid(row=0, column=1)

        self.list = ctk.CTkScrollableFrame(self, fg_color="transparent", scrollbar_button_color=T.CARD_BORDER)
        self.list.grid(row=1, column=0, sticky="nsew")
        self.list.grid_columnconfigure(0, weight=1)

    def on_show(self):
        self.refresh()

    def refresh(self):
        for w in self.list.winfo_children():
            w.destroy()
        rows = self.app.db.list_analyses(self.search.get())
        if not rows:
            ctk.CTkLabel(self.list, text="No analyses yet — search for a product to get started.",
                         font=T.font(14), text_color=T.MUTED).pack(pady=60)
            return
        for r in rows:
            self._row(r)

    def _row(self, r):
        f = ctk.CTkFrame(self.list, fg_color=T.CARD, border_color=T.CARD_BORDER, border_width=1, corner_radius=14)
        f.pack(fill="x", pady=5)
        f.grid_columnconfigure(0, weight=1)
        left = ctk.CTkFrame(f, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w", padx=18, pady=12)
        ctk.CTkLabel(left, text=r["product_name"], font=T.font(15, "bold"), text_color=T.TEXT, anchor="w").pack(anchor="w")
        sub = f"{fmt_ts(r['created_at'])}   •   {r['n_reviews']} reviews"
        if r["category"]:
            sub += f"   •   {r['category']}"
        ctk.CTkLabel(left, text=sub, font=T.font(12), text_color=T.MUTED, anchor="w").pack(anchor="w")
        ctk.CTkLabel(f, text=f" {r['status']} ", font=T.font(12, "bold"), fg_color=T.CHIP, corner_radius=10,
                     text_color=STATUS_COLORS.get(r["status"], T.MUTED)).grid(row=0, column=1, padx=8)
        ctk.CTkButton(f, text="Open", width=70, height=34, corner_radius=17, fg_color=T.PRIMARY,
                      hover_color=T.PRIMARY_DARK, command=lambda i=r["id"]: self.app.open_analysis(i)).grid(row=0, column=2, padx=4)
        ctk.CTkButton(f, text="✕", width=34, height=34, corner_radius=17, fg_color="transparent",
                      hover_color="#3A1020", text_color=T.RED,
                      command=lambda i=r["id"]: self.delete(i)).grid(row=0, column=3, padx=(4, 14))

    def delete(self, analysis_id):
        self.app.db.delete_analysis(analysis_id)
        self.refresh()

    def clear_all(self):
        if messagebox.askyesno("Clear history", "Delete all past analyses and their stored reviews?"):
            self.app.db.clear_history()
            self.refresh()

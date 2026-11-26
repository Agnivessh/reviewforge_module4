import customtkinter as ctk
from .. import theme as T
from ..components import Card
from src.config import ENV_KEYS, SOURCES, AppSettings, get_key, save_env, save_settings

KEY_LABELS = {
    "YOUTUBE_API_KEY": "YouTube Data API key",
    "REDDIT_CLIENT_ID": "Reddit client ID",
    "REDDIT_CLIENT_SECRET": "Reddit client secret",
    "REDDIT_USER_AGENT": "Reddit user agent",
    "LLM_API_KEY": "LLM API key",
}


class SettingsView(ctk.CTkScrollableFrame):
    def __init__(self, master, app, **_):
        super().__init__(master, fg_color="transparent", scrollbar_button_color=T.CARD_BORDER)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        s = app.settings
        self.key_entries, self.source_vars, self.model_entries = {}, {}, {}

        # API keys
        card = Card(self, "API credentials  (saved to .env, never to the database)")
        card.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        for k in ENV_KEYS:
            e = card.add_row(KEY_LABELS[k], lambda p: ctk.CTkEntry(p, height=36, fg_color=T.BG, border_color=T.CARD_BORDER, show="•"))
            e.insert(0, get_key(k))
            if k == "REDDIT_USER_AGENT":
                e.configure(show="")
            self.key_entries[k] = e
        self.show_var = ctk.BooleanVar(value=False)
        card.add_row("", lambda p: ctk.CTkSwitch(p, text="Show keys", variable=self.show_var, progress_color=T.PRIMARY,
                                                 command=self._toggle_show))
        card.finish()

        # sources + collection
        card = Card(self, "Data sources & collection")
        card.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        for src in SOURCES:
            var = ctk.BooleanVar(value=s.sources.get(src, False))
            self.source_vars[src] = var
            card.add_row(src.capitalize(), lambda p, v=var: ctk.CTkSwitch(p, text="Enabled", variable=v, progress_color=T.PRIMARY))
        self.max_sl = self._slider(card, "Max reviews per source", 50, 500, 9, s.max_reviews_per_source, lambda v: str(int(v)))
        self.ttl = card.add_row("Cache lifetime (hours)", lambda p: ctk.CTkOptionMenu(
            p, values=["1", "6", "24", "72", "168"], fg_color=T.BG, button_color=T.PRIMARY, width=120))
        self.ttl.set(str(s.cache_ttl_hours))
        card.finish()

        # filtering (Module 4)
        card = Card(self, "Filtering  (Module 4)")
        card.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        self.spam_sl = self._slider(card, "Spam threshold (drop ≥)", 0.3, 0.9, 12, s.spam_threshold, lambda v: f"{v:.2f}")
        self.dup_sl = self._slider(card, "Duplicate similarity (≥)", 0.80, 0.99, 19, s.duplicate_threshold, lambda v: f"{v:.2f}")
        self.rel_sl = self._slider(card, "Relevance threshold (drop <)", 0.10, 0.60, 10, s.relevance_threshold, lambda v: f"{v:.2f}")
        self.nonen_var = ctk.BooleanVar(value=s.keep_non_english)
        card.add_row("Non-English reviews", lambda p: ctk.CTkSwitch(p, text="Keep them", variable=self.nonen_var, progress_color=T.PRIMARY))
        card.finish()

        # models
        card = Card(self, "Models")
        card.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        for field, label in (("sentiment_model", "Sentiment model"), ("absa_model", "Aspect (ABSA) model"),
                             ("embedding_model", "Embedding model"), ("llm_model", "LLM for final review")):
            e = card.add_row(label, lambda p: ctk.CTkEntry(p, height=36, fg_color=T.BG, border_color=T.CARD_BORDER))
            e.insert(0, getattr(s, field))
            self.model_entries[field] = e
        card.finish()

        # actions
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=4, column=0, sticky="w", pady=(0, 24))
        ctk.CTkButton(row, text="Save settings", height=42, width=160, corner_radius=21, fg_color=T.PRIMARY,
                      hover_color=T.PRIMARY_DARK, font=T.font(14, "bold"), command=self.save).pack(side="left")
        ctk.CTkButton(row, text="Clear API cache", height=42, width=160, corner_radius=21, fg_color="transparent",
                      border_width=2, border_color=T.PRIMARY_LIGHT, text_color=T.PRIMARY_LIGHT,
                      hover_color=T.PRIMARY_HOVER, command=self.clear_cache).pack(side="left", padx=12)
        self.msg = ctk.CTkLabel(row, text="", text_color=T.GREEN, font=T.font(13))
        self.msg.pack(side="left", padx=8)

    def _slider(self, card, label, lo, hi, steps, value, fmt):
        holder = {}

        def make(p):
            f = ctk.CTkFrame(p, fg_color="transparent")
            f.grid_columnconfigure(0, weight=1)
            lab = ctk.CTkLabel(f, text=fmt(value), width=52, text_color=T.TEXT)
            sl = ctk.CTkSlider(f, from_=lo, to=hi, number_of_steps=steps, progress_color=T.PRIMARY,
                               command=lambda v: lab.configure(text=fmt(v)))
            sl.set(value)
            sl.grid(row=0, column=0, sticky="ew")
            lab.grid(row=0, column=1, padx=(10, 0))
            holder["slider"] = sl
            return f

        card.add_row(label, make)
        return holder["slider"]

    def _toggle_show(self):
        for k, e in self.key_entries.items():
            if k != "REDDIT_USER_AGENT":
                e.configure(show="" if self.show_var.get() else "•")

    def save(self):
        save_env({k: e.get().strip() for k, e in self.key_entries.items()})
        d = self.app.settings.to_dict()                      # keep any field this screen doesn't edit
        d.update(
            sources={k: v.get() for k, v in self.source_vars.items()},
            max_reviews_per_source=int(self.max_sl.get()),
            cache_ttl_hours=int(self.ttl.get()),
            spam_threshold=round(self.spam_sl.get(), 2),
            duplicate_threshold=round(self.dup_sl.get(), 2),
            relevance_threshold=round(self.rel_sl.get(), 2),
            keep_non_english=bool(self.nonen_var.get()),
            **{k: e.get().strip() for k, e in self.model_entries.items()},
        )
        s = AppSettings.from_dict(d)
        save_settings(self.app.db, s)
        self.app.settings = s
        self.app.refresh_status()
        self._flash("Saved ✓")

    def clear_cache(self):
        n = self.app.db.clear_cache()
        self._flash(f"Cleared {n} cached response(s)")

    def _flash(self, text):
        self.msg.configure(text=text)
        self.after(2500, lambda: self.msg.configure(text=""))

import queue
import customtkinter as ctk
from .. import theme as T
from ..components import fmt_ts

NAMES = {"youtube": "YouTube", "reddit": "Reddit", "flipkart": "Flipkart", "amazon": "Amazon"}
STATUS_COLOR = {"ok": T.GREEN, "empty": T.STAR, "skipped": T.STAR, "failed": T.RED}
REASON_LABEL = {"too_short": "Too short", "non_english": "Non-English", "spam": "Spam",
                "duplicate": "Duplicates", "irrelevant": "Off-topic"}


class AnalyzeView(ctk.CTkFrame):
    """Collection + filtering results for now (Modules 3-4). Module 9 replaces this with the full dashboard."""

    def __init__(self, master, app, **_):
        super().__init__(master, fg_color=T.CARD, corner_radius=20, border_width=1, border_color=T.CARD_BORDER)
        self.app = app
        self.progress = None
        self._running = False
        self._reviews = []
        self.show_idle()

    # ── helpers ───────────────────────────────────────────────────────────
    def _reset(self):
        self._running = False
        if self.progress is not None:
            self.progress.stop()
            self.progress = None
        for w in self.winfo_children():
            w.destroy()

    def _centered(self):
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")
        return box

    # ── states ────────────────────────────────────────────────────────────
    def show_idle(self):
        self._reset()
        box = self._centered()
        ctk.CTkLabel(box, text="Analyze a product", font=T.font(26, "bold"), text_color=T.TEXT).pack()
        ctk.CTkLabel(box, text="Type a product name in the search bar and press Enter.",
                     font=T.font(14), text_color=T.MUTED).pack(pady=8)

    def show_running(self, product, warning=""):
        self._reset()
        box = self._centered()
        ctk.CTkLabel(box, text=f"Analyzing “{product}”", font=T.font(26, "bold"), text_color=T.TEXT).pack()
        self.msg = ctk.CTkLabel(box, text="Starting…", font=T.font(14), text_color=T.MUTED, wraplength=520)
        self.msg.pack(pady=8)
        self.progress = ctk.CTkProgressBar(box, mode="indeterminate", width=380, progress_color=T.PRIMARY_LIGHT)
        self.progress.pack(pady=10)
        self.progress.start()
        if warning:
            ctk.CTkLabel(box, text=warning, font=T.font(12), text_color=T.STAR, wraplength=520).pack(pady=(10, 0))
        self._running = True
        self._drain()

    def _drain(self):
        """Show the latest progress message sent by the worker thread (thread-safe via a queue)."""
        if not self._running:
            return
        last = None
        try:
            while True:
                last = self.app.progress_q.get_nowait()
        except queue.Empty:
            pass
        if last:
            self.msg.configure(text=last)
        self.after(150, self._drain)

    def show_record(self, rec: dict):
        self._reset()
        summary = rec.get("summary") or {}
        page = ctk.CTkFrame(self, fg_color="transparent")
        page.pack(fill="both", expand=True, padx=26, pady=22)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(page, text=rec["product_name"], font=T.font(26, "bold"), text_color=T.TEXT, anchor="w").grid(row=0, column=0, sticky="w")
        info = f"{rec['n_reviews']} reviews kept   •   {fmt_ts(rec['created_at'])}"
        if rec.get("duration_s"):
            info += f"   •   {rec['duration_s']:.1f}s"
        ctk.CTkLabel(page, text=info, font=T.font(13), text_color=T.MUTED, anchor="w").grid(row=1, column=0, sticky="w", pady=(2, 12))

        collection = summary.get("collection", {})
        if collection:
            row = ctk.CTkFrame(page, fg_color="transparent")
            row.grid(row=2, column=0, sticky="ew", pady=(0, 12))
            for i, (src, sr) in enumerate(collection.items()):
                row.grid_columnconfigure(i, weight=1, uniform="src")
                self._source_card(row, src, sr).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == len(collection) - 1 else 6))
        if rec.get("error"):
            ctk.CTkLabel(page, text=rec["error"], text_color=T.RED, font=T.font(13), anchor="w").grid(row=3, column=0, sticky="w")

        proc = summary.get("processing")
        if proc:
            self._funnel(page, proc).grid(row=3, column=0, sticky="ew", pady=(0, 10))

        self._reviews = self.app.db.get_reviews(rec["id"])
        top = ctk.CTkFrame(page, fg_color="transparent")
        top.grid(row=4, column=0, sticky="ew", pady=(0, 6))
        self.toggle = ctk.CTkSegmentedButton(top, values=["Kept", "Dropped"], command=self._fill, selected_color=T.PRIMARY,
                                             selected_hover_color=T.PRIMARY_DARK, unselected_color=T.BG)
        self.toggle.pack(side="left")
        self.toggle.set("Kept")
        self.holder = ctk.CTkScrollableFrame(page, fg_color="transparent", scrollbar_button_color=T.CARD_BORDER)
        self.holder.grid(row=5, column=0, sticky="nsew")
        self._fill("Kept")

    # ── pieces ────────────────────────────────────────────────────────────
    def _source_card(self, parent, src, sr):
        color = STATUS_COLOR.get(sr["status"], T.MUTED)
        f = ctk.CTkFrame(parent, fg_color=T.BG, border_color=color, border_width=1, corner_radius=12)
        ctk.CTkLabel(f, text=NAMES.get(src, src.title()), font=T.font(14, "bold"), text_color=T.TEXT, anchor="w").pack(anchor="w", padx=14, pady=(10, 0))
        line = f"{sr['count']} reviews" + ("  (cached)" if sr.get("from_cache") else "")
        ctk.CTkLabel(f, text=f"● {sr['status']}  •  {line}", font=T.font(12), text_color=color, anchor="w").pack(anchor="w", padx=14)
        if sr.get("error"):
            ctk.CTkLabel(f, text=sr["error"], font=T.font(11), text_color=T.MUTED, anchor="w", justify="left",
                         wraplength=210).pack(anchor="w", padx=14, pady=(2, 0))
        ctk.CTkLabel(f, text="", height=6).pack()
        return f

    def _funnel(self, parent, proc):
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        # Hide "Too short" and "Non-English" from the display (filtering still happens internally)
        _HIDDEN = {"too_short", "non_english"}
        cells = [("Collected", proc["input"], T.TEXT)] + \
                [(REASON_LABEL[k], v, T.RED if v else T.MUTED)
                 for k, v in proc["dropped"].items() if k not in _HIDDEN] + \
                [("Kept", proc["kept"], T.GREEN)]
        for i, (label, n, color) in enumerate(cells):
            wrap.grid_columnconfigure(i, weight=1, uniform="fn")
            c = ctk.CTkFrame(wrap, fg_color=T.BG, corner_radius=10)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 4, 0 if i == len(cells) - 1 else 4))
            ctk.CTkLabel(c, text=str(n), font=T.font(20, "bold"), text_color=color).pack(pady=(8, 0))
            ctk.CTkLabel(c, text=label, font=T.font(11), text_color=T.MUTED).pack(pady=(0, 8))
        if proc.get("embedder"):
            note = f"Embeddings: {proc['embedder'].split('/')[-1]}" + (f" — {proc['embedder_note']}" if proc.get("embedder_note") else "")
            ctk.CTkLabel(wrap, text=note, font=T.font(11), text_color=T.MUTED, anchor="w").grid(
                row=1, column=0, columnspan=len(cells), sticky="w", pady=(4, 0))
        return wrap

    def _fill(self, which):
        for w in self.holder.winfo_children():
            w.destroy()
        kept = which == "Kept"
        rows = [r for r in self._reviews if r["kept"] == kept][:80]
        if not rows:
            ctk.CTkLabel(self.holder, text="Nothing here.", text_color=T.MUTED).pack(pady=30)
        for r in rows:
            self._review_row(self.holder, r)

    def _review_row(self, parent, r):
        f = ctk.CTkFrame(parent, fg_color=T.BG, corner_radius=10)
        f.pack(fill="x", pady=4)
        head = NAMES.get(r["source"], r["source"])
        if r["rating"]:
            head += f"   ★ {r['rating']:g}"
        if r["helpful_votes"]:
            head += f"   👍 {r['helpful_votes']}"
        head += f"   •   relevance {r['relevance']:.2f}   spam {r['spam_prob']:.2f}"
        ctk.CTkLabel(f, text=head, font=T.font(12, "bold"), text_color=T.PRIMARY_LIGHT, anchor="w").pack(anchor="w", padx=14, pady=(8, 0))
        if not r["kept"]:
            why = REASON_LABEL.get(r["drop_reason"], r["drop_reason"])
            if r["spam_flags"]:
                why += "  (" + ", ".join(r["spam_flags"]) + ")"
            ctk.CTkLabel(f, text=f"✕ {why}", font=T.font(12), text_color=T.RED, anchor="w").pack(anchor="w", padx=14)
        text = r["clean_text"] or r["text"]
        text = text if len(text) <= 300 else text[:297] + "…"
        ctk.CTkLabel(f, text=text, font=T.font(13), text_color=T.TEXT, anchor="w", justify="left",
                     wraplength=860).pack(anchor="w", padx=14, pady=(2, 10))

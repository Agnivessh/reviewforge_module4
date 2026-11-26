import queue
import time
import customtkinter as ctk

from src.paths import DB_PATH, ensure_dirs
from src.logger import setup_logging, get_logger
from src.config import load_env, load_settings, missing_keys
from src.db import Database
from src.collectors.manager import collect_reviews
from src.preprocessing.pipeline import process_reviews

from . import theme as T
from .sidebar import Sidebar
from .threads import run_async
from .views.home import HomeView
from .views.analyze import AnalyzeView
from .views.history import HistoryView
from .views.settings import SettingsView
from .views.placeholder import PlaceholderView

log = get_logger("app")

PLACEHOLDERS = {
    "explore": ("Explore Reviews", "Module 9 — browse collected, filtered and ranked reviews."),
    "about":   ("About ReviewForge", "Pipeline: collect → clean → weight → sentiment/ABSA → aggregate → RAG review."),
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        # ── core services (Module 2) ──
        ensure_dirs()
        setup_logging()
        load_env()
        self.db = Database(DB_PATH)
        self.settings = load_settings(self.db)

        ctk.set_appearance_mode("dark")
        self.title("ReviewForge — AI Review Analyzer")
        self.geometry("1360x800")
        self.minsize(1120, 680)
        self.configure(fg_color=T.BG)
        self.app_state = {"category": "Smartphones", "query": ""}   # NB: never name this `state` (Tk uses it)
        self.progress_q = queue.Queue()     # worker thread -> Analyze view progress messages
        self.current = None
        self.current_key = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = Sidebar(self, self.navigate)
        self.sidebar.grid(row=0, column=0, sticky="nsw")

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=28, pady=18)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        self._build_header(main)
        self.content = ctk.CTkFrame(main, fg_color="transparent")
        self.content.grid(row=1, column=0, sticky="nsew", pady=(18, 0))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.views = {}
        self.refresh_status()
        self.navigate("home")
        log.info("ReviewForge started")

    def _build_header(self, parent):
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)
        title = ctk.CTkFrame(bar, fg_color="transparent")
        title.grid(row=0, column=0, padx=(0, 40))
        ctk.CTkLabel(title, text="Review ", font=T.font(30, "bold"), text_color=T.TEXT).pack(side="left")
        ctk.CTkLabel(title, text="Forge", font=T.font(30, "bold"), text_color=T.PRIMARY_LIGHT).pack(side="left")
        self.search = ctk.CTkEntry(bar, height=52, corner_radius=26, border_width=2, border_color=T.PRIMARY_LIGHT,
                                   fg_color=T.CARD, text_color=T.TEXT, font=T.font(15),
                                   placeholder_text="🔍  Search products, e.g., Samsung S25, iPhone 16 Pro...")
        self.search.grid(row=0, column=1, sticky="ew")
        self.search.bind("<Return>", lambda e: self.start_analysis(self.search.get().strip()))

    # ── status pill ───────────────────────────────────────────────────────
    def refresh_status(self):
        missing = missing_keys(self.settings)
        if missing:
            self.sidebar.set_status(f"Setup needed ({len(missing)} key{'s' if len(missing) > 1 else ''})", ok=False)
        else:
            self.sidebar.set_status("NLP Pipeline Ready", ok=True)

    # ── navigation ────────────────────────────────────────────────────────
    def _make_view(self, key):
        if key == "home":     return HomeView(self.content, self)
        if key == "analyze":  return AnalyzeView(self.content, self)
        if key == "history":  return HistoryView(self.content, self)
        if key == "settings": return SettingsView(self.content, self)
        title, sub = PLACEHOLDERS[key]
        return PlaceholderView(self.content, self, title=title, subtitle=sub)

    def navigate(self, key):
        if self.current:
            self.current.grid_forget()
        if key not in self.views:
            self.views[key] = self._make_view(key)
        self.current, self.current_key = self.views[key], key
        self.current.grid(row=0, column=0, sticky="nsew")
        self.sidebar.set_active(key)
        if hasattr(self.current, "on_show"):
            self.current.on_show()

    # ── analysis entry points ─────────────────────────────────────────────
    def start_analysis(self, product_name: str):
        """Called by the search bar and every Analyze button. Modules 3-8 plug into `job`."""
        product_name = product_name.strip()
        if not product_name:
            return
        self.app_state["query"] = product_name
        aid = self.db.create_analysis(product_name, self.app_state["category"])
        missing = [k for k in missing_keys(self.settings) if k != "LLM_API_KEY"]   # LLM key only matters in Module 8
        warn = ("Missing credentials: " + ", ".join(missing) + " — add them in Settings.") if missing else ""
        self.navigate("analyze")
        self.views["analyze"].show_running(product_name, warn)
        log.info("analysis %s started for %r", aid, product_name)

        def job():
            t0 = time.time()
            result = collect_reviews(product_name, self.settings, self.db, progress=self.progress_q.put)    # Module 3
            processed = process_reviews(result.reviews, product_name, self.settings,                         # Module 4
                                        category=self.app_state["category"], progress=self.progress_q.put)
            self.db.save_reviews(aid, processed.reviews)            # all reviews are stored, with kept/drop_reason
            # TODO Modules 5-8: weighting -> sentiment/ABSA -> aggregation -> RAG review
            return result, processed, time.time() - t0

        def done(out):
            result, processed, duration = out
            ok = bool(processed.kept)
            self.db.finish_analysis(
                aid, status="processed" if ok else "failed",
                summary={"collection": result.summary(), "processing": processed.stats},
                n_reviews=len(processed.kept), duration_s=duration,
                error=None if ok else "No usable reviews left after collection/filtering — see the cards below / Settings.")
            self.open_analysis(aid)

        def failed(err):
            log.exception("analysis %s failed", aid, exc_info=err)
            self.db.finish_analysis(aid, status="failed", error=str(err))
            self.open_analysis(aid)

        run_async(self, job, done, failed)

    def open_analysis(self, analysis_id: int):
        rec = self.db.get_analysis(analysis_id)
        if not rec:
            return
        self.navigate("analyze")
        self.views["analyze"].show_record(rec)

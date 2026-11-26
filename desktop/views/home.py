import customtkinter as ctk
from .. import theme as T
from ..assets import hero_art
from ..components import SectionTitle, FeatureChip, ProductCard, CategoryTile, make_image

POPULAR = [
    {"name": "Samsung Galaxy S25", "image": "samsung_s25.png",  "rating": "4.6", "reviews": "12.4K", "back": ("#E4E8FF", "#8C9BD6"), "front": ("#9FB4E8", "#0F1A44")},
    {"name": "Apple iPhone 16 Pro", "image": "iphone_16_pro.png", "rating": "4.7", "reviews": "18.9K", "back": ("#F3D9B8", "#7A4A24"), "front": ("#D9A66B", "#1F1208")},
    {"name": "Google Pixel 10 Pro", "image": "pixel10_pro.png", "rating": "4.5", "reviews": "6.8K",  "back": ("#C9F3DC", "#4FA878"), "front": ("#8BE0B0", "#0B3B24")},
    {"name": "OnePlus 13", "image": "oneplus_13.png",          "rating": "4.6", "reviews": "9.1K",  "back": ("#9CC1FF", "#1B3D9A"), "front": ("#5C8EFF", "#0A1B5A")},
]
'''CATEGORIES = [("▯", "Smartphones"), ("▭", "Laptops"), ("◠", "Headphones"),
              ("◎", "Smartwatches"), ("▢", "Tablets"), ("▦", "More")]'''

CATEGORIES = [("smartphone", "Smartphones"), ("laptop", "Laptops"), ("headphones", "Headphones"),
              ("smartwatch", "Smartwatches"), ("tablet", "Tablets"), ("grid", "More")]


class HomeView(ctk.CTkScrollableFrame):
    def __init__(self, master, app, **_):
        super().__init__(master, fg_color="transparent", scrollbar_button_color=T.CARD_BORDER)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self._build_hero()
        self._build_popular()
        self._build_categories()

    # ── hero ──────────────────────────────────────────────────────────────
    def _build_hero(self):
        hero = ctk.CTkFrame(self, fg_color=T.HERO, corner_radius=20, border_width=1, border_color=T.CARD_BORDER, height=250)
        hero.grid(row=0, column=0, sticky="ew", pady=(0, 28))
        hero.grid_propagate(False)
        hero.grid_columnconfigure(0, weight=3)
        hero.grid_columnconfigure(1, weight=0)
        hero.grid_columnconfigure(2, weight=2)
        hero.grid_rowconfigure(0, weight=1)

        text = ctk.CTkFrame(hero, fg_color="transparent")
        text.grid(row=0, column=0, sticky="w", padx=32)
        ctk.CTkLabel(text, text="Discover & Analyze", font=T.font(32, "bold"), text_color=T.TEXT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(text, text="Product Reviews", font=T.font(32, "bold"), text_color=T.PRIMARY_LIGHT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(text, justify="left", anchor="w", wraplength=380, font=T.font(14), text_color=T.MUTED,
                     text="Get evidence-based, cross-platform analysis with aspect insights, pros & cons, "
                          "and grounded conclusions.").pack(anchor="w", pady=(12, 0))

        self._art = make_image(hero_art(), (430, 230))
        ctk.CTkLabel(hero, text="", image=self._art).grid(row=0, column=1, padx=6)

        chips = ctk.CTkFrame(hero, fg_color="transparent")
        chips.grid(row=0, column=2, sticky="e", padx=(0, 24))
        for icon, label in (("◈", "Multi-Source Reviews"), ("▥", "Aspect-Based Analysis"), ("⛨", "Evidence Grounded")):
            FeatureChip(chips, icon, label).pack(anchor="w", pady=7)

    # ── popular products ──────────────────────────────────────────────────
    def _build_popular(self):
        SectionTitle(self, "Popular Products to Analyze", "View All",
                     lambda: self.app.navigate("explore")).grid(row=1, column=0, sticky="ew", pady=(0, 14))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=2, column=0, sticky="ew", pady=(0, 28))
        for i, p in enumerate(POPULAR):
            row.grid_columnconfigure(i, weight=1, uniform="cards")
            ProductCard(row, p, self.app.start_analysis).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0 if i == 3 else 8))

    # ── categories ────────────────────────────────────────────────────────
    def _build_categories(self):
        SectionTitle(self, "Explore by Category").grid(row=3, column=0, sticky="ew", pady=(0, 14))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=4, column=0, sticky="ew")
        self.tiles = []
        for i, (icon, label) in enumerate(CATEGORIES):
            row.grid_columnconfigure(i, weight=1, uniform="cats")
            t = CategoryTile(row, icon, label, command=lambda l=label: self.select_category(l))
            t.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0 if i == 5 else 6))
            self.tiles.append(t)
        self.select_category("Smartphones")

    def select_category(self, label):
        self.app.app_state["category"] = label
        for t in self.tiles:
            t.set_active(t.label == label)

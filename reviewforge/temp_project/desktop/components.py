"""Reusable widgets: section titles, product cards, category tiles, feature chips."""
import customtkinter as ctk
from datetime import datetime, timezone
from PIL import Image
from src.paths import ASSETS_DIR
from . import theme as T
from .assets import product_image
from .icons import icon_image


def make_image(pil_img, size):
    return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)


class SectionTitle(ctk.CTkFrame):
    def __init__(self, master, text, action_text=None, action=None):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkFrame(self, width=5, height=24, corner_radius=3, fg_color=T.PRIMARY_LIGHT).grid(row=0, column=0, padx=(0, 12))
        ctk.CTkLabel(self, text=text, font=T.font(20, "bold"), text_color=T.TEXT).grid(row=0, column=1, sticky="w")
        if action_text:
            ctk.CTkButton(self, text=f"{action_text}  →", width=90, height=28, fg_color="transparent",
                          hover_color=T.PRIMARY_HOVER, text_color=T.PRIMARY_LIGHT, font=T.font(13, "bold"),
                          command=action).grid(row=0, column=2, sticky="e")


class FeatureChip(ctk.CTkLabel):
    def __init__(self, master, icon, text):
        super().__init__(master, text=f"  {icon}   {text}  ", font=T.font(13, "bold"), text_color=T.TEXT,
                         fg_color=T.CHIP, corner_radius=16, height=40, anchor="w")


def load_product_image(filename, box=(96, 120)):
    """Load a local product photo scaled to fit `box`. Returns None (and says why) if it can't."""
    if not filename:
        return None
    stem = filename.rsplit(".", 1)[0].lower()
    path = None
    if ASSETS_DIR.exists():
        for p in ASSETS_DIR.iterdir():
            if p.stem.lower() == stem and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                path = p
                break
    if path is None:
        print(f"[ReviewForge] image not found for '{filename}' in {ASSETS_DIR}")
        return None
    try:
        img = Image.open(path).convert("RGBA")
    except Exception as e:
        print(f"[ReviewForge] could not open {path}: {e}")
        return None
    img.thumbnail((600, 600), Image.LANCZOS)
    s = min(box[0] / img.width, box[1] / img.height)
    size = (round(img.width * s), round(img.height * s))
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


class ProductCard(ctk.CTkFrame):
    """Product tile: image, name, rating, Analyze button."""

    def __init__(self, master, product: dict, on_analyze):
        super().__init__(master, fg_color=T.CARD, border_color=T.CARD_BORDER, border_width=1, corner_radius=16)
        self.product = product
        self.grid_columnconfigure(1, weight=1)

        self._img = load_product_image(product.get("image")) or make_image(
            product_image(product["back"], product["front"][0], product["front"][1]), (96, 120))   # keep a reference
        ctk.CTkLabel(self, text="", image=self._img).grid(row=0, column=0, rowspan=3, padx=(16, 8), pady=16)

        ctk.CTkLabel(self, text=product["name"], font=T.font(14, "bold"), text_color=T.TEXT,
                     anchor="w").grid(row=0, column=1, sticky="sw", padx=(0, 12), pady=(22, 0))

        rating = ctk.CTkFrame(self, fg_color="transparent")
        rating.grid(row=1, column=1, sticky="w")
        ctk.CTkLabel(rating, text="★", text_color=T.STAR, font=T.font(13)).pack(side="left")
        ctk.CTkLabel(rating, text=f" {product['rating']}", text_color=T.STAR, font=T.font(12, "bold")).pack(side="left")
        ctk.CTkLabel(rating, text=f" ({product['reviews']} reviews)", text_color=T.MUTED, font=T.font(12)).pack(side="left")

        ctk.CTkButton(self, text="Analyze  →", width=120, height=38, corner_radius=19, fg_color="transparent",
                      border_width=2, border_color=T.PRIMARY_LIGHT, text_color=T.PRIMARY_LIGHT,
                      hover_color=T.PRIMARY_HOVER, font=T.font(13, "bold"),
                      command=lambda: on_analyze(product["name"])).grid(row=2, column=1, sticky="w", pady=(6, 18))


class CategoryTile(ctk.CTkButton):
    def __init__(self, master, icon, label, command):
        idle = make_image(icon_image(icon, "#B9BCE0"), (32, 32))     # soft lavender when not selected
        active = make_image(icon_image(icon, "#FFFFFF"), (32, 32))   # white when selected
        super().__init__(master, text=label, image=idle, compound="top", font=T.font(14), height=96,
                         corner_radius=14, fg_color=T.CARD, hover_color=T.PRIMARY_HOVER, border_width=1,
                         border_color=T.CARD_BORDER, text_color=T.TEXT, command=command)
        self.label = label
        self._idle, self._active = idle, active

    def set_active(self, active: bool):
        self.configure(image=self._active if active else self._idle,
                       fg_color=T.PRIMARY if active else T.CARD,
                       border_color=T.PRIMARY_LIGHT if active else T.CARD_BORDER)

def fmt_ts(iso: str) -> str:
    """UTC ISO string -> local, human readable."""
    try:
        return datetime.fromisoformat(iso).astimezone().strftime("%d %b %Y, %H:%M")
    except (ValueError, TypeError):
        return iso or ""


class Card(ctk.CTkFrame):
    """Rounded panel with a section title, used by Settings."""

    def __init__(self, master, title):
        super().__init__(master, fg_color=T.CARD, border_color=T.CARD_BORDER, border_width=1, corner_radius=16)
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text=title, font=T.font(16, "bold"), text_color=T.TEXT, anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(16, 8))
        self._row = 1

    def add_row(self, label, widget_factory):
        ctk.CTkLabel(self, text=label, font=T.font(13), text_color=T.MUTED, anchor="w", width=190).grid(
            row=self._row, column=0, sticky="w", padx=(20, 8), pady=5)
        w = widget_factory(self)
        w.grid(row=self._row, column=1, sticky="ew", padx=(0, 20), pady=5)
        self._row += 1
        return w

    def finish(self):
        ctk.CTkLabel(self, text="", height=6).grid(row=self._row, column=0)

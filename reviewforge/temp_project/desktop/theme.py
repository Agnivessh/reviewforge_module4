"""Design tokens for ReviewForge. Change colours/fonts here and the whole app follows."""

# ── Colours ────────────────────────────────────────────────────────────────
BG            = "#0A0A1F"   # window background
SIDEBAR       = "#0D0D24"   # left rail
CARD          = "#13142E"   # cards / tiles
CARD_BORDER   = "#26284D"
HERO          = "#1B1250"   # hero banner
CHIP          = "#2A2063"

PRIMARY       = "#6D3FE0"   # active nav, selected tile
PRIMARY_DARK  = "#4C1D95"
PRIMARY_LIGHT = "#A66BFF"   # accents, outlines, highlights
PRIMARY_HOVER = "#2A1B5E"

TEXT          = "#F2F2FB"
MUTED         = "#A3A6C8"
STAR          = "#FBBF24"
GREEN         = "#22C55E"
RED           = "#F43F5E"

# ── Fonts (falls back automatically if Segoe UI is missing) ────────────────
FONT_FAMILY = "Segoe UI"

def font(size=13, weight="normal"):
    return (FONT_FAMILY, size, weight)

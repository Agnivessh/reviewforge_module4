"""Crisp line icons drawn in code (no image files needed). Drawn 8x oversized and shrunk for smooth edges.
Add a new icon by adding a function to ICONS that draws on a 64x64 grid."""
from PIL import Image, ImageDraw

GRID = 64


class _Pen:
    def __init__(self, d, k, color, stroke):
        self.d, self.k, self.color, self.w = d, k, color, max(1, int(stroke * k))

    def _p(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def line(self, pts):
        pts = self._p(pts)
        self.d.line(pts, fill=self.color, width=self.w, joint="curve")
        r = self.w / 2
        for x, y in (pts[0], pts[-1]):                      # round caps
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=self.color)

    def rrect(self, box, r):
        x0, y0, x1, y1 = [v * self.k for v in box]
        self.d.rounded_rectangle((x0, y0, x1, y1), r * self.k, outline=self.color, width=self.w)

    def arc(self, box, a0, a1):
        x0, y0, x1, y1 = [v * self.k for v in box]
        self.d.arc((x0, y0, x1, y1), a0, a1, fill=self.color, width=self.w)
        # round caps at both ends
        import math
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        r = self.w / 2
        for a in (a0, a1):
            x, y = cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=self.color)


def _smartphone(p):
    p.rrect((19, 6, 45, 58), 7)
    p.line([(28, 49), (36, 49)])


def _laptop(p):
    p.rrect((12, 13, 52, 41), 4)
    p.rrect((5, 41, 59, 50), 4)


def _headphones(p):
    p.arc((11, 9, 53, 51), 180, 360)
    p.rrect((8, 32, 21, 54), 5)
    p.rrect((43, 32, 56, 54), 5)


def _smartwatch(p):
    p.rrect((15, 18, 49, 46), 9)
    p.line([(22, 18), (24, 7), (40, 7), (42, 18)])
    p.line([(22, 46), (24, 57), (40, 57), (42, 46)])


def _tablet(p):
    p.rrect((10, 7, 54, 57), 6)
    p.line([(28, 50), (36, 50)])


def _grid(p):
    for x, y in ((12, 12), (36, 12), (12, 36), (36, 36)):
        p.rrect((x, y, x + 16, y + 16), 4)


ICONS = {"smartphone": _smartphone, "laptop": _laptop, "headphones": _headphones,
         "smartwatch": _smartwatch, "tablet": _tablet, "grid": _grid}


def icon_image(name: str, color: str = "#FFFFFF", size: int = 32, stroke: float = 3.4) -> Image.Image:
    """Return an RGBA PIL image of `size*2` px (sharp on high-DPI screens)."""
    k = 8
    big = Image.new("RGBA", (GRID * k, GRID * k), (0, 0, 0, 0))
    ICONS.get(name, _grid)(_Pen(ImageDraw.Draw(big), k, color, stroke))
    return big.resize((size * 2, size * 2), Image.LANCZOS)
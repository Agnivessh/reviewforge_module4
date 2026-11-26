"""Procedurally drawn product/hero artwork so the UI works with zero image files.
Later modules can swap these for real product images downloaded from the web."""
from PIL import Image, ImageDraw
import math


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _gradient(w, h, c1, c2):
    c1, c2 = _rgb(c1), _rgb(c2)
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        d.line([(0, y), (w, y)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,))
    return img


def _rounded(img, radius):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=255)
    img.putalpha(mask)
    return img


def phone(w, h, c1, c2, cameras=2):
    """A single stylised phone (gradient body, glossy edge, camera lenses)."""
    img = _rounded(_gradient(w, h, c1, c2), int(w * 0.16))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), int(w * 0.16), outline=(255, 255, 255, 80), width=max(2, w // 40))
    r = w * 0.09
    for i in range(cameras):
        cx, cy = w * 0.27, h * 0.09 + i * w * 0.24
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(15, 15, 30, 255), outline=(200, 200, 230, 200), width=max(1, w // 50))
    return img


def product_image(c_back, c_front_top, c_front_bottom, size=(96, 120), scale=3):
    """Two overlapping phones (back + front), like the cards in the mock-up."""
    W, H = size[0] * scale, size[1] * scale
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pw, ph = int(W * 0.58), int(H * 0.98)
    canvas.alpha_composite(phone(pw, ph, c_back[0], c_back[1], cameras=3), (0, int(H * 0.01)))
    front = phone(pw, ph, c_front_top, c_front_bottom, cameras=0)
    d = ImageDraw.Draw(front)
    d.rounded_rectangle((pw * 0.06, ph * 0.04, pw * 0.94, ph * 0.96), int(pw * 0.12), fill=(8, 10, 30, 235))
    d.ellipse((pw * 0.46, ph * 0.06, pw * 0.54, ph * 0.06 + pw * 0.08), fill=(0, 0, 0, 255))
    canvas.alpha_composite(front, (int(W * 0.40), int(H * 0.01)))
    return canvas


def _star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def hero_art(size=(430, 230), scale=2):
    """Rating card + tilted phone + thumbs-up/down badges for the hero banner."""
    W, H = size[0] * scale, size[1] * scale
    s = scale
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    # rating card
    d.rounded_rectangle((10 * s, 40 * s, 250 * s, 150 * s), 14 * s, fill=(80, 55, 170, 200), outline=(150, 120, 255, 120), width=s)
    for i in range(5):
        _star(d, (30 + i * 22) * s, 62 * s, 9 * s, "#FBBF24")
    for j, w in enumerate((170, 140, 150)):
        y = (85 + j * 18) * s
        d.ellipse((24 * s, y, 32 * s, y + 8 * s), fill="#E9E3FF")
        d.rounded_rectangle((38 * s, y, (38 + w) * s, y + 8 * s), 4 * s, fill=(233, 227, 255, 200))

    # tilted phone
    ph = phone(150 * s, 240 * s, "#C4A5FF", "#4B1FA8", cameras=0)
    pd = ImageDraw.Draw(ph)
    pd.ellipse((70 * s, 10 * s, 80 * s, 20 * s), fill=(20, 10, 50, 255))
    pd.ellipse((20 * s, 60 * s, 160 * s, 210 * s), fill=(150, 100, 255, 90))
    ph = ph.rotate(14, expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(ph, (230 * s, -12 * s))

    # thumbs badges
    d.rounded_rectangle((50 * s, 168 * s, 100 * s, 218 * s), 12 * s, fill="#2EBB8B")
    d.line([(63 * s, 194 * s), (73 * s, 204 * s), (90 * s, 182 * s)], fill="white", width=5 * s, joint="curve")
    d.rounded_rectangle((130 * s, 165 * s, 180 * s, 215 * s), 12 * s, fill="#E8457A")
    d.line([(144 * s, 179 * s), (166 * s, 201 * s)], fill="white", width=5 * s)
    d.line([(166 * s, 179 * s), (144 * s, 201 * s)], fill="white", width=5 * s)
    return canvas

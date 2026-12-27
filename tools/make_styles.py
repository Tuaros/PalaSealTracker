"""Thematic crescent styles for PalaSealTracker (right-hand crescent; mirrored in game for the left side).

Every pattern is drawn flat on a "strip" (s = position along the arc, n = distance outward from the arc)
and then bent onto the arc, so chains, feathers, swords and runes follow the curve.

Files (256x512):  style_<key>_fire.png  tinted, additive
                  style_<key>_metal.png not tinted, normal blend (only some styles)
                  style_<key>_core.png  light tint, additive
                  overlay_flames_fire.png / overlay_flames_core.png  (the optional Flames layer)
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates

OUT = sys.argv[1]
ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else None
os.makedirs(OUT, exist_ok=True)

W, H = 512, 1024
CY = H / 2
TIP_X, TIP_DY, MID_X = 112.0, 412.0, 320.0
CX = (MID_X ** 2 - TIP_X ** 2 - TIP_DY ** 2) / (2 * (MID_X - TIP_X))
R = MID_X - CX
TIP_ANG = math.atan2(TIP_DY, TIP_X - CX)
L2 = TIP_ANG * R                      # half the arc length

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
RR = np.sqrt((xx - CX) ** 2 + (yy - CY) ** 2)
S_FIELD = np.arctan2(yy - CY, xx - CX) * R     # arc position (negative = upper half)
N_FIELD = RR - R                                # outward distance

NB = 240                               # strip half-height
WS = int(2 * L2 + 160)
HS = 2 * NB


def P(s, n):
    return (s + WS / 2, NB - n)


def new_strip(mode="L"):
    return Image.new(mode, (WS, HS), 0)


def bend(strip):
    """strip (PIL L image or 2-D array) -> arc image array 0..1"""
    a = np.asarray(strip, np.float32)
    if a.max() > 1.5:
        a = a / 255
    cols = S_FIELD + WS / 2
    rows = NB - N_FIELD
    return map_coordinates(a, [rows, cols], order=1, cval=0.0).astype(np.float32)


def taper(s, p=2.0):
    return max(0.0, 1 - (abs(s) / L2) ** p)


def blur(a, sigma):
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(sigma)), np.float32) / 255


def glow_of(core, k=1.0):
    return np.clip((blur(core, 4) * 1.8 + blur(core, 12) * 1.5 + blur(core, 30) * 1.0) * k, 0, 1)


def star(cx, cy, lv, lh, w):
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    fv, fh = np.clip(1 - dy / lv, 0, 1), np.clip(1 - dx / lh, 0, 1)
    vs = np.clip(1 - dx / (w * fv ** 2.2 + 0.6), 0, 1) * (fv > 0)
    hs = np.clip(1 - dy / (w * fh ** 2.2 + 0.6), 0, 1) * (fh > 0)
    dot = np.clip(1 - np.sqrt(dx ** 2 + dy ** 2) / (w * 1.6), 0, 1)
    return np.maximum.reduce([vs, hs, dot])


def arc_point(s, n=0.0):
    ang = s / R
    return CX + (R + n) * math.cos(ang), CY + (R + n) * math.sin(ang)


def tip_stars(size=1.0):
    (x1, y1), (x2, y2) = arc_point(-L2), arc_point(L2)
    return np.maximum(star(x1, y1, 110 * size, 70 * size, 6), star(x2, y2, 110 * size, 70 * size, 6))


def value_noise(seed, cx, cy):
    rng = np.random.default_rng(seed)
    g = (rng.random((cy, cx)) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(g).resize((W, H), Image.BICUBIC), np.float32) / 255


def save_add(a, name):
    a = np.clip(a, 0, 1)
    img = Image.fromarray(np.dstack([np.full((H, W), 255, np.uint8)] * 3 + [(a * 255).astype(np.uint8)]), "RGBA")
    img.convert("RGBa").resize((W // 2, H // 2), Image.LANCZOS).convert("RGBA").save(os.path.join(OUT, name), optimize=True)


def save_metal(rgb, a, name):
    a = np.clip(a, 0, 1)
    outline = np.clip(blur(a, 2.0) * 1.8 - a, 0, 1) * 0.85
    out_a = np.maximum(a, outline)
    rgb = np.clip(rgb, 0, 1) * (a / np.maximum(out_a, 1e-3))[..., None]
    data = np.dstack([rgb * 255, out_a[..., None] * 255]).astype(np.uint8)
    Image.fromarray(data, "RGBA").convert("RGBa").resize((W // 2, H // 2), Image.LANCZOS).convert("RGBA").save(
        os.path.join(OUT, name), optimize=True)


PALETTES = {
    "gold":   ([0.30, 0.17, 0.04], [0.85, 0.60, 0.18], [1.00, 0.95, 0.75]),
    "steel":  ([0.12, 0.13, 0.16], [0.52, 0.55, 0.60], [0.95, 0.97, 1.00]),
    "iron":   ([0.06, 0.06, 0.07], [0.30, 0.29, 0.28], [0.70, 0.66, 0.58]),
    "bronze": ([0.10, 0.06, 0.03], [0.42, 0.28, 0.12], [0.85, 0.66, 0.38]),
}


def paint(shade, palette):
    dark, mid, hi = (np.array(c, np.float32) for c in PALETTES[palette])
    s = np.clip(shade, 0, 1.3)[..., None]
    return np.where(s < 0.6, dark + (mid - dark) * (s / 0.6), mid + (hi - mid) * np.clip((s - 0.6) / 0.6, 0, 1))


def bevel(mask_arr, depth=3, sigma=2.0):
    """lit from the upper left in the final image"""
    soft = blur(mask_arr, sigma)
    hi = np.clip(soft - np.roll(np.roll(soft, depth, 0), depth, 1), 0, 1)
    lo = np.clip(soft - np.roll(np.roll(soft, -depth, 0), -depth, 1), 0, 1)
    return hi, lo


def strip_line(draw, pts, width, fill=255):
    draw.line([P(s, n) for s, n in pts], fill=fill, width=int(width), joint="curve")


def arc_pts(n_of_s, step=4, s0=None, s1=None):
    s0 = -L2 if s0 is None else s0
    s1 = L2 if s1 is None else s1
    return [(s, n_of_s(s)) for s in np.arange(s0, s1 + 0.1, step)]


# ======================================================================= flames overlay
def build_flames():
    rng = np.random.default_rng(5)
    u = S_FIELD / L2
    warp = (value_noise(41, 10, 20) - 0.5) * 0.10
    n2 = value_noise(42, 8, 16) * 0.6 + value_noise(43, 24, 48) * 0.4
    out = N_FIELD - 6
    inw = -N_FIELD - 6
    def tongues(uu, ph):
        t = np.zeros_like(uu)
        for k, amp, p in ((7, 0.55, 0.3), (13, 0.45, 1.9), (23, 0.3, 4.1), (37, 0.18, 2.6)):
            t += amp * (0.5 + 0.5 * np.sin(uu * k * math.pi + p + ph)) ** 4
        return t
    uo = u + warp + np.clip(out, 0, None) * 0.0011
    ui = u + warp + np.clip(inw, 0, None) * 0.0011
    to = np.clip(1 - np.abs(uo) ** 3, 0, 1)
    ti = np.clip(1 - np.abs(ui) ** 3, 0, 1)
    ho = (30 + 140 * tongues(uo, 0.7)) * to * (0.7 + 0.6 * n2) + 8
    hi = (14 + 60 * tongues(ui, 2.2)) * ti * (0.7 + 0.6 * n2) + 6
    fo = np.clip(1 - out / ho, 0, 1) ** 1.15 * (out > -14) * (np.abs(u) < 1.05)
    fi = np.clip(1 - inw / hi, 0, 1) ** 1.3 * (inw > -14) * (np.abs(u) < 1.05)
    wisps = np.clip((value_noise(44, 16, 32) * 0.6 + value_noise(45, 40, 80) * 0.4 - 0.3) * 2.0, 0, 1)
    fire = np.clip(np.maximum(fo, fi * 0.9) * (0.7 + 0.5 * wisps), 0, 1) ** 0.8
    embers = np.zeros_like(fire)
    for _ in range(80):
        s = rng.uniform(-0.95, 0.95) * L2
        n = rng.uniform(25, 180) * (1 - abs(s / L2) ** 2) * rng.choice([1, 1, 1, -0.5])
        ex, ey = arc_point(s, n)
        rad = rng.uniform(1.5, 4)
        embers = np.maximum(embers, np.clip(1 - np.sqrt((xx - ex) ** 2 + (yy - ey) ** 2) / rad, 0, 1) * rng.uniform(0.5, 1))
    save_add(np.maximum(fire, embers), "overlay_flames_fire.png")
    hot = np.clip(fo * 1.7 - 0.7, 0, 1) * 0.9 + np.clip(fi * 1.6 - 0.75, 0, 1) * 0.8
    save_add(np.clip(np.maximum(hot, embers * 0.7), 0, 1), "overlay_flames_core.png")


# ======================================================================= radiant (Righteousness)
def build_radiant():
    rng = np.random.default_rng(7)
    core_s = new_strip(); d = ImageDraw.Draw(core_s)
    strip_line(d, arc_pts(lambda s: 0), 4)
    strip_line(d, arc_pts(lambda s: -10 * taper(s, 1.5)), 2, 200)
    k = 0
    for s in np.arange(-L2 + 24, L2 - 23, 16):
        t = taper(s, 1.8)
        long = (k % 2 == 0)
        length = (50 + 120 * rng.random() if long else 18 + 40 * rng.random()) * t + 8
        base = 6
        w = 5 if long else 3
        d.polygon([P(s - w / 2, base), P(s + w / 2, base), P(s, base + length)], fill=255 if long else 190)
        inner = (10 + 22 * rng.random()) * t
        d.polygon([P(s - 1.5, -12), P(s + 1.5, -12), P(s, -12 - inner)], fill=150)
        k += 1
    rays = bend(core_s)
    # halo and sparkles
    halo = np.clip(1 - np.abs(np.sqrt((xx - arc_point(0)[0]) ** 2 + (yy - CY) ** 2) - 52) / 3, 0, 1)
    sparkles = np.zeros_like(rays)
    for _ in range(26):
        s = rng.uniform(-0.9, 0.9) * L2
        x, y = arc_point(s, rng.uniform(40, 170) * taper(s, 2))
        size = rng.uniform(10, 26)
        sparkles = np.maximum(sparkles, star(x, y, size, size * 0.7, 2.2) * rng.uniform(0.6, 1))
    cx, cy = arc_point(0)
    core = np.maximum.reduce([rays, halo, sparkles, tip_stars(), star(cx, cy, 170, 150, 7)])
    save_add(np.maximum(glow_of(core, 1.1) * 0.9, core), "style_radiant_fire.png")
    save_add(core, "style_radiant_core.png")


# ======================================================================= runic (Wisdom)
def rune(d, s0, n0, rng, size=26, fill=255, width=4):
    gx = [s0 - size * 0.45, s0, s0 + size * 0.45]
    gy = [n0 + size * 0.6, n0 + size * 0.2, n0 - size * 0.2, n0 - size * 0.6]
    pts = [(x, y) for x in gx for y in gy]
    d.line([P(*pts[rng.integers(0, 3)]), P(*pts[9 + rng.integers(0, 3)])], fill=fill, width=width)   # a stave
    for _ in range(rng.integers(2, 4)):
        a, b = pts[rng.integers(0, 12)], pts[rng.integers(0, 12)]
        if a != b:
            d.line([P(*a), P(*b)], fill=fill, width=width)


def build_runic():
    rng = np.random.default_rng(11)
    band = new_strip(); bd = ImageDraw.Draw(band)
    lines = new_strip(); ld = ImageDraw.Draw(lines)
    half = lambda s: 24 * taper(s, 3) ** 0.5
    poly = [P(s, half(s)) for s, _ in arc_pts(lambda s: 0)] + [P(s, -half(s)) for s, _ in reversed(arc_pts(lambda s: 0))]
    bd.polygon(poly, fill=255)
    strip_line(ld, arc_pts(half), 4)
    strip_line(ld, arc_pts(lambda s: -half(s)), 4)
    for s in (-L2 * 0.62, -L2 * 0.25, L2 * 0.25, L2 * 0.62):
        ld.line([P(s, half(s) + 6), P(s, -half(s) - 6)], fill=255, width=3)
    for s in np.arange(-L2 + 70, L2 - 60, 46):
        if abs(s) < 60 or any(abs(s - c) < 18 for c in (-L2 * 0.62, -L2 * 0.25, L2 * 0.25, L2 * 0.62)):
            continue
        rune(ld, s, 0, rng, size=26 * taper(s, 3) ** 0.4)
    for s in np.arange(-L2 + 40, L2 - 39, 60):            # little ticks outside the band
        ld.line([P(s, half(s) + 10), P(s, half(s) + 18 + 10 * rng.random())], fill=170, width=2)
    cx, cy = arc_point(0)
    node = np.clip(1 - np.abs(np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) - 40) / 3.5, 0, 1)
    core = np.maximum.reduce([bend(lines), node, star(cx, cy, 120, 95, 6), tip_stars()])
    band_a = bend(band)
    hi, lo = bevel(band_a, 2, 1.5)
    rgb = paint(0.25 + hi * 0.4 - lo * 0.2 + np.zeros_like(band_a), "bronze")
    save_metal(rgb, band_a * 0.82, "style_runic_metal.png")
    save_add(np.maximum(glow_of(core) * 0.9, core), "style_runic_fire.png")
    save_add(core, "style_runic_core.png")


# ======================================================================= wing (Light)
def feather(d, s0, n0, ang, length, width, lum, rng):
    dx, dn = math.sin(ang), math.cos(ang)
    px, pn = dn, -dx
    left, right = [], []
    for t in np.linspace(0, 1, 14):
        w = width * math.sin(math.pi * min(1, t * 1.05) ** 0.7) * (1 - 0.35 * t)
        bx, bn = s0 + dx * length * t, n0 + dn * length * t
        left.append((bx + px * w, bn + pn * w)); right.append((bx - px * w, bn - pn * w))
    pts = left + right[::-1]
    d.polygon([P(*p) for p in pts], fill=0)                                   # dark edge
    shrink = [(s0 + (x - s0) * 0.94, n0 + (n - n0) * 0.94) for x, n in pts]
    d.polygon([P(*p) for p in pts], outline=0, fill=int(255 * lum * 0.62))
    d.polygon([P(*p) for p in left[:-1] + [(s0 + dx * length * 0.95, n0 + dn * length * 0.95)] + [(s0, n0)]],
              fill=int(255 * min(1, lum * 1.05)))                             # the lit half
    d.line([P(s0, n0), P(s0 + dx * length * 0.92, n0 + dn * length * 0.92)], fill=255, width=2)   # shaft
    for t in np.linspace(0.2, 0.8, 4):                                        # barbs
        bx, bn = s0 + dx * length * t, n0 + dn * length * t
        w = width * 0.8 * (1 - 0.3 * t)
        d.line([P(bx, bn), P(bx + px * w + dx * w * 0.6, bn + pn * w + dn * w * 0.6)], fill=int(255 * lum * 0.6), width=1)


def build_wing():
    rng = np.random.default_rng(13)
    img = new_strip(); d = ImageDraw.Draw(img)
    rows = [(165, 24, 0.72, 30, -4), (115, 22, 0.85, 34, 4), (68, 19, 1.0, 40, 12)]   # long primaries first
    for length, width, lum, spacing, n0 in rows:
        ss = list(np.arange(-L2 + 20, L2 - 19, spacing))
        ss.sort(key=lambda s: -abs(s))           # tips first, the middle drawn on top
        for s in ss:
            frac = abs(s) / L2
            sign = 1 if s > 0 else -1
            ang = sign * math.radians(18 + 55 * frac) + rng.uniform(-0.05, 0.05)
            ln = length * (0.55 + 0.65 * frac ** 0.8) * (0.9 + 0.2 * rng.random()) * taper(s, 6) ** 0.3
            feather(d, s, n0 - 6, ang, ln, width * (0.8 + 0.3 * (1 - frac)), lum * (0.9 + 0.1 * rng.random()), rng)
    body = bend(img)
    cx, cy = arc_point(0)
    core = np.clip(body * 1.25 - 0.95, 0, 1) * 2.0
    core = np.maximum.reduce([np.clip(core, 0, 1), tip_stars(0.8) * 0.9])
    save_add(np.clip(np.maximum(body * 0.8, glow_of(body, 0.5) * 0.45), 0, 1), "style_wing_fire.png")
    save_add(core, "style_wing_core.png")


# ======================================================================= chain (Justice)
def build_chain():
    rng = np.random.default_rng(17)
    metal = new_strip(); md = ImageDraw.Draw(metal)
    glowr = new_strip(); gd = ImageDraw.Draw(glowr)
    step = 62
    positions = list(np.arange(-L2 + 60, L2 - 59, step))
    for i, s in enumerate(positions):
        sc = 0.75 + 0.25 * taper(s, 2)
        if i % 2 == 0:
            md.ellipse([P(s - 44 * sc, 27 * sc), P(s + 44 * sc, -27 * sc)], fill=255)
            md.ellipse([P(s - 27 * sc, 11 * sc), P(s + 27 * sc, -11 * sc)], fill=0)
            if i % 4 == 0:                                            # a rune plate fixed on the link
                md.rectangle([P(s - 20 * sc, 19 * sc), P(s + 20 * sc, -19 * sc)], fill=255)
                gd.line([P(s, 13 * sc), P(s + 9 * sc, 0), P(s, -13 * sc), P(s - 9 * sc, 0), P(s, 13 * sc)], fill=255, width=3)
                gd.line([P(s - 5 * sc, 6 * sc), P(s + 5 * sc, -6 * sc)], fill=255, width=3)
        else:
            md.rounded_rectangle([P(s - 45 * sc, 10 * sc), P(s + 45 * sc, -10 * sc)], radius=int(8 * sc), fill=255)
    # spiked shackles at both ends
    for sign in (-1, 1):
        s = sign * (L2 - 24)
        md.polygon([P(s - sign * 14, 14), P(s + sign * 48, 0), P(s - sign * 14, -14)], fill=255)
        md.polygon([P(s - sign * 22, 16), P(s - sign * 10, 16), P(s - sign * 10, -16), P(s - sign * 22, -16)], fill=255)
    m = bend(metal)
    hi, lo = bevel(m, 3, 1.6)
    shade = 0.55 + hi * 0.9 - lo * 0.7
    save_metal(paint(shade, "iron"), m, "style_chain_metal.png")
    runes = bend(glowr)
    wisp = np.clip((value_noise(71, 10, 20) * 0.6 + value_noise(72, 30, 60) * 0.4 - 0.35) * 2.2, 0, 1)
    aura = blur(m, 10) * 1.8 * (0.5 + 0.5 * wisp) + blur(m, 26) * 1.3
    save_add(np.clip(np.maximum(aura, glow_of(runes)), 0, 1), "style_chain_fire.png")
    save_add(np.clip(runes + tip_stars(0.6) * 0, 0, 1), "style_chain_core.png")


# ======================================================================= blades (Command)
def build_blades():
    metal = new_strip(); md = ImageDraw.Draw(metal)
    goldm = new_strip(); gd = ImageDraw.Draw(goldm)
    edges = new_strip(); ed = ImageDraw.Draw(edges)
    # a gold rail that holds the swords
    rail = lambda s: 7 * taper(s, 3) ** 0.5 + 1
    gd.polygon([P(s, -20 + rail(s)) for s, _ in arc_pts(lambda s: 0)] +
               [P(s, -20 - rail(s)) for s, _ in reversed(arc_pts(lambda s: 0))], fill=255)
    swords = np.linspace(-L2 * 0.82, L2 * 0.82, 7)
    order = sorted(swords, key=lambda s: -abs(s))
    for s in order:
        frac = abs(s) / L2
        ang = math.copysign(math.radians(28 * frac), s)
        dx, dn = math.sin(ang), math.cos(ang)
        px, pn = dn, -dx
        length = 175 - 70 * frac
        bw = 13 - 3 * frac
        def at(t, w):
            return (s + dx * t + px * w, -20 + dn * t + pn * w)
        blade = [at(14, -bw), at(length - 34, -bw), at(length, 0), at(length - 34, bw), at(14, bw)]
        md.polygon([P(*p) for p in blade], fill=255)
        ed.line([P(*at(16, 0)), P(*at(length - 6, 0))], fill=255, width=2)                 # fuller / ridge
        ed.line([P(*at(16, -bw + 1)), P(*at(length - 34, -bw + 1)), P(*at(length - 2, 0))], fill=160, width=1)
        gd.polygon([P(*at(6, -bw - 18)), P(*at(14, -bw - 22)), P(*at(16, 0)), P(*at(14, bw + 22)), P(*at(6, bw + 18))], fill=255)
        gd.polygon([P(*at(-34, -5)), P(*at(6, -5)), P(*at(6, 5)), P(*at(-34, 5))], fill=255)
        cxp, cnp = at(-40, 0)
        gd.ellipse([P(cxp - 8, cnp + 8), P(cxp + 8, cnp - 8)], fill=255)
    steel, gold = bend(metal), bend(goldm)
    both = np.clip(steel + gold, 0, 1)
    hi, lo = bevel(both, 3, 1.4)
    shade = 0.55 + hi * 0.8 - lo * 0.6
    rgb = np.where((gold > steel)[..., None], paint(shade, "gold"), paint(shade + 0.1, "steel"))
    save_metal(rgb, both, "style_blades_metal.png")
    edge = bend(edges)
    tips = np.zeros_like(edge)
    for s in swords:
        frac = abs(s) / L2
        ang = math.copysign(math.radians(28 * frac), s)
        length = 175 - 70 * frac
        tx, ty = arc_point(s + math.sin(ang) * length, -20 + math.cos(ang) * length)
        tips = np.maximum(tips, star(tx, ty, 40, 28, 2.5))
    aura = blur(steel, 7) * 1.6 + blur(both, 22) * 1.0
    save_add(np.clip(np.maximum(aura, glow_of(edge, 0.6)), 0, 1), "style_blades_fire.png")
    save_add(np.clip(np.maximum(edge * 0.8, tips), 0, 1), "style_blades_core.png")


# ======================================================================= thorns (Command / Fury alt)
def build_thorns():
    rng = np.random.default_rng(23)
    vine = new_strip(); vd = ImageDraw.Draw(vine)
    for ph, th in ((0, 16), (math.pi, 13)):
        strip_line(vd, arc_pts(lambda s, ph=ph: 9 * math.sin(s / 34 + ph) * taper(s, 2)), th)
    s = -L2 + 30
    side = 1
    while s < L2 - 30:
        t = taper(s, 2)
        out = side > 0
        length = (rng.uniform(55, 105) if out else rng.uniform(24, 45)) * (0.4 + 0.6 * t)
        lean = math.copysign(rng.uniform(0.25, 0.6), s if s != 0 else 1)
        base = 9 * math.sin(s / 34) * t
        w = 13 * (0.6 + 0.4 * t)
        tip = (s + lean * length, base + side * length)
        mid = (s + lean * length * 0.35 + math.copysign(5, lean), base + side * length * 0.55)
        vd.polygon([P(s - w, base), P(mid[0] - w * 0.4, mid[1]), P(*tip), P(mid[0] + w * 0.4, mid[1]), P(s + w, base)], fill=255)
        s += rng.uniform(30, 44)
        side = -side if rng.random() < 0.8 else side
    for sign in (-1, 1):
        e = sign * (L2 - 8)
        vd.polygon([P(e - sign * 30, 8), P(e + sign * 30, 0), P(e - sign * 30, -8)], fill=255)
    m = bend(vine)
    hi, lo = bevel(m, 2, 1.2)
    shade = 0.62 + hi * 1.0 - lo * 0.6
    save_metal(paint(shade, "bronze"), m, "style_thorns_metal.png")
    wisp = np.clip((value_noise(81, 12, 24) * 0.6 + value_noise(82, 36, 72) * 0.4 - 0.3) * 2.2, 0, 1)
    aura = blur(m, 9) * 1.5 * (0.45 + 0.55 * wisp) + blur(m, 28) * 1.1
    save_add(np.clip(aura, 0, 1), "style_thorns_fire.png")
    glints = np.clip(hi * 2.2 - 0.4, 0, 1) * m
    save_add(np.clip(glints, 0, 1), "style_thorns_core.png")


# ======================================================================= shield (Fury)
def build_shield():
    plate = new_strip(); pd = ImageDraw.Draw(plate)
    trim = new_strip(); td = ImageDraw.Draw(trim)
    half = lambda s: 30 * taper(s, 3) ** 0.45 + 2
    pd.polygon([P(s, half(s)) for s, _ in arc_pts(lambda s: 0)] + [P(s, -half(s)) for s, _ in reversed(arc_pts(lambda s: 0))], fill=255)
    strip_line(td, arc_pts(half), 7)
    strip_line(td, arc_pts(lambda s: -half(s)), 7)
    grooves = new_strip(); gd = ImageDraw.Draw(grooves)
    for s in np.arange(-L2 + 70, L2 - 69, 76):
        if abs(s) < 70:
            continue
        gd.line([P(s, half(s)), P(s, -half(s))], fill=255, width=4)
        for n in (half(s) - 10, -half(s) + 10):
            for ds in (-12, 12):
                td.ellipse([P(s + ds - 4, n + 4), P(s + ds + 4, n - 4)], fill=255)
    # round boss in the middle
    td.ellipse([P(-62, 62), P(62, -62)], fill=255)
    pd.ellipse([P(-50, 50), P(50, -50)], fill=255)
    pl, tr, gr = bend(plate), bend(trim), bend(grooves)
    cx, cy = arc_point(0)
    dm = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    dome = np.clip(1 - dm / 50, 0, 1)
    in_boss = dm < 50
    hi, lo = bevel(np.clip(pl + tr, 0, 1), 3, 1.6)
    shade = 0.6 + hi * 0.8 - lo * 0.6 - gr * 0.45
    shade = np.where(in_boss, 0.5 + 0.6 * dome ** 0.5 + 0.5 * np.clip(1 - np.sqrt((xx - cx + 16) ** 2 + (yy - cy + 18) ** 2) / 18, 0, 1), shade)
    gold_part = (tr > 0.4) & ~in_boss
    rgb = np.where(gold_part[..., None], paint(shade + 0.1, "gold"), paint(shade, "steel"))
    a = np.clip(pl + tr, 0, 1)
    save_metal(rgb, a, "style_shield_metal.png")
    # absorb barrier: soft energy layers and a hex pattern outward, fading away from the shield
    n = N_FIELD
    u = np.abs(S_FIELD) / L2
    fade = np.clip(1 - u ** 2.5, 0, 1)
    shell = (np.clip(1 - np.abs(n - 52) / 4, 0, 1) * 0.9 + np.clip(1 - np.abs(n - 82) / 3, 0, 1) * 0.5) * fade
    q = 22.0
    sx, sn = S_FIELD / q, n / (q * 0.866)
    row = np.floor(sn)
    sx2 = sx + 0.5 * (row % 2)
    hexd = np.minimum(np.abs(sx2 - np.round(sx2)), np.abs(sn - np.round(sn)) * 1.2)
    hexes = np.clip(1 - hexd / 0.07, 0, 1) * np.clip(1 - (n - 30) / 70, 0, 1) * (n > 30) * fade * 0.45
    fill = np.clip(1 - (n - 30) / 60, 0, 1) * (n > 30) * fade * 0.18
    aura = blur(a, 14) * 0.9
    save_add(np.clip(np.maximum.reduce([shell, hexes, fill, aura]), 0, 1), "style_shield_fire.png")
    glint = np.clip(hi * 2 - 0.5, 0, 1) * a + star(cx - 16, cy - 18, 46, 46, 3)
    save_add(np.clip(np.maximum(glint, shell * 0.6), 0, 1), "style_shield_core.png")


# ======================================================================= crystal (Wisdom alt)
def build_crystal():
    rng = np.random.default_rng(29)
    img = new_strip(); d = ImageDraw.Draw(img)
    edges = new_strip(); ed = ImageDraw.Draw(edges)
    shards = []
    for s in np.arange(-L2 + 34, L2 - 33, 36):
        t = taper(s, 2)
        out = rng.random() < 0.8
        length = (rng.uniform(60, 150) if out else rng.uniform(26, 60)) * (0.35 + 0.65 * t)
        ang = rng.uniform(-0.45, 0.45) + math.copysign(0.25 * abs(s) / L2, s)
        shards.append((rng.random(), s + rng.uniform(-6, 6), rng.uniform(-8, 8), ang if out else math.pi + ang, length,
                       rng.uniform(14, 24) * (0.6 + 0.4 * t)))
    shards.append((2.0, 0, 0, 0, 180, 30)); shards.append((1.9, 0, 0, 0.4, 130, 22)); shards.append((1.9, 0, 0, -0.4, 130, 22))
    for _, s, n, ang, length, w in sorted(shards):
        dx, dn = math.sin(ang), math.cos(ang)
        px, pn = dn, -dx
        at = lambda t, k: (s + dx * t + px * k, n + dn * t + pn * k)
        outline = [at(0, -w), at(length * 0.72, -w), at(length, 0), at(length * 0.72, w), at(0, w)]
        d.polygon([P(*p) for p in outline], fill=0)
        inner = [at(1, -w + 2), at(length * 0.72, -w + 2), at(length - 3, 0), at(length * 0.72, w - 2), at(1, w - 2)]
        d.polygon([P(*p) for p in inner], fill=150)
        d.polygon([P(*at(1, 0)), P(*at(1, -w + 2)), P(*at(length * 0.72, -w + 2)), P(*at(length - 3, 0))], fill=245)   # lit facet
        ed.line([P(*at(2, 0)), P(*at(length - 4, 0))], fill=255, width=2)
    for _ in range(16):                          # floating motes
        s = rng.uniform(-0.85, 0.85) * L2
        n = rng.uniform(60, 190) * taper(s, 2)
        r = rng.uniform(3, 7)
        d.polygon([P(s, n + r * 1.6), P(s + r, n), P(s, n - r * 1.6), P(s - r, n)], fill=220)
    body = bend(img)
    edge = bend(edges)
    save_add(np.clip(np.maximum(body, glow_of(body, 0.55) * 0.7), 0, 1), "style_crystal_fire.png")
    save_add(np.clip(np.maximum(edge * 0.9, tip_stars(0.6) * 0.8), 0, 1), "style_crystal_core.png")


BUILDERS = {"flames": build_flames, "radiant": build_radiant, "runic": build_runic, "wing": build_wing,
            "chain": build_chain, "blades": build_blades, "thorns": build_thorns, "shield": build_shield,
            "crystal": build_crystal}
for key, fn in BUILDERS.items():
    if ONLY and key not in ONLY:
        continue
    fn()
    print("built", key)

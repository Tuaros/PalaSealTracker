"""Crescent artwork for PalaSealTracker (right-hand crescent ')'; the left one is the same picture mirrored in game).

Per seal, 256x512 PNGs:
  simple : <seal>_simple_glow.png (tinted, additive)   <seal>_simple_core.png (light tint, additive)
  flame  : <seal>_flame_fire.png  (tinted, additive)   <seal>_flame_metal.png (gold, normal blend, not tinted)
           <seal>_flame_core.png  (light tint, additive)
Additive layers are white with the brightness in the alpha channel, so the game's vertex colour tints them.
Drawn at 512x1024 and scaled down by 2.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import importlib.util
spec = importlib.util.spec_from_file_location("sym", os.path.join(os.path.dirname(__file__), "symbols.py"))
sym = importlib.util.module_from_spec(spec); spec.loader.exec_module(sym)

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
W, H = 512, 1024
CY = H / 2
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

TIP_X, TIP_DY = 112.0, 412.0       # the two tips: (150, 100) and (150, 924)


def circle_through(mid_x):
    """circle centre x (on y=CY) and radius through both tips and (mid_x, CY)"""
    c = (mid_x ** 2 - TIP_X ** 2 - TIP_DY ** 2) / (2 * (mid_x - TIP_X))
    return c, mid_x - c


def arc_fields(mid_x):
    c, R = circle_through(mid_x)
    r = np.sqrt((xx - c) ** 2 + (yy - CY) ** 2)
    theta = np.arctan2(yy - CY, xx - c)
    tip = math.atan2(TIP_DY, TIP_X - c)
    return r, R, theta / tip      # u: -1 top tip .. 0 middle .. 1 bottom tip


def gauss_blur(a, sigma):
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(sigma)), np.float32) / 255


def value_noise(seed, cells_x, cells_y):
    rng = np.random.default_rng(seed)
    grid = (rng.random((cells_y, cells_x)) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(grid).resize((W, H), Image.BICUBIC), np.float32) / 255


def fbm(seed):
    return (value_noise(seed, 8, 16) * 0.5 + value_noise(seed + 1, 16, 32) * 0.3 + value_noise(seed + 2, 40, 80) * 0.2)


def star(cx, cy, lv, lh, w):
    """four-point star: long thin spikes, brightest in the middle"""
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    fv = np.clip(1 - dy / lv, 0, 1)
    fh = np.clip(1 - dx / lh, 0, 1)
    vs = np.clip(1 - dx / (w * fv ** 2.2 + 0.6), 0, 1) * (fv > 0)
    hs = np.clip(1 - dy / (w * fh ** 2.2 + 0.6), 0, 1) * (fh > 0)
    dot = np.clip(1 - np.sqrt(dx ** 2 + dy ** 2) / (w * 1.6), 0, 1)
    return np.clip(np.maximum.reduce([vs, hs, dot]), 0, 1)


def glyph(fn, cx, cy, radius):
    """seal symbol (drawn on a 1024 canvas with radius ~350) placed at (cx, cy) scaled to radius"""
    big = fn()
    size = int(round(1024 * radius / 350))
    small = big.resize((size, size), Image.LANCZOS)
    canvas = Image.new("L", (W, H), 0)
    canvas.paste(small, (int(cx - size / 2), int(cy - size / 2)))
    return np.asarray(canvas, np.float32) / 255


def save_add(alpha, name):
    a = np.clip(alpha, 0, 1)
    img = Image.fromarray(np.dstack([np.full((H, W), 255, np.uint8)] * 3 + [(a * 255).astype(np.uint8)]), "RGBA")
    img.convert("RGBa").resize((W // 2, H // 2), Image.LANCZOS).convert("RGBA").save(os.path.join(OUT, name), optimize=True)


def save_rgba(rgb, alpha, name):
    data = np.dstack([np.clip(rgb, 0, 1) * 255, np.clip(alpha, 0, 1)[..., None] * 255]).astype(np.uint8)
    Image.fromarray(data, "RGBA").convert("RGBa").resize((W // 2, H // 2), Image.LANCZOS).convert("RGBA").save(
        os.path.join(OUT, name), optimize=True)


def line(r, R, u, width):
    d = np.abs(r - R)
    ends = np.clip((1.0 - np.abs(u)) * 40, 0, 1)
    return np.clip(1 - d / width, 0, 1) * ends


# ------------------------------------------------------------------ simple
NODE_X, NODE_R = 322.0, 58.0


def build_simple(key, fn):
    r1, R1, u1 = arc_fields(330)            # outer line
    r2, R2, u2 = arc_fields(312)            # inner line, meets the outer one at the tips
    core = np.maximum(line(r1, R1, u1, 3.2), line(r2, R2, u2, 2.0) * 0.8)
    # the middle node: a ring around the seal symbol, with the arc broken behind it
    dn = np.sqrt((xx - NODE_X) ** 2 + (yy - CY) ** 2)
    core *= np.clip((dn - NODE_R - 6) / 4, 0, 1)
    ringv = np.clip(1 - np.abs(dn - NODE_R) / 3.2, 0, 1)
    g = glyph(fn, NODE_X, CY, NODE_R * 0.74)
    stars = np.maximum.reduce([
        star(TIP_X, CY - TIP_DY, 110, 70, 6),
        star(TIP_X, CY + TIP_DY, 110, 70, 6),
        star(NODE_X, CY, NODE_R + 90, NODE_R + 70, 5) * np.clip((dn - NODE_R + 2) / 3, 0, 1),
    ])
    core = np.maximum.reduce([core, ringv, g, stars])
    glow = np.clip(gauss_blur(core, 4) * 2.2 + gauss_blur(core, 12) * 2.0 + gauss_blur(core, 30) * 1.4, 0, 1)
    save_add(np.maximum(glow * 0.9, core), f"{key}_simple_glow.png")
    save_add(core, f"{key}_simple_core.png")


# ------------------------------------------------------------------ flame
MED_X, MED_R = 268.0, 74.0


def build_flame(key, fn, seed):
    ro, Ro, u = arc_fields(318)            # outer edge of the blade
    ri, Ri, ui = arc_fields(250)           # inner edge of the blade
    inside = np.clip((Ro - ro) * 0.7 + 0.5, 0, 1) * np.clip((ri - Ri) * 0.7 + 0.5, 0, 1) * (np.abs(u) < 1.02)
    d_o, d_i = np.maximum(Ro - ro, 0), np.maximum(ri - Ri, 0)
    across = d_o / np.maximum(d_o + d_i, 1e-3)               # 0 at the outer edge .. 1 at the inner edge

    # medallion: gold ring, ornamental spikes along the blade, open centre with the symbol
    dm = np.sqrt((xx - MED_X) ** 2 + (yy - CY) ** 2)
    med_ring = np.clip(1 - np.abs(dm - MED_R) / 12, 0, 1)
    med_open = np.clip((MED_R - 10 - dm) * 0.6, 0, 1)
    spikes = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(spikes)
    for s in (-1, 1):
        sd.polygon([(MED_X - 24, CY + s * (MED_R - 6)), (MED_X + 24, CY + s * (MED_R - 6)), (MED_X + 4, CY + s * 205),
                    (MED_X - 4, CY + s * 205)], fill=255)
        sd.polygon([(MED_X - 40, CY + s * (MED_R + 2)), (MED_X - 12, CY + s * (MED_R + 30)), (MED_X - 30, CY + s * (MED_R + 70))], fill=255)
        sd.polygon([(MED_X + 40, CY + s * (MED_R + 2)), (MED_X + 12, CY + s * (MED_R + 30)), (MED_X + 30, CY + s * (MED_R + 70))], fill=255)
    spikes = np.asarray(spikes.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    g = glyph(fn, MED_X, CY, MED_R * 0.72)

    metal_a = np.clip(np.maximum.reduce([inside, med_ring, spikes]) * (1 - med_open) + g, 0, 1)
    metal_a = np.maximum(metal_a, np.clip((MED_R + 4 - dm) * 0.5, 0, 1) * (1 - med_open))

    # gold shading: bright edges, two engraved grooves, pale inner face, lit from the upper left
    light = 0.62 + 0.25 * np.clip(-u, -1, 1) * 0.6
    face = 0.55 + 0.45 * np.exp(-((across - 0.5) / 0.22) ** 2)
    grooves = np.exp(-((across - 0.18) / 0.035) ** 2) + np.exp(-((across - 0.82) / 0.035) ** 2)
    edge = np.exp(-(across / 0.06) ** 2) + np.exp(-((1 - across) / 0.06) ** 2)
    shade = light * face - grooves * 0.35 + edge * 0.25
    ring_shade = 0.55 + 0.45 * np.clip((yy - (CY - MED_R)) / (2 * MED_R), 0, 1)[::-1] * med_ring + 0.0
    spike_shade = 0.75 + 0.25 * np.clip(1 - np.abs(xx - MED_X) / 24, 0, 1)
    shade = np.where(med_ring > 0.3, ring_shade, np.where(spikes > 0.3, spike_shade, shade))
    # symbol: pale gold, embossed
    gs = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
    emb = np.clip(gs - np.roll(np.roll(gs, 3, 0), 3, 1), 0, 1) - np.clip(gs - np.roll(np.roll(gs, -3, 0), -3, 1), 0, 1)
    shade = np.where(g > 0.3, 0.9 + emb * 0.5, shade)
    s = np.clip(shade, 0, 1.2)[..., None]
    dark, mid, hi = np.array([0.35, 0.2, 0.04]), np.array([0.85, 0.6, 0.18]), np.array([1.0, 0.96, 0.78])
    rgb = np.where(s < 0.6, dark + (mid - dark) * (s / 0.6), mid + (hi - mid) * np.clip((s - 0.6) / 0.5, 0, 1))
    # dark outline so the metal reads against the fire
    outline = np.clip(gauss_blur(metal_a, 2.5) * 1.8 - metal_a, 0, 1)
    out_a = np.maximum(metal_a, outline * 0.8)
    rgb = rgb * (metal_a / np.maximum(out_a, 1e-3))[..., None]
    save_rgba(rgb, out_a, f"{key}_flame_metal.png")

    # fire: tongues licking outward from the outer edge, smaller ones on the inner edge
    rng = np.random.default_rng(seed)
    n2 = fbm(seed)
    outside = ro - Ro
    inward = Ri - ri
    warp = (value_noise(seed + 3, 10, 20) - 0.5) * 0.10
    # flames rise: further from the blade, the tongue is sampled from lower down (it bends upward)
    uo = u + warp + np.clip(outside, 0, None) * 0.0011
    ui2 = u + warp + np.clip(inward, 0, None) * 0.0011
    def tongue_field(uu, phase):
        t = np.zeros_like(uu)
        for k, amp, ph in ((7, 0.55, 0.3), (13, 0.45, 1.9), (23, 0.3, 4.1), (37, 0.18, 2.6)):
            t += amp * (0.5 + 0.5 * np.sin(uu * k * math.pi + ph + phase)) ** 4
        return t
    taper_o = np.clip(1 - np.abs(uo) ** 3, 0, 1)
    taper_i = np.clip(1 - np.abs(ui2) ** 3, 0, 1)
    h_out = (34 + 150 * tongue_field(uo, rng.random() * 6.28)) * taper_o * (0.7 + 0.6 * n2) + 8
    fire_out = np.clip(1 - outside / h_out, 0, 1) ** 1.15 * (outside > -6) * (np.abs(u) < 1.05)
    h_in = (14 + 60 * tongue_field(ui2, rng.random() * 6.28)) * taper_i * (0.7 + 0.6 * n2) + 6
    fire_in = np.clip(1 - inward / h_in, 0, 1) ** 1.3 * (inward > -6) * (np.abs(u) < 1.05)
    wisps = np.clip((fbm(seed + 7) - 0.3) * 2.0, 0, 1)
    fire = np.clip(np.maximum(fire_out, fire_in * 0.9) * (0.7 + 0.5 * wisps), 0, 1) ** 0.8
    # radiant disc inside the medallion
    ang = np.arctan2(yy - CY, xx - MED_X)
    disc = np.clip((MED_R - dm) / 10, 0, 1) * (0.65 + 0.35 * (0.5 + 0.5 * np.cos(ang * 12)) ** 4)
    halo = gauss_blur(np.maximum(inside, med_ring), 22) * 0.9 + gauss_blur(inside, 6) * 0.6
    # embers
    emb_layer = np.zeros_like(u)
    for _ in range(70):
        t = rng.uniform(-0.95, 0.95)
        _, Rr = circle_through(318)
        c = 318 - Rr
        tip = math.atan2(TIP_DY, TIP_X - c)
        dist = Rr + rng.uniform(30, 190) * (1 - abs(t) ** 2) + rng.uniform(-6, 6)
        ex, ey = c + dist * math.cos(t * tip), CY + dist * math.sin(t * tip)
        rad = rng.uniform(1.5, 4.0)
        emb_layer = np.maximum(emb_layer, np.clip(1 - np.sqrt((xx - ex) ** 2 + (yy - ey) ** 2) / rad, 0, 1) * rng.uniform(0.5, 1))
    fire_total = np.clip(np.maximum.reduce([fire, disc, halo * 0.8, emb_layer]), 0, 1)
    save_add(fire_total, f"{key}_flame_fire.png")

    # white-hot core: flame roots, tip stars, star across the medallion
    hot = np.clip(fire_out * 1.7 - 0.7, 0, 1) * 0.9 + np.clip(fire_in * 1.6 - 0.75, 0, 1) * 0.8
    stars = np.maximum.reduce([
        star(TIP_X - 4, CY - TIP_DY - 8, 130, 80, 7),
        star(TIP_X - 4, CY + TIP_DY + 8, 130, 80, 7),
        star(MED_X, CY, MED_R + 70, MED_R + 60, 6) * np.clip((dm - MED_R + 6) / 4, 0, 1),
    ])
    core = np.clip(np.maximum.reduce([hot, stars, emb_layer * 0.7, disc * 0.35 * (1 - g)]), 0, 1)
    core = np.maximum(core, gauss_blur(stars, 10) * 0.9)
    save_add(core, f"{key}_flame_core.png")


SEALS = [("righteousness", sym.sym_righteousness), ("command", sym.sym_command), ("crusader", sym.sym_crusader),
         ("justice", sym.sym_justice), ("wisdom", sym.sym_wisdom), ("light", sym.sym_light), ("fury", sym.sym_fury)]
for i, (key, fn) in enumerate(SEALS):
    build_simple(key, fn)
    build_flame(key, fn, 11 + i * 3)
    print("built", key)

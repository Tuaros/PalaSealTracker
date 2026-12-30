"""Draws the Echo dots: one small object per crescent style, lit like a real one.

Every shape is built as a height map from parts with their own material, then lit (reflections on metal, soft
light on bone, stone and feathers). Two pictures per shape:
  pip_<style>_tint.png  the parts that take the Seal colour (glass, runes, feathers, fire) and a coloured rim
  pip_<style>.png       everything in its own colour, plus the white highlights; drawn on top
Usage: make_pips.py <Media folder>
"""
import math, os, sys
import cv2
import numpy as np

OUT = sys.argv[1]
S, SIZE = 512, 64       # drawing size (shapes use a 0..100 grid), texture size
K = S / 100
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / K


def blur(a, s): return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s * K)


def noise(scale, seed=0):
    n = np.random.default_rng(seed).random((S, S)).astype(np.float32) - .5
    n = blur(n, scale); return n / (np.abs(n).max() + 1e-6)


def P(points): return np.round(np.array(points, np.float32) * K * 16).astype(np.int32)


def poly(pts):
    m = np.zeros((S, S), np.uint8); cv2.fillPoly(m, [P(pts)], 255, cv2.LINE_AA, 4); return m


def line(pts, w):
    m = np.zeros((S, S), np.uint8); cv2.polylines(m, [P(pts)], False, 255, max(1, int(w * K)), cv2.LINE_AA, 4); return m


def disc(x, y, r): return ((np.hypot(xx - x, yy - y) < r) * 255).astype(np.uint8)


def ring(x, y, a, b, w, ang=0):
    t = math.radians(ang); u = (xx - x) * math.cos(t) + (yy - y) * math.sin(t); v = -(xx - x) * math.sin(t) + (yy - y) * math.cos(t)
    r = np.hypot(u / a, v / b); d = np.abs(r - 1) * min(a, b)
    return ((d < w / 2) * 255).astype(np.uint8)


def curve(*pts, n=24):
    out = []
    for i in range(n + 1):
        t = i / n; q = [np.array(p, float) for p in pts]
        while len(q) > 1: q = [a + (b - a) * t for a, b in zip(q, q[1:])]
        out.append(tuple(q[0]))
    return out


def star(cx, cy, n, r1, r2, rot=-90):
    return [(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.radians(rot + 180 * i / n)),
             cy + (r1 if i % 2 == 0 else r2) * math.sin(math.radians(rot + 180 * i / n))) for i in range(2 * n)]


# colour, metal 0..1, highlight strength, highlight sharpness; tint parts have no own colour
MATS = {
    "gold":  ((1.00, 0.70, 0.24), 1.0, 0.9, 40),
    "steel": ((0.80, 0.84, 0.92), 1.0, 1.0, 50),
    "iron":  ((0.42, 0.43, 0.48), 0.8, 0.6, 25),
    "bone":  ((0.93, 0.85, 0.68), 0.0, 0.25, 14),
    "stone": ((0.46, 0.46, 0.50), 0.0, 0.12, 8),
    "wood":  ((0.45, 0.28, 0.15), 0.0, 0.15, 10),
    "leather": ((0.34, 0.17, 0.09), 0.0, 0.2, 12),
    "dark":  ((0.05, 0.04, 0.05), 0.0, 0.0, 10),
    "glass": (None, 0.0, 1.0, 60),
    "feather": (None, 0.0, 0.12, 10),
    "glow":  (None, 0.0, 0.0, 10),
}
NAMES = list(MATS)


class Obj:
    def __init__(self):
        self.h = np.zeros((S, S), np.float32)
        self.mat = np.full((S, S), -1, np.int32)
        self.hot = np.zeros((S, S), np.float32)     # white-hot light on top

    def add(self, mask, mat, r=6.0, z=0.0, shape="round", rough=0.0, seed=1):
        """r: width of the rounded edge; z: how high the part lies; ridge = straight facets up to the middle"""
        d = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5) / K
        if shape == "round": h = r * np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1))
        elif shape == "ridge": h = d * r
        else: h = np.minimum(d, r)
        if rough: h = h + noise(0.7, seed) * rough + noise(2.2, seed + 1) * rough
        h = h + z
        on = (mask > 127) & ((self.mat < 0) | (h > self.h))
        self.h[on] = h[on]; self.mat[on] = NAMES.index(mat)
        return self

    def carve(self, mask, depth, mat=None):
        m = mask > 127
        self.h -= blur(m.astype(np.float32), 0.5) * depth
        if mat: self.mat[m & (self.mat >= 0)] = NAMES.index(mat)
        return self

    def save(self, name):
        inside = self.mat >= 0
        h = blur(self.h, 0.35)
        gx, gy = cv2.Sobel(h, -1, 1, 0, ksize=3) / 8 * K, cv2.Sobel(h, -1, 0, 1, ksize=3) / 8 * K
        n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
        light = np.array([-.48, -.66, .58]); light /= np.linalg.norm(light)
        half = light + np.array([0, 0, 1]); half /= np.linalg.norm(half)
        diff, nh = np.clip(n @ light, 0, 1), np.clip(n @ half, 0, 1)
        ao = 1 - np.clip((blur(h, 3) - h) * 0.16, 0, 0.6)
        up = -2 * n[..., 2] * n[..., 1]             # where the reflection looks: 1 = sky, -1 = ground
        env = 0.16 + 0.62 * (0.5 + 0.5 * np.tanh(3.2 * up + .3)) + 0.35 * np.exp(-((up - .28) / .16) ** 2) - 0.12 * np.exp(-((up + .12) / .12) ** 2)
        rim = np.clip(1 - cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5) / K / 5, 0, 1) ** 1.5 * inside

        rgb, body_a = np.zeros((S, S, 3), np.float32), np.zeros((S, S), np.float32)
        tint, tint_a = np.zeros((S, S), np.float32), np.zeros((S, S), np.float32)
        spec_all = np.zeros((S, S), np.float32)
        for i, key in enumerate(NAMES):
            m = self.mat == i
            if not m.any(): continue
            col, metal, ks, sharp = MATS[key]
            spec = ks * nh ** sharp
            if col is None:
                if key == "glow": v = np.ones_like(h) * 0.95
                elif key == "glass": v = (0.36 + 0.50 * diff + 0.6 * np.clip(n @ -light * .9 + .15, 0, 1) ** 1.3 + 0.12 * env) * ao   # light also gathers on the far side
                else: v = (0.30 + 0.80 * diff) * ao
                tint[m], tint_a[m], spec_all[m] = v[m], 1, spec[m]
            else:
                c = np.array(col, np.float32)
                shade = metal * env[..., None] * c * 1.15 + (1 - metal * .75) * (0.26 + 0.85 * diff)[..., None] * c
                shade = shade * ao[..., None] + spec[..., None] * (c * .5 + .5 if metal else 1)
                rgb[m], body_a[m] = shade[m], 1
        # coloured rim light on the solid parts: the body lets the tint picture shine through at its edge
        solid = body_a > 0
        tint[solid], tint_a[solid] = 0.95, 1
        body_a = np.where(solid, 1 - 0.5 * rim, 0)
        # highlights and white-hot light over the tinted parts
        white = np.clip(np.where(solid, 0, spec_all) + self.hot, 0, 1)
        rgb = np.where(solid[..., None], rgb * (1 - white[..., None]) + white[..., None], 1.0); body_a = np.maximum(body_a, white)
        # dark contact shadow around everything, so it reads on any background
        shadow = np.clip(blur(inside.astype(np.float32), 1.6) * 1.7, 0, 1) * 0.8 * ~inside
        tint_a = np.maximum(tint_a, shadow)
        self.write(f"pip_{name}_tint.png", np.dstack([tint] * 3), tint_a)
        self.write(f"pip_{name}.png", rgb, body_a)

    @staticmethod
    def write(file, rgb, a):
        rgb = np.clip(rgb, 0, 1).astype(np.float32); a = a.astype(np.float32)
        pm = cv2.resize(rgb * a[..., None], (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        a = cv2.resize(a, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        c = pm / np.maximum(a, 1e-3)[..., None]
        c = c + 0.45 * (c - cv2.GaussianBlur(c, (0, 0), 1.0)) * (a > .9)[..., None]     # a little crisper
        out = np.dstack([c[..., ::-1], a]); cv2.imwrite(os.path.join(OUT, file), (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))


def feather(o, x0, y0, x1, y1, w, z, quill="feather"):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); nx, ny = -dy / L * w, dx / L * w; ux, uy = dx / L, dy / L
    m = poly(curve((x0, y0), (x0 + dx * .35 + nx * 2, y0 + dy * .35 + ny * 2), (x0 + dx * .95 + nx * .9, y0 + dy * .95 + ny * .9), (x1, y1))
             + curve((x1, y1), (x0 + dx * .85 - nx * .7, y0 + dy * .85 - ny * .7), (x0 + dx * .35 - nx * 1.8, y0 + dy * .35 - ny * 1.8), (x0, y0)))
    # barbs: fine grooves slanting away from the shaft
    along = (xx - x0) * ux + (yy - y0) * uy; across = np.abs(-(xx - x0) * uy + (yy - y0) * ux)
    before = o.mat.copy(), o.h.copy()
    o.add(m, "feather", 3.2, z)
    new = (o.h != before[1])
    o.h += np.where(new, 0.42 * np.sin((along - across * 1.1) * 1.9), 0)
    shaft = line([(x0, y0), (x0 + dx * .93, y0 + dy * .93)], 1.7)
    o.add(cv2.bitwise_and(shaft, m), quill, 1, z + 3.2)


o = Obj(); o.add(disc(50, 50, 40), "gold", 6); o.carve(disc(50, 50, 30), 6); o.add(disc(50, 50, 29), "glass", 29, -8); o.save("simple")

# fire: tongues of light, white-hot inside
def fire(cx, top, bottom, w):
    o = Obj()
    t = np.clip((bottom - yy) / (bottom - top), 0, 1)
    sway = (np.sin(t * 5.0 + .6) * 6 + noise(6, 3) * 7) * t
    half = w * np.sqrt(np.clip(1 - (1 - np.clip(t * 2.6, 0, 1)) ** 2, 0, 1)) * (1 - t) ** .75 * 1.25 + 0.01
    d = np.abs(xx - cx - sway) / half
    lick = noise(3, 8) * .55
    f = np.clip(1.15 - d + lick * (0.3 + t), 0, 1) * (t > 0) * (t < 1)
    side = np.zeros_like(f)
    for sx, hgt, off in ((-1, .56, .62), (1, .46, .72)):
        tt = np.clip((bottom - 16 - yy) / ((bottom - top) * hgt), 0, 1)
        dd = np.abs(xx - cx - sx * (w * off + 7 * tt ** 2 - noise(4, 11) * 4 * tt)) / (w * .38 * (1 - tt) ** .8 * np.sqrt(np.clip(tt * 2.5, 0, 1)) + .01)
        side = np.maximum(side, np.clip(1.15 - dd, 0, 1) * (tt > 0) * (tt < 1))
    f = np.maximum(f, side * .85)
    return f

f = fire(50, 4, 95, 27)
a = np.clip(f * 2.6, 0, 1); v = 0.45 + 0.55 * np.clip(f * 1.5, 0, 1)
heat = blur(np.clip((f - .50) * 2.2, 0, 1) * np.clip((yy - 30) / 45, 0, 1), 1.2)
Obj.write("pip_holyflame_tint.png", np.dstack([v] * 3), np.maximum(a, blur(a, 2.5) * .45))
Obj.write("pip_holyflame.png", np.ones((S, S, 3), np.float32), heat * .92)

o = Obj(); o.add(poly(star(50, 50, 8, 47, 20)), "gold", 0.62, 0, "ridge"); o.add(poly(star(50, 50, 8, 34, 18, -67.5)), "gold", 0.5, -1, "ridge")
o.add(disc(50, 50, 21), "gold", 5, 4); o.carve(disc(50, 50, 15), 4); o.add(disc(50, 50, 15), "glass", 15, 0); o.save("radiant")

def rune(o, pts_list, w=7):
    for pts in pts_list:
        o.carve(line(pts, w + 3), 2.5); o.carve(line(pts, w), 1.5, "glow")
        o.hot = np.maximum(o.hot, blur((line(pts, w * .4) > 127).astype(np.float32), .8) * .75)

o = Obj(); o.add(poly([(28, 12), (62, 7), (86, 24), (92, 58), (74, 88), (40, 94), (13, 74), (9, 36)]), "stone", 11, 0, "round", 1.5, 21)
rune(o, [[(41, 78), (41, 24), (64, 40), (41, 56)]]); o.save("runic")

o = Obj()
for i, (x1, y1, w) in enumerate([(94, 74, 8), (95, 54, 9), (86, 33, 9.5), (68, 15, 9.5), (45, 5, 9)]): feather(o, 16 + i, 90 - i, x1, y1, w, i * 1.6)
for i, (x1, y1, w) in enumerate([(62, 72, 7), (54, 54, 7), (40, 42, 7)]): feather(o, 14 + i, 92 - i, x1, y1, w, 9 + i * 1.5)
o.save("wing")

def chain(mat="steel"):
    o = Obj()
    o.add(ring(33, 33, 25, 16, 10.5, 45), mat, 5.2, 0); o.add(ring(67, 67, 25, 16, 10.5, 45), mat, 5.2, 0)
    over = cv2.bitwise_and(ring(33, 33, 25, 16, 10.5, 45), poly([(50, 40), (75, 40), (75, 58), (54, 62)]))
    o.add(over, mat, 5.2, 0); return o
o = Obj(); A, B = ring(32, 32, 26, 17, 11, 45), ring(68, 68, 26, 17, 11, 45)
o.add(A, "steel", 5.5, 0); o.add(B, "steel", 5.5, 0)
cross = cv2.bitwise_and(A, B) > 0
dA = cv2.distanceTransform((A > 127).astype(np.uint8), cv2.DIST_L2, 5) / K
near = blur((cross & (xx > yy)).astype(np.float32), 2.5) > .08       # one link lies over the other on one side, under it on the other
on = near & (A > 127); hh = 5.5 * np.sqrt(np.clip(1 - (1 - np.clip(dA / 5.5, 0, 1)) ** 2, 0, 1)); o.h[on] = hh[on] + 5
o.save("chain")

o = Obj(); o.add(poly([(50, 1), (59, 13), (57.5, 66), (42.5, 66), (41, 13)]), "steel", 0.9, 0, "ridge"); o.h = np.where(o.mat >= 0, 0.95 * (9 - np.abs(xx - 50)) + 1, o.h)   # two clean faces
o.add(line([(50, 70), (50, 88)], 8), "leather", 4, 0)
for y in (75, 80, 85): o.carve(line([(45, y + 1.5), (55, y - 1.5)], 1.2), 1.4)
o.add(poly(curve((22, 60), (34, 70), (50, 66)) + curve((50, 66), (66, 70), (78, 60)) + curve((78, 70), (66, 77), (50, 75)) + curve((50, 75), (34, 77), (22, 70))), "gold", 4, 3)
o.add(disc(50, 71, 5.5), "glass", 5.5, 5); o.add(disc(50, 92, 6.5), "gold", 6.5, 1); o.save("blades")

o = Obj()
for tri in ([(26, 66), (5, 46), (36, 52)], [(40, 46), (32, 8), (55, 33)], [(40, 56), (76, 78), (52, 42)], [(64, 32), (95, 44), (76, 22)], [(20, 80), (40, 94), (28, 66)]):
    o.add(poly(tri), "bone", 0.9, 0, "ridge")
stem = curve((12, 94), (26, 38), (90, 10)); o.add(line(stem, 12.5), "wood", 6.2, 1.5, "round", 1.1, 31); o.save("thorns")

outer = lambda k: [(50 + (x - 50) * k, 48 + (y - 48) * k) for x, y in [(50, 4), (68, 11), (90, 14)] + curve((90, 14), (92, 68), (50, 97)) + curve((50, 97), (8, 68), (10, 14)) + [(32, 11)]]
o = Obj(); o.add(poly(outer(1)), "steel", 6); o.carve(poly(outer(.80)), 4); o.add(poly(outer(.80)), "glass", 0.35, 0, "ridge")
o.add(cv2.bitwise_and(cv2.bitwise_or(line([(50, 0), (50, 100)], 10), line([(0, 40), (100, 40)], 10)), poly(outer(.86))), "gold", 4, 5); o.add(disc(50, 40, 9), "gold", 7, 5.5); o.save("shield")

o = Obj()
def facet(pts, nx, ny, z):       # a flat, tilted face
    m = poly(pts) > 127; c = np.mean(pts, 0); o.h[m] = (z + (xx - c[0]) * nx + (yy - c[1]) * ny)[m]; o.mat[m] = NAMES.index("glass")
T, L1, L2, R2, R1, Bt = (50, 2), (22, 30), (40, 36), (60, 36), (78, 30), (50, 98)
facet([T, L1, L2], .9, .7, 6); facet([T, L2, R2], 0.0, .55, 9); facet([T, R2, R1], -.8, .5, 6)
facet([L1, L2, Bt], .75, -.05, 6); facet([L2, R2, Bt], 0.12, -.22, 9); facet([R2, R1, Bt], -.9, -.25, 6)
for e in ([T, L2, Bt], [T, R2, Bt], [L1, L2, R2, R1]): o.hot = np.maximum(o.hot, blur((line(e, 1.6) > 127).astype(np.float32), .5) * .55)
o.hot *= (o.mat >= 0); o.save("crystal")

def bone(o, x0, y0, x1, y1, w, z=0, seed=41):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    o.add(line([(x0, y0), (x1, y1)], w), "bone", w * .5, z, "round", .5, seed)
    for x, y, s in ((x0, y0, -1), (x1, y1, 1)):
        for t in (-1, 1): o.add(disc(x + s * ux * w * .25 - t * uy * w * .55, y + s * uy * w * .25 + t * ux * w * .55, w * .68), "bone", w * .68, z - .8, "round", .5, seed + 3)
o = Obj(); bone(o, 22, 78, 78, 22, 17); o.save("bone")

def skull(o, cx, cy, k, glow=True):
    q = lambda pts: [(cx + x * k, cy + y * k) for x, y in pts]
    head = poly(q(curve((-30, 10), (-44, -46), (0, -46)) + curve((0, -46), (44, -46), (30, 10)) + [(24, 20), (18, 22), (17, 40), (-17, 40), (-18, 22), (-24, 20)]))
    o.add(head, "bone", 20 * k, 0, "round", .7, 51)
    for s in (-1, 1):
        e = poly(q([(s * 6, 2), (s * 9, -10), (s * 22, -9), (s * 25, 3), (s * 15, 11)]))
        o.carve(e, 7 * k, "dark")
        if glow:
            g = disc(cx + s * 15.5 * k, cy + 0.5 * k, 6.5 * k); o.carve(g, 0, "glow"); o.hot = np.maximum(o.hot, blur((disc(cx + s * 15.5 * k, cy + .5 * k, 3 * k) > 127).astype(np.float32), 1) * .9)
    o.carve(poly(q([(0, 8), (5, 19), (-5, 19)])), 5 * k, "dark")
    o.carve(line(q([(-16, 27), (16, 27)]), 1.8 * k), 3 * k, "dark")
    for x in (-10, -3.5, 3.5, 10): o.carve(line(q([(x, 24), (x, 39)]), 1.8 * k), 3 * k, "dark")
    o.carve(line(q([(-24, 12), (-15, 16)]), 3 * k), 3 * k); o.carve(line(q([(24, 12), (15, 16)]), 3 * k), 3 * k)
o = Obj(); skull(o, 50, 52, 1.04); o.save("boneskull")

o = Obj(); o.add(ring(50, 13, 10, 10, 7), "iron", 3.5, 0, "round", .4, 60)
o.add(poly([(42, 22), (58, 22), (60, 97), (40, 97)]), "iron", 6, 1, "round", .5, 61); o.add(poly([(17, 37), (83, 37), (85, 55), (15, 55)]), "iron", 6, 1, "round", .5, 62)
o.add(disc(50, 46, 12), "gold", 5, 5); o.add(disc(50, 46, 8.5), "glass", 8.5, 7); o.save("gravechain")

o = Obj()
for i in range(8):
    a = math.radians(45 * i - 90); u, v = math.cos(a), math.sin(a); p = lambda r, s, bend=0: (50 + u * r - v * (s + bend), 50 + v * r + u * (s + bend))
    o.add(poly(curve(p(24, -9), p(36, -4), p(49, 7)) + curve(p(49, 7), p(38, 7), p(24, 9))), "bone", 0.9, 0, "ridge", .4, 71 + i)
o.add(ring(50, 50, 24, 24, 13), "bone", 6.5, 2, "round", .9, 75)
core = np.clip(1 - np.hypot(xx - 50, yy - 50) / 19, 0, 1); g = (core > 0) & (o.mat < 0); o.mat[g] = NAMES.index("glow"); o.hot = np.maximum(o.hot, np.clip(core * 1.5 + noise(3, 77) * .35, 0, 1) * (core > .15) * .85 * g); o.save("bonethorns")

pts = []
for a in range(4):
    c = lambda r, d: (50 + r * math.cos(math.radians(90 * a - 90 + d)), 50 + r * math.sin(math.radians(90 * a - 90 + d)))
    pts += curve(c(49, 0), c(9, 45), c(49, 90))
o = Obj(); o.add(poly(pts), "gold", 0.95, 0, "ridge"); o.add(disc(50, 50, 14), "gold", 4, 9); o.add(disc(50, 50, 10), "glass", 10, 12); o.save("classic")

o = Obj(); feather(o, 20, 84, 88, 5, 13, 0, "gold"); o.add(line([(8, 97), (30, 72)], 3.6), "gold", 1.8, 3); o.save("feathered")

o = Obj()
for s in (-1, 1):
    X = lambda x: 50 + s * (x - 50)
    for i, (x1, y1, w) in enumerate([(74, 88, 6.5), (89, 76, 7), (97, 58, 7.5), (97, 38, 8), (90, 16, 8)]): feather(o, X(53), 84 - i * 3, X(x1), y1, w * s, i * 1.5)
    for i, (x1, y1, w) in enumerate([(74, 66, 6), (76, 50, 6), (72, 34, 6)]): feather(o, X(52), 84 - i * 5, X(x1), y1, w * s, 9 + i)
o.add(disc(50, 78, 8), "gold", 5, 12); o.add(disc(50, 78, 5.5), "glass", 5.5, 14); o.save("angelwing")

dia = lambda r: [(50, 50 - r), (50 + r, 50), (50, 50 + r), (50 - r, 50)]
o = Obj(); o.add(poly(dia(49)), "gold", 5); o.carve(poly(dia(37)), 4); o.add(poly(dia(36)), "stone", 3, 0, "round", 1.0, 81)
rune(o, [[(50, 28), (66, 50), (50, 72), (34, 50), (50, 28)]], 5.5); o.save("runearc")

def pattee(k):
    m = np.zeros((S, S), np.uint8)
    for a in range(4):
        r = lambda x, y: (50 + x * math.cos(a * math.pi / 2) - y * math.sin(a * math.pi / 2), 50 + x * math.sin(a * math.pi / 2) + y * math.cos(a * math.pi / 2))
        inset = (1 - k) * 22
        m = cv2.bitwise_or(m, poly([r(-7 + inset * .5, 0)] + curve(r(-7 + inset * .5, -10), r(-9 + inset * .6, -30), r(-20 + inset, -47 + inset)) + curve(r(20 - inset, -47 + inset), r(9 - inset * .6, -30), r(7 - inset * .5, -10)) + [r(7 - inset * .5, 0)]))
    return m
o = Obj(); o.add(pattee(1), "gold", 5); inner = pattee(.76); o.carve(inner, 3); o.add(inner, "glass", 3, .5); o.add(disc(50, 50, 13), "gold", 5, 5); o.add(disc(50, 50, 8.5), "glass", 8.5, 7); o.save("holycross")

r = np.hypot(xx - 50, yy - 50) / 50
Obj.write("pip_glow.png", np.ones((S, S, 3), np.float32), np.clip(1 - r, 0, 1) ** 1.8)

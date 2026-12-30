"""Draws the Echo dots: one small shape per crescent style, plus the soft glow behind them.

White/grey with a dark outline, so the addon can tint them with the Seal colour.
Usage: make_pips.py <Media folder>
"""
import math, os, sys
import cv2
import numpy as np

OUT = sys.argv[1]
S = 512            # drawing size; shapes use a 0..100 grid
SIZE = 64          # texture size
K = S / 100


def P(points):
    return np.round(np.array(points, np.float32) * K).astype(np.int32)


class Pic:
    def __init__(self):
        self.m = np.zeros((S, S), np.uint8)     # shape
        self.d = np.zeros((S, S), np.uint8)     # engraved detail

    def poly(self, pts, v=255): cv2.fillPoly(self.m, [P(pts)], v)
    def disc(self, x, y, r, v=255): cv2.circle(self.m, (int(x * K), int(y * K)), int(r * K), v, -1)
    def ell(self, x, y, a, b, ang=0, v=255, w=-1): cv2.ellipse(self.m, (int(x * K), int(y * K)), (int(a * K), int(b * K)), ang, 0, 360, v, w)
    def line(self, pts, w, v=255): cv2.polylines(self.m, [P(pts)], False, v, int(w * K), cv2.LINE_AA)
    def cut(self, pts, w): cv2.polylines(self.d, [P(pts)], False, 255, int(w * K), cv2.LINE_AA)
    def hole(self, x, y, r): cv2.circle(self.d, (int(x * K), int(y * K)), int(r * K), 255, -1)

    def save(self, name):
        m = self.m.astype(np.float32) / 255
        d = cv2.GaussianBlur(self.d.astype(np.float32) / 255, (0, 0), 2) * m
        r = int(4.5 * K)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        outline = cv2.GaussianBlur(cv2.dilate(m, k), (0, 0), 3)
        h = cv2.GaussianBlur(m, (0, 0), 14)
        light = (cv2.Sobel(h, -1, 1, 0, ksize=5) + cv2.Sobel(h, -1, 0, 1, ksize=5)) * 0.35
        yy = np.linspace(0, 1, S, dtype=np.float32)[:, None]
        shade = np.clip(0.86 + light - 0.22 * yy, 0.35, 1) * (1 - 0.8 * d)
        value = shade * m + 0.04 * (1 - m)
        alpha = np.maximum(m, outline * 0.85)
        prem = cv2.resize(value * alpha, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        value = np.where(alpha > 1e-3, prem / np.maximum(alpha, 1e-3), 0)
        g = (np.clip(value, 0, 1) * 255 + .5).astype(np.uint8)
        a = (np.clip(alpha, 0, 1) * 255 + .5).astype(np.uint8)
        cv2.imwrite(os.path.join(OUT, f"pip_{name}.png"), np.dstack([g, g, g, a]))


def star(cx, cy, n, r1, r2, rot=-90):
    return [(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.radians(rot + 180 * i / n)),
             cy + (r1 if i % 2 == 0 else r2) * math.sin(math.radians(rot + 180 * i / n))) for i in range(2 * n)]


def curve(*pts, n=24):
    """Bezier through the control points."""
    out = []
    for i in range(n + 1):
        t = i / n
        q = [np.array(p, float) for p in pts]
        while len(q) > 1:
            q = [a + (b - a) * t for a, b in zip(q, q[1:])]
        out.append(tuple(q[0]))
    return out


p = Pic(); p.disc(50, 50, 27); p.save("simple")

p = Pic()   # flame
p.poly(curve((52, 6), (60, 30), (92, 48), (76, 84), (50, 92)) + curve((50, 92), (18, 90), (12, 56), (34, 38)) + curve((34, 38), (38, 52), (46, 42), (52, 6)))
p.d[:] = 0; cv2.fillPoly(p.d, [P(curve((52, 48), (52, 60), (72, 68), (60, 86), (50, 86)) + curve((50, 86), (30, 84), (36, 66), (52, 48)))], 110)
p.save("holyflame")

p = Pic(); p.poly(star(50, 50, 8, 44, 21)); p.disc(50, 50, 23); p.save("radiant")

p = Pic(); p.disc(50, 50, 38); p.cut([(43, 74), (43, 26), (62, 40), (43, 52)], 7); p.save("runic")

def feathers(rows, name):
    p = Pic()
    for (x0, y0, x1, y1, w) in rows:
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); nx, ny = -dy / L * w, dx / L * w
        mx, my = x0 + dx * .45, y0 + dy * .45
        p.poly(curve((x0, y0), (mx + nx * 2, my + ny * 2), (x1, y1)) + curve((x1, y1), (mx - nx * 2, my - ny * 2), (x0, y0)))
    for (x0, y0, x1, y1, w) in rows:
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); nx, ny = -dy / L * w, dx / L * w
        p.cut(curve((x0, y0), (x0 + dx * .45 + nx * 2, y0 + dy * .45 + ny * 2), (x1, y1)), 1.8)
    p.save(name)

feathers([(24, 82, 30, 12, 9), (26, 82, 52, 16, 9), (28, 84, 72, 28, 9), (30, 86, 86, 46, 9), (32, 88, 90, 66, 8)], "wing")

p = Pic()   # two links
p.ell(36, 36, 25, 16, 45, w=int(10 * K)); p.ell(64, 64, 25, 16, 45, w=int(10 * K)); p.save("chain")

p = Pic()   # sword
p.poly([(50, 4), (59, 16), (57, 66), (43, 66), (41, 16)]); p.poly([(26, 64), (74, 64), (72, 73), (28, 73)])
p.line([(50, 72), (50, 88)], 8); p.disc(50, 91, 6); p.cut([(50, 16), (50, 62)], 2.5); p.save("blades")

p = Pic()   # thorn twig
p.line(curve((16, 86), (30, 40), (84, 14)), 11)
p.poly([(24, 60), (6, 40), (38, 46)]); p.poly([(44, 38), (38, 8), (60, 30)]); p.poly([(36, 58), (64, 70), (50, 42)]); p.poly([(60, 36), (90, 46), (74, 24)])
p.save("thorns")

p = Pic()   # shield
p.poly([(50, 8), (84, 18)] + curve((84, 18), (88, 66), (50, 94)) + curve((50, 94), (12, 66), (16, 18)))
p.cut([(50, 14), (50, 86)], 4); p.cut([(20, 42), (80, 42)], 4); p.save("shield")

p = Pic()   # gem
p.poly([(50, 4), (76, 36), (50, 96), (24, 36)]); p.cut([(24, 36), (76, 36)], 2.5); p.cut([(50, 4), (40, 36), (50, 94)], 2.5); p.cut([(50, 4), (60, 36), (50, 94)], 2.5); p.save("crystal")

p = Pic()   # bone
p.line([(30, 70), (70, 30)], 15)
for x, y in ((20, 70), (30, 80), (70, 20), (80, 30)): p.disc(x, y, 12)
p.save("bone")

p = Pic()   # skull
p.ell(50, 42, 34, 33); p.poly([(32, 62), (68, 62), (65, 90), (35, 90)])
p.hole(37, 47, 9); p.hole(63, 47, 9); cv2.fillPoly(p.d, [P([(50, 56), (56, 67), (44, 67)])], 255)
for x in (43, 50, 57): p.cut([(x, 76), (x, 90)], 2.5)
p.save("boneskull")

p = Pic()   # grave cross hanging on a link
p.ell(50, 16, 11, 10, 0, w=int(6 * K)); p.poly([(43, 26), (57, 26), (60, 96), (40, 96)]); p.poly([(20, 42), (80, 42), (80, 57), (20, 57)])
p.hole(50, 49, 5); p.save("gravechain")

p = Pic(); p.poly(star(50, 50, 7, 46, 25)); p.disc(50, 50, 27); p.hole(50, 50, 15); p.save("bonethorns")   # ring of thorns

p = Pic()   # four-pointed star
pts = []
for a in range(4):
    c = [(50 + 46 * math.cos(math.radians(90 * a - 90 + o)), 50 + 46 * math.sin(math.radians(90 * a - 90 + o))) for o in (0, 90)]
    pts += curve(c[0], (50 + 6 * math.cos(math.radians(90 * a - 45)), 50 + 6 * math.sin(math.radians(90 * a - 45))), c[1])
p.poly(pts); p.disc(50, 50, 13); p.save("classic")

p = Pic()   # one feather
p.poly(curve((22, 84), (18, 34), (84, 8)) + curve((84, 8), (78, 66), (22, 84))); p.line([(10, 94), (34, 68)], 5)
p.cut(curve((24, 80), (44, 52), (80, 12)), 3); p.cut([(40, 60), (28, 50)], 2.5); p.cut([(52, 46), (42, 34)], 2.5); p.cut([(50, 50), (62, 54)], 2.5); p.save("feathered")

def pair(rows):    # both wings
    return rows + [(100 - a, b, 100 - c, d, w) for a, b, c, d, w in rows]

feathers(pair([(48, 78, 8, 22, 9), (48, 82, 6, 44, 8), (48, 86, 14, 66, 7), (49, 66, 26, 14, 8)]), "angelwing")

p = Pic(); p.poly([(50, 4), (94, 50), (50, 96), (6, 50)]); p.cut([(50, 24), (74, 50), (50, 76), (26, 50), (50, 24)], 5); p.cut([(50, 40), (50, 60)], 6); p.save("runearc")

p = Pic()   # holy cross with flared arms
for a in range(4):
    r = lambda x, y: (50 + x * math.cos(a * math.pi / 2) - y * math.sin(a * math.pi / 2), 50 + x * math.sin(a * math.pi / 2) + y * math.cos(a * math.pi / 2))
    p.poly([r(-6, 0), r(-17, -44), r(17, -44), r(6, 0)])
p.disc(50, 50, 13); p.hole(50, 50, 5); p.save("holycross")

yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) + .5
r = np.hypot(xx - SIZE / 2, yy - SIZE / 2) / (SIZE / 2)
a = np.clip(1 - r, 0, 1) ** 1.8
cv2.imwrite(os.path.join(OUT, "pip_glow.png"), np.dstack([np.full((SIZE, SIZE, 3), 255, np.uint8), (a * 255 + .5).astype(np.uint8)]))

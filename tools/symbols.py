import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
S = 1024
C = S / 2


def new_mask():
    return Image.new("L", (S, S), 0)


def chaikin(points, rounds=3, closed=True):
    pts = list(points)
    for _ in range(rounds):
        out = []
        n = len(pts)
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            p, q = pts[i], pts[(i + 1) % n]
            out.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            out.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        if not closed:
            out = [pts[0]] + out + [pts[-1]]
        pts = out
    return pts


def rotate_mask(m, deg):
    return m.rotate(deg, resample=Image.BICUBIC, center=(C, C))


def union(*ms):
    out = ms[0]
    for m in ms[1:]:
        out = ImageChops.lighter(out, m)
    return out


def subtract(a, b):
    return ImageChops.subtract(a, b)


# ---------------------------------------------------------------- symbols
def sym_righteousness():
    # a war hammer with a small radiant burst behind its head
    m = new_mask(); d = ImageDraw.Draw(m)
    d.rounded_rectangle((484, 400, 540, 800), 18, fill=255)               # handle
    d.rounded_rectangle((470, 690, 554, 712), 8, fill=255)                # grip band
    d.ellipse((468, 780, 556, 868), fill=255)                             # pommel
    # a heavy flared head: wide striking faces on both sides
    head = [(250, 230), (330, 268), (694, 268), (774, 230), (774, 470), (694, 432), (330, 432), (250, 470)]
    d.polygon(head, fill=255)
    d.rounded_rectangle((450, 220, 574, 480), 20, fill=255)               # socket
    d.polygon([(512, 140), (556, 222), (468, 222)], fill=255)             # top spike
    cut = new_mask(); dc = ImageDraw.Draw(cut)                            # engraved diamonds on the faces
    for cx in (330, 694):
        dc.polygon([(cx, 312), (cx + 34, 350), (cx, 388), (cx - 34, 350)], fill=255)
    return subtract(m, cut)


def sword_mask():
    m = new_mask(); d = ImageDraw.Draw(m)
    d.polygon([(512, 150), (548, 220), (548, 600), (476, 600), (476, 220)], fill=255)   # blade
    d.rounded_rectangle((392, 596, 632, 640), 14, fill=255)                             # crossguard
    d.ellipse((376, 600, 412, 636), fill=255); d.ellipse((612, 600, 648, 636), fill=255)
    d.rectangle((492, 640, 532, 760), fill=255)                                          # grip
    d.ellipse((478, 750, 546, 818), fill=255)                                            # pommel
    cut = new_mask(); ImageDraw.Draw(cut).rectangle((506, 240, 518, 570), fill=255)      # fuller
    return subtract(m, cut)


def sym_command():
    s = sword_mask()
    m = union(rotate_mask(s, 38), rotate_mask(s, -38))
    d = ImageDraw.Draw(m)                                                 # a small crown above the cross
    d.polygon([(420, 300), (446, 220), (480, 270), (512, 190), (544, 270), (578, 220), (604, 300)], fill=255)
    return m


def sym_crusader():
    m = new_mask(); d = ImageDraw.Draw(m)
    for k in range(4):
        a = math.radians(90 * k)
        def P(r, w):
            return (C + r * math.cos(a) - w * math.sin(a), C + r * math.sin(a) + w * math.cos(a))
        arm = [P(60, -55), P(330, -150), P(300, 0), P(330, 150), P(60, 55)]
        d.polygon(arm, fill=255)
    d.ellipse((C - 95, C - 95, C + 95, C + 95), fill=255)
    cut = new_mask(); dc = ImageDraw.Draw(cut)
    dc.ellipse((C - 52, C - 52, C + 52, C + 52), fill=255)
    m = subtract(m, cut)
    ImageDraw.Draw(m).ellipse((C - 30, C - 30, C + 30, C + 30), fill=255)
    return m


def sym_justice():
    m = new_mask(); d = ImageDraw.Draw(m)
    d.rectangle((496, 250, 528, 760), fill=255)                           # pillar
    d.polygon([(512, 180), (548, 240), (476, 240)], fill=255)             # finial
    d.rounded_rectangle((260, 270, 764, 302), 14, fill=255)               # beam
    d.ellipse((240, 262, 290, 312), fill=255); d.ellipse((734, 262, 784, 312), fill=255)
    for x in (265, 759):                                                  # chains
        d.line([(x, 300), (x - 85, 540)], fill=255, width=12)
        d.line([(x, 300), (x + 85, 540)], fill=255, width=12)
        d.chord((x - 120, 440, x + 120, 620), 0, 180, fill=255)           # pans
    d.polygon([(400, 820), (624, 820), (580, 760), (444, 760)], fill=255) # base
    return m


def sym_light():
    m = new_mask(); d = ImageDraw.Draw(m)
    for k in range(16):
        a = math.radians(k * 22.5 - 90)
        r = 340 if k % 2 == 0 else 250
        w = math.radians(7 if k % 2 == 0 else 6)
        d.polygon([(C + r * math.cos(a), C + r * math.sin(a)),
                   (C + 120 * math.cos(a - w * 2.4), C + 120 * math.sin(a - w * 2.4)),
                   (C + 120 * math.cos(a + w * 2.4), C + 120 * math.sin(a + w * 2.4))], fill=255)
    d.ellipse((C - 150, C - 150, C + 150, C + 150), fill=255)
    cut = new_mask(); ImageDraw.Draw(cut).ellipse((C - 118, C - 118, C + 118, C + 118), fill=255)
    m = subtract(m, cut)
    ImageDraw.Draw(m).ellipse((C - 92, C - 92, C + 92, C + 92), fill=255)
    return m


def sym_wisdom():
    # an eye inside a triangle-free almond, with rays of insight above
    def almond(scale):
        top = [(C + x, C - 180 * scale * math.cos(x / (330 * scale) * math.pi / 2) ** 1.2) for x in np.linspace(-330 * scale, 330 * scale, 60)]
        bot = [(C + x, C + 180 * scale * math.cos(x / (330 * scale) * math.pi / 2) ** 1.2) for x in np.linspace(330 * scale, -330 * scale, 60)]
        mm = new_mask(); ImageDraw.Draw(mm).polygon(top + bot, fill=255)
        return mm
    m = subtract(almond(1.0), almond(0.82))
    d = ImageDraw.Draw(m)
    d.ellipse((C - 120, C - 120, C + 120, C + 120), fill=255)             # iris
    cut = new_mask(); dc = ImageDraw.Draw(cut)
    dc.ellipse((C - 52, C - 52, C + 52, C + 52), fill=255)                # pupil
    m = subtract(m, cut)
    d = ImageDraw.Draw(m)
    d.ellipse((C - 26, C - 70, C + 14, C - 30), fill=255)                 # catch light
    for k, ang in enumerate((-60, -90, -120, -75, -105)):
        a = math.radians(ang)
        r0, r1 = (225, 330) if k < 3 else (235, 290)
        d.line([(C + r0 * math.cos(a), C + r0 * math.sin(a)), (C + r1 * math.cos(a), C + r1 * math.sin(a))], fill=255, width=22 if k < 3 else 14)
    for ang in (90, 70, 110):                                             # lower lashes
        a = math.radians(ang)
        d.line([(C + 220 * math.cos(a), C + 220 * math.sin(a)), (C + 280 * math.cos(a), C + 280 * math.sin(a))], fill=255, width=14)
    return m


def sym_fury():
    pts = [(512, 840), (390, 800), (320, 700), (318, 580), (370, 470), (360, 380), (300, 300),
           (410, 330), (470, 410), (455, 280), (520, 150), (560, 260), (600, 340), (640, 250),
           (700, 380), (720, 520), (690, 640), (720, 600), (730, 700), (640, 800)]
    m = new_mask(); ImageDraw.Draw(m).polygon(chaikin(pts, 4), fill=255)
    inner = [(512, 800), (440, 760), (420, 670), (460, 580), (470, 500), (520, 560), (560, 470),
             (600, 560), (610, 680), (580, 770)]
    cut = new_mask(); ImageDraw.Draw(cut).polygon(chaikin(inner, 4), fill=255)
    m = subtract(m, cut)
    core = [(512, 780), (470, 740), (470, 680), (512, 620), (545, 680), (550, 740)]
    ImageDraw.Draw(m).polygon(chaikin(core, 4), fill=255)
    return m



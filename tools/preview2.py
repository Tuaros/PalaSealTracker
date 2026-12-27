"""Contact sheet: each seal as a pair of crescents (left mirrored), both styles, default colours, over a dark scene."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MEDIA, OUT = sys.argv[1], sys.argv[2]
ONLY = sys.argv[3] if len(sys.argv) > 3 else None
SEALS = [("righteousness", "Righteousness", (1.00, 0.85, 0.10)), ("command", "Command", (0.90, 0.10, 0.10)),
         ("crusader", "the Crusader", (1.00, 0.55, 0.00)), ("justice", "Justice", (0.20, 0.40, 1.00)),
         ("wisdom", "Wisdom", (0.60, 0.20, 1.00)), ("light", "Light", (1.00, 1.00, 1.00)),
         ("fury", "Fury", (0.80, 0.20, 0.60))]
if ONLY:
    SEALS = [s for s in SEALS if s[0] in ONLY.split(",")]


def load(name):
    return np.asarray(Image.open(os.path.join(MEDIA, name)).convert("RGBA"), np.float32) / 255


def light(c):
    return tuple(v + (1 - v) * 0.6 for v in c)


def draw_side(dst, x, y, layers):
    """layers: list of (array, mode, tint); modes 'add' or 'blend'"""
    h, w = layers[0][0].shape[:2]
    region = dst[y:y + h, x:x + w]
    for arr, mode, tint in layers:
        a = arr[..., 3:4]
        col = arr[..., :3] * np.array(tint, np.float32)
        if mode == "add":
            region += col * a
        else:
            region[:] = region * (1 - a) + col * a
    np.clip(region, 0, 1, out=region)


def pair(dst, cx, y, layers, gap):
    w = layers[0][0].shape[1]
    draw_side(dst, cx + gap, y, layers)
    draw_side(dst, cx - gap - w, y, [(arr[:, ::-1], m, t) for arr, m, t in layers])


cellW, cellH = 680, 560
cols = min(4, len(SEALS) * 2)
rows = (len(SEALS) * 2 + cols - 1) // cols
img = np.zeros((rows * cellH + 20, cols * cellW, 3), np.float32)
img[:] = np.array([0.05, 0.09, 0.16])
labels = []
i = 0
for key, label, col in SEALS:
    for style in ("flame", "simple"):
        cx = (i % cols) * cellW + cellW // 2
        y = (i // cols) * cellH + 10
        if style == "simple":
            layers = [(load(f"{key}_simple_glow.png"), "add", col), (load(f"{key}_simple_core.png"), "add", light(col))]
        else:
            layers = [(load(f"{key}_flame_fire.png"), "add", col), (load(f"{key}_flame_metal.png"), "blend", (1, 1, 1)),
                      (load(f"{key}_flame_core.png"), "add", light(col))]
        pair(img, cx, y, layers, 60)
        labels.append((cx, y + 515, f"Seal of {label} - {'Detailed' if style == 'flame' else 'Simple'}"))
        i += 1
out = Image.fromarray((img * 255).astype(np.uint8))
d = ImageDraw.Draw(out)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
except OSError:
    font = ImageFont.load_default()
for cx, y, text in labels:
    tw = d.textlength(text, font=font)
    d.text((cx - tw / 2, y), text, fill=(235, 215, 160), font=font)
out.save(OUT)

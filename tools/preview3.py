"""Contact sheet of crescent styles, composited like the game does (additive glow, normal-blend metal)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MEDIA, OUT = sys.argv[1], sys.argv[2]
ENTRIES = []   # (label, layer files, colour, flames)
SEAL_COLORS = {"righteousness": (1.00, 0.85, 0.10), "command": (0.90, 0.10, 0.10), "crusader": (1.00, 0.55, 0.00),
               "justice": (0.20, 0.40, 1.00), "wisdom": (0.60, 0.20, 1.00), "light": (1.00, 1.00, 1.00), "fury": (0.80, 0.20, 0.60), "warning": (1.00, 0.05, 0.03)}


def style_files(style, seal):
    if style == "simple":
        return [(f"{seal}_simple_glow.png", "add", "c"), (f"{seal}_simple_core.png", "add", "l")]
    if style == "holyflame":
        return [(f"{seal}_flame_fire.png", "add", "c"), (f"{seal}_flame_metal.png", "blend", "w"), (f"{seal}_flame_core.png", "add", "l")]
    out = [(f"style_{style}_fire.png", "add", "c")]
    if os.path.exists(os.path.join(MEDIA, f"style_{style}_metal.png")):
        out.append((f"style_{style}_metal.png", "blend", "w"))
    out.append((f"style_{style}_core.png", "add", "l"))
    return out


spec = sys.argv[3] if len(sys.argv) > 3 else ""
for item in spec.split(";"):
    if not item:
        continue
    style, seal, flames, label = item.split(":")
    ENTRIES.append((label, style_files(style, seal), SEAL_COLORS[seal], flames == "1"))


def load(name):
    return np.asarray(Image.open(os.path.join(MEDIA, name)).convert("RGBA"), np.float32) / 255


def composite(dst, x, y, files, col, flames, mirror):
    light = tuple(v + (1 - v) * 0.6 for v in col)
    layers = []
    if flames:
        layers += [("overlay_flames_fire.png", "add", "c"), ("overlay_flames_core.png", "add", "l")]
    layers += files
    for name, mode, tint in layers:
        arr = load(name)
        if mirror:
            arr = arr[:, ::-1]
        h, w = arr.shape[:2]
        region = dst[y:y + h, x:x + w]
        t = {"c": col, "l": light, "w": (1, 1, 1)}[tint]
        a = arr[..., 3:4]
        c = arr[..., :3] * np.array(t, np.float32)
        if mode == "add":
            region += c * a
        else:
            region[:] = region * (1 - a) + c * a
        np.clip(region, 0, 1, out=region)


cellW, cellH, gap = 660, 560, 50
cols = 4
rows = (len(ENTRIES) + cols - 1) // cols
img = np.zeros((rows * cellH + 10, cols * cellW, 3), np.float32)
img[:] = (0.05, 0.08, 0.14)
labels = []
for i, (label, files, col, flames) in enumerate(ENTRIES):
    cx = (i % cols) * cellW + cellW // 2
    y = (i // cols) * cellH + 12
    composite(img, cx + gap, y, files, col, flames, False)
    composite(img, cx - gap - 256, y, files, col, flames, True)
    labels.append((cx, y + 516, label))
out = Image.fromarray((img * 255).astype(np.uint8))
d = ImageDraw.Draw(out)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
for cx, y, text in labels:
    d.text((cx - d.textlength(text, font=font) / 2, y), text, fill=(235, 215, 160), font=font)
out.save(OUT)

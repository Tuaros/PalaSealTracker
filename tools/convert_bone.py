"""Turns the SealGlow crescents into PalaSealTracker layers.

Usage: convert_bone.py <folder with the SealGlow art> <Media folder> [style,style...]

Bone, Bone Skull, Grave Chain and Bone Thorns:

The bone itself stays bone-coloured (metal layer, not tinted); the golden glow and the flames are
separated by colour (bright + saturated) into the fire/core layers, so they take the Seal colour.
The *_flame pictures are the same art at 1254 px, so they are scaled to 1024 first and then placed
exactly like the plain ones: switching Flames on does not move the bones.

The golden crescents (GOLDEN) are pure light: the whole picture becomes fire/core layers, so all of it
takes the Seal colour.
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

UP, OUT = sys.argv[1], sys.argv[2]
SOURCES = {
    "bone": ("crescent_bone.png", "crescent_bone_flame.png"),
    "boneskull": ("crescent_boneskull.png", "crescent_boneskull_flame.png"),
    "gravechain": ("crescent_chain.png", "crescent_chain_flame.png"),
    "bonethorns": ("crescent_thorns.png", None),            # already burns in the plain picture
    "classic": ("crescent.png", "crescent_flame.png"),
    "feathered": ("crescent_feather.png", "crescent_feather_flame.png"),
    "angelwing": ("crescent_plainwing.png", "crescent_plainwing_flame.png"),
    "runearc": ("crescent_runic.png", "crescent_runic_flame.png"),
    "holycross": ("crescent_cross.png", "crescent_cross_flame.png"),
}
GOLDEN = {"classic", "feathered", "angelwing", "runearc", "holycross"}
LOW_SATURATION = {"bonethorns"}                             # pale flames: separate them by a lower threshold
W, H = 512, 1024
SCALE, LEFT = 0.95, 92


def load_rgba(path):
    im = Image.open(path)
    if im.size != (1024, 1024):
        im = im.resize((1024, 1024), Image.LANCZOS)
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    rgb = a[..., :3]
    if im.mode == "RGBA" and a[..., 3].min() < 0.5:
        alpha = a[..., 3]
    else:                                   # black background: brightness becomes opacity
        alpha = np.clip((rgb.max(-1) - 0.03) / 0.22, 0, 1)
        rgb = np.clip(rgb / np.maximum(alpha, 1e-3)[..., None], 0, 1)
    return rgb, alpha


def place(arr, bx0, cy):
    """move from the 1024 source canvas to our 512x1024 canvas"""
    out_shape = (H, W) + arr.shape[2:]
    img = arr
    # affine: dst = (src - (bx0, cy)) * SCALE + (LEFT, H/2)  ->  src = (dst - (LEFT, H/2)) / SCALE + (bx0, cy)
    from scipy.ndimage import affine_transform
    if arr.ndim == 2:
        return affine_transform(arr, [1 / SCALE, 1 / SCALE], offset=[cy - (H / 2) / SCALE, bx0 - LEFT / SCALE],
                                output_shape=out_shape, order=1, cval=0.0)
    return np.dstack([place(arr[..., c], bx0, cy) for c in range(arr.shape[2])])


def blur(a, s):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s)), np.float32) / 255


def save_add(a, name):
    a = np.clip(a, 0, 1)
    img = Image.fromarray(np.dstack([np.full((H, W), 255, np.uint8)] * 3 + [(a * 255).astype(np.uint8)]), "RGBA")
    img.convert("RGBa").resize((W // 2, H // 2), Image.LANCZOS).convert("RGBA").save(os.path.join(OUT, name), optimize=True)


def save_metal(rgb, a, name):
    data = np.dstack([np.clip(rgb, 0, 1) * 255, np.clip(a, 0, 1)[..., None] * 255]).astype(np.uint8)
    Image.fromarray(data, "RGBA").convert("RGBa").resize((W // 2, H // 2), Image.LANCZOS).convert("RGBA").save(
        os.path.join(OUT, name), optimize=True)


def split_golden(rgb, alpha, name):
    # gold art: red is always full, so the detail is in green and blue (dark gold .. white)
    light = rgb @ np.array([0.30, 0.45, 0.25], np.float32)
    if name == "angelwing":                 # a broad bright shape: darker, so the feathers stay visible
        fire = alpha * np.clip((light - 0.30) / 0.70, 0, 1) ** 1.9
        hot = alpha * np.clip((rgb[..., 2] - 0.70) / 0.3, 0, 1) * 0.55
    else:
        fire = alpha * np.clip((light - 0.12) / 0.62, 0, 1) ** 1.25
        hot = alpha * np.clip((rgb[..., 2] - 0.45) / 0.5, 0, 1)
    halo = blur(fire, 8) * 0.45 + blur(fire, 24) * 0.3
    save_add(np.maximum(fire, halo * (1 - 0.6 * alpha)), f"style_{name}_fire.png")
    save_add(hot * 0.9, f"style_{name}_core.png")


def split(rgb, alpha, name, glow_boost, s0=0.38):
    v = rgb.max(-1)
    s = (v - rgb.min(-1)) / np.maximum(v, 1e-3)
    glowy = np.clip((s - s0) / 0.28, 0, 1) * np.clip((v - 0.3) / 0.3, 0, 1)
    fire = alpha * glowy * v
    metal_a = alpha * (1 - glowy)
    # the bone keeps its colour, a little less yellow so the Seal colour reads around it
    grey = rgb.mean(-1, keepdims=True)
    metal_rgb = grey + (rgb - grey) * 0.55
    halo = blur(alpha, 10) * 0.55 + blur(alpha, 26) * 0.35
    save_metal(metal_rgb, metal_a, f"style_{name}_metal.png")
    save_add(np.clip(np.maximum(fire * glow_boost, halo), 0, 1), f"style_{name}_fire.png")
    save_add(np.clip(alpha * glowy * np.clip((v - 0.78) / 0.2, 0, 1), 0, 1), f"style_{name}_core.png")


ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else list(SOURCES)
for key in ONLY:
    plain, flame = SOURCES[key]
    rgb, alpha = load_rgba(os.path.join(UP, plain))
    ys, xs = np.nonzero(alpha > 0.1)
    bx0, cy = xs.min(), (ys.min() + ys.max()) / 2
    for picture, name, boost in ((plain, key, 1.3), (flame, key + "_flame", 1.15)):
        if not picture:
            continue
        rgb, alpha = load_rgba(os.path.join(UP, picture))
        rgb, alpha = place(rgb, bx0, cy), place(alpha, bx0, cy)
        if key in GOLDEN:
            split_golden(rgb, alpha, name)
        else:
            split(rgb, alpha, name, boost, 0.22 if key in LOW_SATURATION else 0.38)
    print("converted", key)

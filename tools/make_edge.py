"""Draws edge_glow.png: a white frame of light along the screen edges, tinted by the addon.  Usage: make_edge.py <Media folder>"""
import os, sys
import numpy as np
from PIL import Image

W, H = 512, 256
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
aspect = 16 / 9
dx = np.minimum(xx + .5, W - xx - .5) / W * aspect      # distances in screen heights
dy = np.minimum(yy + .5, H - yy - .5) / H
side = lambda d: np.clip(1 - d / 0.20, 0, 1) ** 2.2
a = 1 - (1 - side(dx)) * (1 - side(dy))
Image.fromarray(np.dstack([np.full((H, W, 3), 255, np.uint8), (a * 255 + .5).astype(np.uint8)]), "RGBA").save(
    os.path.join(sys.argv[1], "edge_glow.png"), optimize=True)

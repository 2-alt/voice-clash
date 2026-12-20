"""
Finds enemy level badges (small crimson squares with a white number) in a
game image cropped to the game area (inside the black bars).
"""
import numpy as np
from scipy import ndimage

# Areas to ignore, as fractions of the game area (x0, y0, x1, y1):
# enemy tower health bars, the trainer name, the timer, and the card bar.
IGNORE = [
    (0.00, 0.00, 0.45, 0.06),   # trainer name
    (0.80, 0.00, 1.00, 0.06),   # time left
    (0.15, 0.12, 0.35, 0.17),   # enemy left tower bar
    (0.67, 0.12, 0.87, 0.17),   # enemy right tower bar
    (0.40, 0.00, 0.60, 0.04),   # enemy king tower bar
    (0.00, 0.80, 1.00, 1.00),   # card bar
]

def find_badges(a):
    a = a[..., :3].astype(int)
    H, W = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (r > 110) & (r - g > 80) & (b > 30) & (b < 120) & (g < 80)
    for fx0, fy0, fx1, fy1 in IGNORE:
        m[int(fy0 * H):int(fy1 * H), int(fx0 * W):int(fx1 * W)] = False
    m = ndimage.binary_closing(m, iterations=2)
    lab, _ = ndimage.label(m)
    out = []
    for s in ndimage.find_objects(lab):
        y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
        h = y1 - y0
        if not 6 <= h <= 22:
            continue
        if x1 - x0 > h * 1.25:      # health bar stuck to the badge: keep the square part
            x1 = x0 + h
        w = x1 - x0
        if not (6 <= w <= 22 and 0.6 < w / h < 1.6):
            continue
        if (a[y0:y1, x0:x1].min(axis=2) > 150).mean() > 0.08:   # white number inside
            out.append((x0, y0, x1, y1))
    return out
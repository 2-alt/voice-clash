"""
Recognises enemy troops by comparing a drop's picture with your labelled
examples in  troops/<name>/*.png  (made with label_troops.py).
No training step .
"""
import os
import numpy as np
from PIL import Image

TROOP_DIR = "troops"
CROP_SIZE = (64, 64)      # every drop picture is stored at this size
MIN_SCORE = 0.55          # below this it says "enemy" without a name

_examples = []            # (name, badge count, feature vector)

def _feature(img):
    """Small colour picture + colour histogram, normalised."""
    img = img.convert("RGB").resize(CROP_SIZE)
    small = np.asarray(img.resize((16, 16)), dtype=np.float32).ravel()
    small -= small.mean()
    small /= np.linalg.norm(small) + 1e-6
    hsv = np.asarray(img.convert("HSV"), dtype=np.int32)
    keep = hsv[..., 1] > 60                     # ignore grey/white/grass-pale pixels
    hist, _ = np.histogram(hsv[..., 0][keep], bins=24, range=(0, 256))
    hist = hist.astype(np.float32)
    hist /= np.linalg.norm(hist) + 1e-6
    return np.concatenate([small, hist])

def _count_from_name(fname):
    try:
        return int(os.path.splitext(fname)[0].rsplit("_", 1)[1])
    except (IndexError, ValueError):
        return None

def load():
    _examples.clear()
    if os.path.isdir(TROOP_DIR):
        for name in sorted(os.listdir(TROOP_DIR)):
            folder = os.path.join(TROOP_DIR, name)
            if not os.path.isdir(folder):
                continue
            for f in os.listdir(folder):
                if f.endswith(".png"):
                    img = Image.open(os.path.join(folder, f))
                    _examples.append((name, _count_from_name(f), _feature(img)))
    return sorted({n for n, _, _ in _examples})

def identify(img, count=None):
    """Returns (name or None, score). Score is out of 2 (picture + colours)."""
    if not _examples:
        return None, 0.0
    f = _feature(img)
    best, score = None, -9.0
    for name, n, ex in _examples:
        s = float(f @ ex)
        if count is not None and n is not None and n != count:
            s -= 0.3 * min(abs(n - count), 2)    # 4 badges is more likely goblins than a Giant
        if s > score:
            best, score = name, s
    return (best if score >= MIN_SCORE else None), score
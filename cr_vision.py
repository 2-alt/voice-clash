"""
Sees the game screen with DXcam and works out which card is in each hand slot.
Card pictures are stored in the  cards/  folder (made by capture_cards.py).
"""
import os
import numpy as np
from PIL import Image

from cr_play import REF_W, REF_H, CARD_X

CARD_DIR = "cards"
CARD_BOX = (44, 903, 1027)        # half-width, top, bottom of a card in the reference screenshot
MATCH_SIZE = (22, 31)             # cards are shrunk to this before comparing
MIN_SCORE = 0.6                   # below this the slot is "unknown"

# Your deck: name used in code -> words you can say
DECK = {
    "knight":     ["knight"],
    "archers":    ["archers", "archer"],
    "minions":    ["minions", "minion"],
    "arrows":     ["arrows", "arrow"],
    "fireball":   ["fireball", "fire ball"],
    "giant":      ["giant"],
    "mini_pekka": ["mini pekka", "pekka", "mini"],
    "musketeer":  ["musketeer", "musket"],
}

# ---- Screen capture ------------------------------------------------------
_cam = None

REF_GAME = (656, 0, 1264, 1078)    # game area (inside the black bars) in the reference screenshot
_box = None                        # game area in the live capture, found automatically

def find_game_box(frame):
    """Finds the game picture inside the black bars, wherever it is and whatever its size."""
    lit = frame[:, :, :3].max(axis=2) > 25
    cols = np.where(lit.mean(axis=0) > 0.5)[0]
    if len(cols) == 0:
        return None
    x0, x1 = cols[0], cols[-1] + 1
    rows = np.where(lit[:, x0:x1].mean(axis=1) > 0.5)[0]
    if len(rows) == 0:
        return None
    return x0, rows[0], x1, rows[-1] + 1

def _looks_like_game(frame, box):
    """Tall picture, green arena in the middle, blue card bar at the bottom."""
    if box is None:
        return False
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if not (0.45 < w / h < 0.75) or h < 300:
        return False
    f = frame[:, :, :3].astype(np.int32)
    bar = f[y0 + int(h * 0.84):y1, x0:x1].reshape(-1, 3).mean(axis=0)
    arena = f[y0 + int(h * 0.1):y0 + int(h * 0.75), x0:x1].reshape(-1, 3).mean(axis=0)
    return bar[2] > bar[0] + 15 and arena[1] > arena[2] + 30

def ref_to_frame(rx, ry):
    """Reference-screenshot pixel -> live capture pixel."""
    X0, Y0, X1, Y1 = REF_GAME
    x0, y0, x1, y1 = _box
    return (x0 + (rx - X0) / (X1 - X0) * (x1 - x0),
            y0 + (ry - Y0) / (Y1 - Y0) * (y1 - y0))

def start_camera():
    """Finds the screen the game is on and starts capturing it."""
    global _cam, _box
    import dxcam
    print("[vision] graphics cards:", dxcam.device_info())
    print("[vision] screens:", dxcam.output_info())
    # Laptops often run each screen from a different graphics chip, so try all.
    for dev in range(3):
        for out in range(4):
            try:
                cam = dxcam.create(device_idx=dev, output_idx=out)
            except Exception:
                continue
            cam.start(target_fps=30)
            frame = cam.get_latest_frame()
            if frame is None:
                cam.stop(); del cam
                continue
            box = find_game_box(frame)
            Image.fromarray(frame[:, :, :3]).save(f"_debug_dev{dev}_screen{out}.png")
            print(f"[vision] gpu {dev} screen {out}: game area {box}")
            if _looks_like_game(frame, box):
                _cam, _box = cam, box
                print(f"[vision] game found on gpu {dev} screen {out}")
                return
            cam.stop(); del cam
    raise SystemExit("[vision] Couldn't find the game on any screen - is it fullscreen "
                     "and in a battle? Check the _debug_*.png images in this folder.")

def grab():
    return _cam.get_latest_frame()

# ---- Cards ---------------------------------------------------------------
def slot_image(frame, slot):
    """Crop card slot 1-4 out of a full-screen frame."""
    half, top, bottom = CARD_BOX
    cx = CARD_X[slot - 1]
    l, t = ref_to_frame(cx - half, top)
    r, b = ref_to_frame(cx + half, bottom)
    return Image.fromarray(frame[int(t):int(b), int(l):int(r), :3])

def _vector(img):
    """Small greyscale version, normalised so brightness doesn't matter
    (cards look darker when you can't afford them)."""
    a = np.asarray(img.convert("L").resize(MATCH_SIZE), dtype=np.float32).ravel()
    a -= a.mean()
    return a / (np.linalg.norm(a) + 1e-6)

_templates = {}

def load_templates():
    _templates.clear()
    if os.path.isdir(CARD_DIR):
        for f in os.listdir(CARD_DIR):
            if f.endswith(".png"):
                _templates[f[:-4]] = _vector(Image.open(os.path.join(CARD_DIR, f)))
    return list(_templates)

def identify(img):
    """Returns (card name or None, score)."""
    v = _vector(img)
    best, score = None, -1.0
    for name, t in _templates.items():
        s = float(v @ t)
        if s > score:
            best, score = name, s
    return (best if score >= MIN_SCORE else None), score

def read_hand(frame=None):
    """['arrows', 'fireball', 'giant', 'minions'] - None for anything unrecognised."""
    frame = grab() if frame is None else frame
    return [identify(slot_image(frame, s))[0] for s in range(1, 5)]
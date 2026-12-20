"""
pip install pywin32 scipy
Ctrl+C to stop.
"""
import queue
import threading
import time

import os

import numpy as np
from PIL import Image

import cr_vision as v
import troop_id
from badge_detect import find_badges
from cr_play import ARENA_X0, ARENA_X1, OWN_Y0, OWN_Y1, ENEMY_Y0, ENEMY_Y1, COLS

# ---- Tuning ---------------------------------------------------------------
FPS = 8                 # how often the screen is checked
TROOP_BELOW = 22        # troop's feet are this far below its badge (reference px)
SAME_BADGE_DIST = 45    # a badge within this distance of a known one is the same troop
FORGET_AFTER = 1.0      # seconds a badge can vanish (hidden, flicker) before it's forgotten
CONFIRM_FRAMES = 2      # must be seen this many frames in a row before calling out
GROUP_DIST = 80         # new badges this close together = one drop
GROUP_WINDOW = 0.6      # ...if they appear within this many seconds
NATO = dict(zip("ABCDEFG", ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf"]))
WORDS = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

# ---- Speech (own thread so the watcher never waits for it) -----------------
_say_q = queue.Queue()

def _speaker():
    # Windows' own speech engine, talked to directly. (pyttsx3 often goes
    # silent when used from a background thread on Windows.)
    try:
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()             # required in every thread that uses it
        voice = win32com.client.Dispatch("SAPI.SpVoice")
        voice.Rate = 3                       # -10 (slow) .. 10 (fast)
    except Exception as e:
        print(f"[speech] couldn't start Windows speech: {e}")
        return
    while True:
        text = _say_q.get()
        while not _say_q.empty():             # if call-outs pile up, only say the newest
            text = _say_q.get()
        try:
            voice.Speak(text)
        except Exception as e:
            print(f"[speech] error: {e}")

def say(text):
    _say_q.put(text)

# ---- Position -> grid square -----------------------------------------------
REF_X0, REF_Y0, REF_X1, REF_Y1 = v.REF_GAME

def to_ref(x, y, box):
    """Pixel in the cropped game area -> pixel in the reference screenshot."""
    x0, y0, x1, y1 = box
    return (REF_X0 + x / (x1 - x0) * (REF_X1 - REF_X0),
            REF_Y0 + y / (y1 - y0) * (REF_Y1 - REF_Y0))

def square(rx, ry):
    col = int((rx - ARENA_X0) / (ARENA_X1 - ARENA_X0) * len(COLS))
    col = COLS[min(max(col, 0), len(COLS) - 1)]
    river_mid = (ENEMY_Y1 + OWN_Y0) / 2
    if ry >= river_mid:     # your half, row 1 at the bottom
        row = 1 + int((OWN_Y1 - ry) / (OWN_Y1 - OWN_Y0) * 5)
        row = min(max(row, 1), 5)
    else:                   # enemy half, row 6 next to the river
        row = 6 + int((ENEMY_Y1 - ry) / (ENEMY_Y1 - ENEMY_Y0) * 5)
        row = min(max(row, 6), 10)
    return col, row

def from_ref(rx, ry, box):
    """Reference-screenshot pixel -> pixel in the cropped game area."""
    x0, y0, x1, y1 = box
    return ((rx - REF_X0) / (REF_X1 - REF_X0) * (x1 - x0),
            (ry - REF_Y0) / (REF_Y1 - REF_Y0) * (y1 - y0))

CROP_DIR = "troop_crops"     # every call-out saves a picture here, for labelling later
CROP_W, CROP_ABOVE, CROP_BELOW = 110, 15, 95   # crop box around a drop (reference px)

def crop_drop(game, box, cx, top_y):
    """Fixed-size picture of a drop: centred on cx, starting just above the top badge."""
    l, t = from_ref(cx - CROP_W / 2, top_y - CROP_ABOVE, box)
    r, b = from_ref(cx + CROP_W / 2, top_y + CROP_BELOW, box)
    H, W = game.shape[:2]
    l, t, r, b = max(int(l), 0), max(int(t), 0), min(int(r), W), min(int(b), H)
    return Image.fromarray(game[t:b, l:r, :3]).resize(troop_id.CROP_SIZE)

# ---- Tracking ----------------------------------------------------------------
class Track:
    def __init__(self, x, y, t):
        self.x, self.y, self.last_seen, self.seen = x, y, t, 1
        self.announced = False

def main():
    os.makedirs(CROP_DIR, exist_ok=True)
    known = troop_id.load()
    print(f"Known troops: {', '.join(known) if known else 'none yet (run label_troops.py)'}")
    threading.Thread(target=_speaker, daemon=True).start()
    v.start_camera()
    print("Watching for enemy drops... (Ctrl+C to stop)\n")

    tracks = []
    pending = []          # newly confirmed badges waiting to be grouped: (time, x, y)

    while True:
        t = time.time()
        frame = v.grab()
        box = v.find_game_box(frame)
        if not v._looks_like_game(frame, box):
            tracks.clear(); pending.clear()
            time.sleep(0.5)
            continue
        x0, y0, x1, y1 = box
        game = frame[y0:y1, x0:x1]

        # badge centres in reference-screenshot pixels
        found = []
        for bx0, by0, bx1, by1 in find_badges(game):
            found.append(to_ref((bx0 + bx1) / 2, (by0 + by1) / 2, box))

        # match each badge to the nearest existing track
        for fx, fy in found:
            best = min(tracks, key=lambda tr: (tr.x - fx) ** 2 + (tr.y - fy) ** 2, default=None)
            if best and (best.x - fx) ** 2 + (best.y - fy) ** 2 < SAME_BADGE_DIST ** 2 \
                    and best.last_seen != t:
                best.x, best.y, best.last_seen = fx, fy, t
                best.seen += 1
            else:
                tracks.append(Track(fx, fy, t))
        tracks = [tr for tr in tracks if t - tr.last_seen < FORGET_AFTER]

        # a track seen for a few frames in a row is a real new troop
        for tr in tracks:
            if not tr.announced and tr.seen >= CONFIRM_FRAMES:
                tr.announced = True
                pending.append((t, tr.x, tr.y))

        # group drops that appeared together, then call them out
        if pending and t - pending[0][0] >= GROUP_WINDOW:
            first_t, gx, gy = pending[0]
            group = [p for p in pending if (p[1] - gx) ** 2 + (p[2] - gy) ** 2 < GROUP_DIST ** 2]
            pending = [p for p in pending if p not in group]
            cx = sum(p[1] for p in group) / len(group)
            cy = sum(p[2] for p in group) / len(group) + TROOP_BELOW
            col, row = square(cx, cy)

            img = crop_drop(game, box, cx, min(p[2] for p in group))
            img.save(os.path.join(CROP_DIR, f"{time.strftime('%Y%m%d_%H%M%S')}_{len(group)}.png"))
            name, score = troop_id.identify(img, len(group))

            what = f"enemy {name}" if name else "enemy"
            text = f"{what}, {NATO[col]} {WORDS[row]}"
            print(f"{time.strftime('%H:%M:%S')}  {len(group)} badge(s) at {col}{row}  "
                  f"(best match {score:.2f})  -> \"{text}\"")
            say(text)

        time.sleep(max(0, 1 / FPS - (time.time() - t)))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
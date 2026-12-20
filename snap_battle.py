"""
Takes a screenshot of the game every second while play, for training
the enemy-troop recogniser later.

Run it, then play Training Camp games as normal. Press Ctrl+C in this
terminal when you're done. Pictures go into  battles/<date-time>/
Only saves while a battle is on screen (menus are skipped).
"""
import os
import time
from datetime import datetime
from PIL import Image

import cr_vision as v

INTERVAL = 1.0          # seconds between screenshots

folder = os.path.join("battles", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
os.makedirs(folder, exist_ok=True)
v.start_camera()
print(f"Saving to {folder}  - play now, Ctrl+C to stop.\n")

count = 0
try:
    while True:
        frame = v.grab()
        box = v.find_game_box(frame)
        if v._looks_like_game(frame, box):
            x0, y0, x1, y1 = box
            Image.fromarray(frame[y0:y1, x0:x1, :3]).save(
                os.path.join(folder, f"{count:05d}.jpg"), quality=92)
            count += 1
            print(f"\r  {count} screenshots", end="")
        time.sleep(INTERVAL)
except KeyboardInterrupt:
    print(f"\nDone - {count} screenshots in {folder}")
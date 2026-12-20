"""
Step 3: type a command, the card gets played.

Command format:  <card slot 1-4> <square>     e.g.  3 B5   or   1f8
  Card slots are counted left to right in your hand.
  Columns A-G (B = left lane, D = middle, F = right lane)
  Rows 1-5 = our half, 6-10 = enemy half (1 is our back row)
Type  q  to quit.

Assumes the game is fullscreen (1920x1080) on the screen it was on
when we took the screenshot.
"""
import re
import time
import pyautogui
import pygetwindow as gw

# ---- Layout, measured from your 1917x1078 screenshot -----------------
REF_W, REF_H = 1917, 1078
ARENA_X0, ARENA_X1 = 699, 1219          # left / right edge of the arena
OWN_Y0, OWN_Y1 = 488, 855               # your half: river edge -> back edge
ENEMY_Y0, ENEMY_Y1 = 80, 447            # enemy half: back edge -> river edge
COLS = "ABCDEFG"
CARD_X = [845, 960, 1074, 1189]         # card slot centres, left to right
CARD_Y = 960
# -----------------------------------------------------------------------

def square_to_ref(col, row):
    """'B', 5 -> pixel (x, y) in the reference screenshot."""
    cw = (ARENA_X1 - ARENA_X0) / len(COLS)
    x = ARENA_X0 + (COLS.index(col) + 0.5) * cw
    if 1 <= row <= 5:                    # your half, row 1 at the bottom
        rh = (OWN_Y1 - OWN_Y0) / 5
        y = OWN_Y1 - (row - 0.5) * rh
    else:                                # enemy half, row 6 next to the river
        rh = (ENEMY_Y1 - ENEMY_Y0) / 5
        y = ENEMY_Y1 - (row - 5 - 0.5) * rh
    return x, y

# ---- Window handling ---------------------------------------------------
def find_game():
    for w in gw.getAllWindows():
        if "clash royale" in w.title.lower():
            return w
    raise SystemExit("Couldn't find the Clash Royale window - is the game open?")

def activate(win):
    try:
        win.activate()
    except Exception:            # pygetwindow's bogus "error code 0"
        pass

game = find_game()
terminal = gw.getActiveWindow()      # the window you're typing in right now

# ---- Calibration -------------------------------------------------------
# Windows reports the game window's position wrongly with two monitors, so
# instead you point at two landmarks once and we work out the mapping.
import json, os
CAL_FILE = "calibration.json"
LANDMARKS = [  # (description, x, y in the reference screenshot)
    ("the centre of YOUR LEFT princess tower", 800, 640),
    ("the centre of the ENEMY'S RIGHT princess tower", 1118, 215),
]

def countdown_position(prompt, seconds=5):
    print(prompt)
    for s in range(seconds, 0, -1):
        print(f"   {s}...")
        time.sleep(1)
    return pyautogui.position()

def calibrate():
    print("\nCALIBRATION: rest the mouse on each landmark (don't click).")
    pts = [tuple(countdown_position(f"Rest the mouse on {d}...")) for d, _, _ in LANDMARKS]
    with open(CAL_FILE, "w") as f:
        json.dump(pts, f)
    print(f"   saved {pts} to {CAL_FILE}\n")
    return pts

cal = json.load(open(CAL_FILE)) if os.path.exists(CAL_FILE) else calibrate()

def to_screen(rx, ry):
    (X1, Y1), (X2, Y2) = cal
    (_, rx1, ry1), (_, rx2, ry2) = LANDMARKS
    sx = (X2 - X1) / (rx2 - rx1)
    sy = (Y2 - Y1) / (ry2 - ry1)
    return X1 + (rx - rx1) * sx, Y1 + (ry - ry1) * sy

# ---- Timing (seconds) - lower = faster. If cards stop getting selected or
#      placed, raise the one that broke a little.
pyautogui.PAUSE = 0          # pyautogui adds 0.1 s after every call by default
FOCUS_WAIT  = 0.5            # only used when the game wasn't already in front
MOVE_TIME   = 0.03           # time to glide the mouse to a spot
SETTLE      = 0.03           # pause between arriving and pressing
HOLD        = 0.05           # how long the button is held down
SELECT_WAIT = 0.15           # between selecting the card and placing it

def tap(rx, ry):
    x, y = to_screen(rx, ry)
    pyautogui.moveTo(x, y, duration=MOVE_TIME)
    time.sleep(SETTLE)
    pyautogui.mouseDown()
    time.sleep(HOLD)
    pyautogui.mouseUp()

def game_in_front():
    try:
        a = gw.getActiveWindow()
        return a is not None and "clash royale" in a.title.lower()
    except Exception:
        return False

def play(slot, col, row, return_focus=True):
    if not game_in_front():
        activate(game)
        time.sleep(FOCUS_WAIT)
    tap(CARD_X[slot - 1], CARD_Y)
    time.sleep(SELECT_WAIT)
    tap(*square_to_ref(col, row))
    if return_focus and terminal:
        time.sleep(0.05)
        activate(terminal)           # hand the keyboard back so you can type again

# ---- Typed command loop (only when you run this file directly) ----------
CMD = re.compile(r"^\s*([1-4])\s*([a-g])\s*(10|[1-9])\s*$", re.I)
SHOW = re.compile(r"^\s*show\s+(?:card\s*([1-4])|([a-g])\s*(10|[1-9]))\s*$", re.I)

def main():
    global cal
    print(__doc__)
    print("Debug: 'show card 3' or 'show B5' moves the mouse there WITHOUT clicking.")
    print("       'calibrate' redoes the two-landmark calibration.\n")
    while True:
        text = input("> ").strip()
        if text.lower() in ("q", "quit", "exit"):
            break
        if text.lower() == "calibrate":
            cal = calibrate()
            continue
        s = SHOW.match(text)
        if s:
            rx, ry = (CARD_X[int(s[1]) - 1], CARD_Y) if s[1] else square_to_ref(s[2].upper(), int(s[3]))
            x, y = to_screen(rx, ry)
            pyautogui.moveTo(x, y, duration=0.2)
            print(f"   mouse moved to ({x:.0f}, {y:.0f})")
            continue
        m = CMD.match(text)
        if not m:
            print("   Didn't get that. Example: 3 B5")
            continue
        slot, col, row = int(m[1]), m[2].upper(), int(m[3])
        play(slot, col, row)
        print(f"   Played card {slot} at {col}{row}")

if __name__ == "__main__":
    main()
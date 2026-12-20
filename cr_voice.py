"""
Say a command, the card gets played.

Say:  <card> <column> <row>
  e.g.  "giant bravo five"   or   "three b five"
  card:   a card name from your deck (needs the cards/ folder from
          capture_cards.py), or a slot number one - four
  column: a-g, or alpha bravo charlie delta echo foxtrot golf
  row:    one - ten (1-5 your half, 6-10 enemy half)
Press Ctrl+C in the terminal to stop.

Setup (once):
  .venv\\Scripts\\python -m pip install vosk sounddevice
  Download "vosk-model-small-en-us-0.15" from https://alphacephei.com/vosk/models,
  unzip it into this folder and rename the folder to:  model
"""
import json
import queue
import sys

import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

import cr_play   # reuses the grid + calibration from step 3
import cr_vision

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
           "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
COLUMN_WORDS = {
    "a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F", "g": "G",
    "alpha": "A", "bravo": "B", "charlie": "C", "delta": "D",
    "echo": "E", "foxtrot": "F", "golf": "G",
}
SLOTS = ["one", "two", "three", "four"]
ROWS = list(NUMBERS)          # one .. ten

# How many 0.1 s chunks the guess must stay unchanged before acting early.
# Raise to 3-4 if it fires on the wrong row; lower to 1 for max speed.
EARLY_STABLE_CHUNKS = 2

# Every way of naming a card: slot numbers + the deck names/aliases
CARD_WORDS = {w: int(NUMBERS[w]) for w in SLOTS}           # "three" -> slot 3
for name, aliases in cr_vision.DECK.items():
    for a in aliases:
        CARD_WORDS[a] = name                                # "fire ball" -> "fireball"

# Every valid sentence, so the recogniser can ONLY hear real commands.
phrases = [f"{k} {c} {r}" for k in CARD_WORDS for c in COLUMN_WORDS for r in ROWS]
phrases.append("[unk]")       # lets it ignore other talking/noise

def parse(text):
    """'fire ball bravo eight' -> ('fireball', 'B', 8);  'three b five' -> (3, 'B', 5)"""
    words = text.split()
    if len(words) < 3:
        return None
    card, c, r = " ".join(words[:-2]), words[-2], words[-1]
    if card in CARD_WORDS and c in COLUMN_WORDS and r in NUMBERS:
        return CARD_WORDS[card], COLUMN_WORDS[c], NUMBERS[r]
    return None

def main():
    SetLogLevel(-1)
    try:
        model = Model("model")
    except Exception:
        sys.exit("Couldn't load the speech model - see the setup notes at the top of this file.")
    rate = 16000
    rec = KaldiRecognizer(model, rate, json.dumps(phrases))

    # Card names only work once capture_cards.py has saved your cards
    vision = bool(cr_vision.load_templates())
    if vision:
        cr_vision.start_camera()
    else:
        print("No cards/ folder yet - only slot numbers will work.")

    audio = queue.Queue()
    def on_audio(indata, frames, t, status):
        audio.put(bytes(indata))

    def run(text):
        cmd = parse(text)
        if not cmd:
            if text and text != "[unk]":
                print(f'heard "{text}"  (not a full command, ignored)')
            return
        card, col, row = cmd
        if isinstance(card, int):
            slot = card
        elif not vision:
            print(f'heard "{text}"  - card names need the cards/ folder (run capture_cards.py)')
            return
        else:
            hand = cr_vision.read_hand()
            if card not in hand:
                print(f'heard "{text}"  - {card} isn\'t in your hand right now {hand}')
                return
            slot = hand.index(card) + 1
        print(f'heard "{text}"  ->  card {slot} at {col}{row}')
        cr_play.play(slot, col, row, return_focus=False)

    print(__doc__)
    print("Listening... (Ctrl+C to stop)\n")
    last_partial, same_count = "", 0
    # 1600 samples = 0.1 s chunks (was 0.25 s), so we react sooner
    with sd.RawInputStream(samplerate=rate, blocksize=1600, dtype="int16",
                           channels=1, callback=on_audio):
        while True:
            if rec.AcceptWaveform(audio.get()):
                # Pause detected: the full result (only used if we didn't act early)
                run(json.loads(rec.Result()).get("text", ""))
                last_partial, same_count = "", 0
                continue
            # Act early: as soon as the in-progress guess is a full command
            # and stays the same for 2 chunks in a row, play it  no waiting
            # for you to stop talking.
            partial = json.loads(rec.PartialResult()).get("partial", "")
            if partial == last_partial:
                same_count += 1
            else:
                last_partial, same_count = partial, 0
            if same_count >= EARLY_STABLE_CHUNKS and parse(partial):
                run(partial)
                rec.Reset()
                last_partial, same_count = "", 0

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
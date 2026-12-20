"""
Play a few cards between snapshots so new ones rotate in.
   Stops once all 8 cards are saved
"""
import os
import cr_vision as v

os.makedirs(v.CARD_DIR, exist_ok=True)
names = list(v.DECK)
v.start_camera()

while True:
    have = set(v.load_templates())
    missing = [n for n in names if n not in have]
    if not missing:
        print("\nAll 8 cards saved - you're done!")
        break
    print(f"\nStill need: {', '.join(missing)}")
    input("Press Enter to snapshot your hand (play cards in between)... ")
    frame = v.grab()
    for slot in range(1, 5):
        img = v.slot_image(frame, slot)
        guess, score = v.identify(img)
        if guess:
            print(f"  slot {slot}: looks like {guess} ({score:.2f}) - skipping")
            continue
        img.save("_slot_preview.png")
        print(f"  slot {slot}: unknown (saved as _slot_preview.png if you want to look)")
        for i, n in enumerate(names, 1):
            print(f"     {i}. {n}")
        pick = input("  Which card is it? number, or Enter to skip: ").strip()
        if pick.isdigit() and 1 <= int(pick) <= len(names):
            name = names[int(pick) - 1]
            img.save(os.path.join(v.CARD_DIR, f"{name}.png"))
            v.load_templates()
            print(f"  saved {name}")
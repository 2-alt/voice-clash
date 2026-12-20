"""
Label the enemy-drop pictures that cr_callout.py saved in troop_crops/.

A window shows each picture. Click a troop name (or type a new one and press
Enter). It moves the picture into  troops/<name>/ .  "Skip" deletes pictures
that aren't a single clear drop (spells, mix-ups). Close the window to stop;
you can carry on later.
"""
import os
import shutil
import tkinter as tk
from PIL import Image, ImageTk

import troop_id

SRC = "troop_crops"
os.makedirs(troop_id.TROOP_DIR, exist_ok=True)
files = sorted(f for f in os.listdir(SRC) if f.endswith(".png")) if os.path.isdir(SRC) else []
if not files:
    raise SystemExit("No pictures in troop_crops/ yet - play some games with cr_callout.py first.")

root = tk.Tk()
root.title("Label enemy troops")
info = tk.Label(root, font=("Segoe UI", 11))
info.pack(pady=4)
pic = tk.Label(root)
pic.pack()
guess = tk.Label(root, font=("Segoe UI", 10), fg="gray")
guess.pack()
buttons = tk.Frame(root)
buttons.pack(pady=6)
entry = tk.Entry(root, font=("Segoe UI", 11))
entry.pack(pady=4)
tk.Label(root, text="type a new name + Enter", fg="gray").pack()

state = {"i": 0, "photo": None}

def names():
    return sorted(d for d in os.listdir(troop_id.TROOP_DIR)
                  if os.path.isdir(os.path.join(troop_id.TROOP_DIR, d)))

def rebuild_buttons():
    for w in buttons.winfo_children():
        w.destroy()
    for i, n in enumerate(names()):
        tk.Button(buttons, text=n, width=12, command=lambda n=n: label(n)).grid(row=i // 4, column=i % 4, padx=2, pady=2)
    tk.Button(buttons, text="Skip (delete)", width=12, fg="red",
              command=skip).grid(row=99, column=0, columnspan=4, pady=4)

def show():
    if state["i"] >= len(files):
        info.config(text="All done!")
        pic.config(image="")
        return
    f = files[state["i"]]
    count = troop_id._count_from_name(f)
    img = Image.open(os.path.join(SRC, f))
    state["photo"] = ImageTk.PhotoImage(img.resize((256, 256), Image.NEAREST))
    pic.config(image=state["photo"])
    info.config(text=f"{state['i'] + 1} / {len(files)}    ({count} badge(s))")
    troop_id.load()
    g, s = troop_id.identify(img, count)
    guess.config(text=f"current guess: {g or '-'}  ({s:.2f})")

def label(name):
    name = name.strip().lower().replace(" ", "_")
    if not name:
        return
    os.makedirs(os.path.join(troop_id.TROOP_DIR, name), exist_ok=True)
    f = files[state["i"]]
    shutil.move(os.path.join(SRC, f), os.path.join(troop_id.TROOP_DIR, name, f))
    state["i"] += 1
    rebuild_buttons()
    show()

def skip():
    os.remove(os.path.join(SRC, files[state["i"]]))
    state["i"] += 1
    show()

def on_enter(event):
    label(entry.get())
    entry.delete(0, tk.END)

entry.bind("<Return>", on_enter)
rebuild_buttons()
show()
root.mainloop()
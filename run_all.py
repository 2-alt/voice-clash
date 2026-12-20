"""
Starts voice control (cr_voice.py) and enemy call-outs (cr_callout.py)
together in one terminal. Ctrl+C stops both.
"""
import subprocess
import sys
import threading
import time

SCRIPTS = {"voice": "cr_voice.py", "enemy": "cr_callout.py"}

def relay(name, proc):
    for line in proc.stdout:
        print(f"[{name}] {line}", end="", flush=True)

procs = []
for name, script in SCRIPTS.items():
    p = subprocess.Popen([sys.executable, "-u", script],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    procs.append(p)
    threading.Thread(target=relay, args=(name, p), daemon=True).start()

try:
    while all(p.poll() is None for p in procs):
        time.sleep(0.5)
    print("One script stopped - shutting down the other.")
except KeyboardInterrupt:
    pass
finally:
    for p in procs:
        if p.poll() is None:
            p.terminate()
    print("Stopped.")
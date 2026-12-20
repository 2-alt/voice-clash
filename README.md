# Voice Clash

A Windows-based prototype for hands-free interaction with a game interface, combining offline speech recognition, screen perception, spatial command mapping and spoken feedback.

## System design

```mermaid
flowchart LR
  A[Microphone] --> B[Vosk constrained grammar] --> C[Command parser] --> D[Card lookup and grid mapping] --> E[Desktop input]
  F[Screen capture] --> G[Badge detection and tracking] --> H[Example-based recognition] --> I[Speech feedback]
  F --> D
```
<img width="470" height="812" alt="Screenshot 2026-11-23 151916" src="https://github.com/user-attachments/assets/7a293df4-b837-42ad-b1c7-34fa439fb204" />

## Engineering implementation

- Vosk processes 16 kHz mono audio in 100 ms blocks; stable partial commands can trigger early execution.
- DXcam locates a portrait game region using brightness and colour heuristics. Card templates are compared using normalised greyscale vectors.
- A seven-column, ten-row arena grid is mapped to desktop coordinates using two landmarks.
- Enemy badges are detected with colour thresholds and connected components; spatial matching and temporal confirmation suppress repeated announcements.
- Troop examples use normalised RGB features and HSV histograms, with a badge-count penalty. Windows SAPI speech runs on a separate thread.
- `run_all.py` launches voice input and spoken feedback concurrently.

## Setup (Windows)

Use only in an authorised, controlled environment; game automation may violate game rules. No competitive use is recommended. The scripts can move and click the desktop pointer. Review the source and calibration before running; stop with Ctrl+C and keep the PyAutoGUI fail-safe enabled.

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Download `vosk-model-small-en-us-0.15` from https://alphacephei.com/vosk/models and extract it as `model/` in this folder. Models and captured images are not distributed here. 

In a permitted test environment, with the target window open, `cr_play.py` prompts for two-landmark calibration on first launch. Its `show` commands move the pointer without clicking. `capture_cards.py` collects local card templates; without them, voice input supports slot numbers only. `label_troops.py` labels examples collected by `cr_callout.py`. `speech_test.py` checks Windows speech output. `run_all.py` starts both active processes. These scripts assume a compatible screen layout and a working microphone.

## Status and limitations
AI has been used for code clean-up, debugging and extensively for commentary and spacing-
Recognition accuracy, end-to-end latency, accessibility outcomes and robustness have not been measured. The camera and window setup have side effects even on some imports. Calibration is machine-specific; the template library is not included. No claim of a trained deep-learning classifier or autonomous gameplay is made. Game imagery and trademarks belong to their respective owners; this project is unofficial. Review rights to all code before choosing a license or publishing.

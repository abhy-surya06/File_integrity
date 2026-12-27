# File Integrity Change Monitor

Detects files that were added, modified or deleted in a folder by comparing SHA-256 hashes.

## Run
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000 (on Mac/Linux use `python3` and `pip3` if needed).

## Demo
1. Click **Create baseline** (uses `sample_folder`).
2. Edit `config.ini`, delete `notes.txt`, add a new file.
3. Click **Scan now**, or tick the 5-second option.

## How it works
1. Each file is hashed with SHA-256. Changing even one byte gives a different hash.
2. The baseline (path and hash) is saved in `data.json`.
3. A scan hashes everything again and compares:
   new path = added, missing path = deleted, different hash = modified.

Files: `monitor.py` (logic), `app.py` (Flask server), `templates/index.html` (interface).

## Limitations (good for your report)
- It does not say who made a change, and a rename shows as delete + add.
- A change that is undone between two scans is missed.
- `data.json` is not protected, so an attacker who can edit it can hide changes.
  Fix idea: sign it with HMAC, or store it on another machine.
- Hashes only check contents, not permissions or timestamps.

## Future ideas
Email alerts, real-time watching with `watchdog`, login page, CSV report export.

## Viva questions
- **Why SHA-256 and not MD5?** MD5 collisions can be produced deliberately.
- **What is a baseline?** The trusted snapshot that later scans are compared with.
- **Why read in chunks?** Large files then don't have to fit in memory.

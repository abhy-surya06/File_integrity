"""Core logic: hash files, save a baseline, compare against it."""
import hashlib
import json
import os
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
SKIP_DIRS = {".git", "__pycache__", "venv", ".venv", "node_modules"}


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_file(path):
    """SHA-256 of a file, read in chunks so large files don't fill memory."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(folder):
    """Return ({relative_path: hash}, [paths that could not be read])."""
    if not os.path.isdir(folder):
        raise ValueError("Folder not found: " + folder)
    files, unreadable = {}, []

    def on_error(err):
        unreadable.append(os.path.relpath(err.filename, folder))

    for root, dirs, names in os.walk(folder, onerror=on_error):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = os.path.join(root, name)
            # Skip our own data file, links and special files
            if path == DATA_FILE or os.path.islink(path) or not os.path.isfile(path):
                continue
            rel = os.path.relpath(path, folder)
            try:
                files[rel] = hash_file(path)
            except OSError:
                unreadable.append(rel)
    return files, unreadable


def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"folder": "", "baseline": {}, "created": "", "log": [], "last": []}


def save(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def create_baseline(folder):
    folder = os.path.abspath(os.path.expanduser(folder))
    files, unreadable = snapshot(folder)
    data = load()
    data.update(folder=folder, baseline=files, created=now(), last=[])
    data["log"].insert(0, {"time": now(), "status": "baseline",
                           "file": f"{len(files)} files in {folder}"})
    data["log"] = data["log"][:200]
    save(data)
    return {"count": len(files), "unreadable": unreadable}


def scan():
    data = load()
    if not data["folder"]:
        raise ValueError("Create a baseline first.")
    old = data["baseline"]
    new, unreadable = snapshot(data["folder"])

    def blocked(p):
        return any(u == "." or p == u or p.startswith(u + os.sep) for u in unreadable)

    changes = []
    for p in sorted(set(old) | set(new) | set(unreadable)):
        if blocked(p):
            status = "unreadable"
        elif p not in old:
            status = "added"
        elif p not in new:
            status = "deleted"
        elif old[p] != new[p]:
            status = "modified"
        else:
            continue
        changes.append({"file": p, "status": status,
                        "old": old.get(p, ""), "new": new.get(p, "")})

    # Log a change only once, not on every automatic scan
    seen = [f'{c["status"]}|{c["file"]}|{c["new"]}' for c in changes]
    for key, c in zip(seen, changes):
        if key not in data["last"]:
            data["log"].insert(0, {"time": now(), "status": c["status"], "file": c["file"]})
    data["last"] = seen
    data["log"] = data["log"][:200]
    save(data)
    unchanged = sum(1 for p in old if new.get(p) == old[p])
    return {"changes": changes, "unchanged": unchanged, "time": now()}

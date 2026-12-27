"""Web interface. Run: python app.py  then open http://127.0.0.1:5000"""
import threading

from flask import Flask, abort, jsonify, render_template, request

import monitor

app = Flask(__name__)
lock = threading.Lock()  # one request at a time may touch data.json


@app.before_request
def local_only():
    # Stops other websites from reaching this app through your browser
    if request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)
    if request.method == "POST" and not request.is_json:
        abort(415)


@app.route("/")
def home():
    return render_template("index.html")


@app.get("/api/state")
def state():
    with lock:
        d = monitor.load()
    return jsonify(folder=d["folder"], created=d["created"],
                   count=len(d["baseline"]), log=d["log"])


def run(action):
    try:
        with lock:
            return jsonify(action())
    except (ValueError, OSError) as e:
        return jsonify(error=str(e)), 400


@app.post("/api/baseline")
def baseline():
    folder = str(request.json.get("folder", "")).strip()
    if not folder:
        return jsonify(error="Enter a folder path."), 400
    return run(lambda: monitor.create_baseline(folder))


@app.post("/api/scan")
def scan():
    return run(monitor.scan)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)

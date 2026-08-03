"""
Wiener Street Exchange — tiny storage backend.

Two endpoints, mirroring the shape of Claude's window.storage:
  GET  /api/get/<key>          -> {"key": ..., "value": ...}  (404 if missing)
  POST /api/set/<key>          -> body {"value": ...} -> stores it, returns {"key":..., "value":...}

Data is kept in a single JSON file on disk (data_store.json). That's plenty
for a few hours of party traffic — no database needed.

No login, no accounts, nothing required from guests. Just an open URL.
"""

import json
import os
import threading
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})  # allow the frontend to call this from anywhere

DATA_FILE = os.path.join(os.path.dirname(__file__), "data_store.json")
_lock = threading.Lock()


def _load_all():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_all(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)


@app.route("/")
def serve_frontend():
    # Serves index.html — the actual TV/trader page guests and the TV will open.
    return send_from_directory(os.path.dirname(__file__), "index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "wiener-street-exchange-backend"})


@app.route("/api/get/<key>", methods=["GET"])
def get_key(key):
    with _lock:
        data = _load_all()
    if key not in data:
        return jsonify({"error": "not found"}), 404
    return jsonify({"key": key, "value": data[key]})


@app.route("/api/set/<key>", methods=["POST"])
def set_key(key):
    body = request.get_json(silent=True) or {}
    if "value" not in body:
        return jsonify({"error": "missing 'value' in request body"}), 400
    with _lock:
        data = _load_all()
        data[key] = body["value"]
        _save_all(data)
    return jsonify({"key": key, "value": body["value"]})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

from __future__ import annotations

from flask import Flask, jsonify, request
from server import get_analysis


app = Flask(__name__)


@app.get("/sample")
def get_sample():
    """Placeholder GET endpoint."""
    return jsonify({"message": "Sample GET response"}), 200


@app.post("/search")
def post_sample():
    """search endpoint"""
    payload = request.get_json(silent=True) or {}
    result = get_analysis(payload["query"])
    return jsonify({"answer": result}), 201


@app.get("/health")
def healthcheck():
    """Simple healthcheck endpoint."""
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    # Bind to all interfaces so it is accessible externally if needed
    app.run(host="0.0.0.0", port=6000)



#!/bin/sh
# Exam only: the commands that solve the task, run as student. Edits ~/app/app.py, starts no server.
cat > ~/app/app.py <<'LAB_APP'
from flask import Flask, jsonify, request

app = Flask(__name__)

# The data lives in this list, in memory. Every item has an id and a name.
ITEMS = [{"id": 1, "name": "pen"}, {"id": 2, "name": "notebook"}]


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/items")
def list_items():
    return jsonify(ITEMS)


@app.route("/items", methods=["POST"])
def add_item():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():
        return jsonify({"error": "name must be a non-empty string"}), 400
    item = {"id": len(ITEMS) + 1, "name": data["name"]}
    ITEMS.append(item)
    return jsonify(item), 201


@app.route("/items/<int:item_id>")
def get_item(item_id):
    for item in ITEMS:
        if item["id"] == item_id:
            return jsonify(item)
    return jsonify({"error": "item not found"}), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
LAB_APP

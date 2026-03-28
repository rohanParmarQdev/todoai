import os
from flask import Flask, request, jsonify, send_from_directory
import pipeline
import task_store
import message_store

app = Flask(__name__)

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), '..', 'frontend')


@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/message", methods=["POST"])
def receive_message():
    data = request.get_json()
    channel = data.get("channel", "general")
    sender = data.get("sender", "Unknown")
    text = data.get("text", "")
    timestamp = data.get("timestamp", "")

    if not text.strip():
        return jsonify({"error": "empty message"}), 400

    message_store.add_message(channel, sender, text, timestamp)
    result = pipeline.process_message(channel, sender, text, timestamp)
    return jsonify(result)


@app.route("/messages", methods=["GET"])
def get_messages():
    channel = request.args.get("channel", "general")
    return jsonify(message_store.get_messages(channel))


@app.route("/clarify", methods=["POST"])
def resolve_clarification():
    data = request.get_json()
    pending_id = data.get("pending_id")
    option_index = data.get("option_index")
    if pending_id is None or option_index is None:
        return jsonify({"error": "missing pending_id or option_index"}), 400
    result = pipeline.process_clarification(pending_id, option_index)
    return jsonify(result)


@app.route("/tasks", methods=["GET"])
def get_tasks():
    return jsonify(task_store.get_all_tasks())


if __name__ == "__main__":
    app.run(debug=True, port=5000)

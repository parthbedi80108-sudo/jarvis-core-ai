"""
app.py — JARVIS AI Assistant — Main Flask Application.
Routes for chat, system stats, command execution, and file uploads.
"""

import os
import json
import traceback
from pathlib import Path

from flask import Flask, render_template, request, jsonify, send_from_directory

from brain import Brain
from commands import CommandRegistry
import system_ops

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB upload limit

brain = Brain()
registry = CommandRegistry()

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/execute", methods=["POST"])
def execute():
    """Main endpoint: process user command or chat message."""
    data = request.json
    if not data:
        return jsonify({"reply": "No data received.", "type": "error"})

    prompt = data.get("command", "").strip()
    if not prompt:
        return jsonify({"reply": "Empty command.", "type": "error"})

    try:
        # 1. Try the command registry first
        result = registry.execute(prompt)

        # Handle special internal commands
        if result == "use_brain_clear":
            reply = brain.clear_history()
            return jsonify({"reply": reply, "type": "system"})

        if result == "use_brain_model_info":
            current = brain.get_current_model()
            available = brain.list_models()
            if available:
                lines = [f"**Current model:** `{current}`", "**Available models:**"]
                for m in available:
                    marker = " <- active" if m == current else ""
                    lines.append(f"- `{m}`{marker}")
                reply = "\n".join(lines)
            else:
                reply = f"**Current model:** `{current}`\n_No other models detected. Install with `ollama pull <model>`._"
            return jsonify({"reply": reply, "type": "system"})

        if result and result.startswith("use_brain_model:"):
            model_name = result.split(":", 1)[1]
            reply = brain.set_model(model_name)
            return jsonify({"reply": reply, "type": "system"})

        if result:
            return jsonify({"reply": result, "type": "command"})

        # 2. No command matched — send to LLM
        reply = brain.chat(prompt)
        return jsonify({"reply": reply, "type": "ai"})

    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "reply": f"An unexpected error occurred, Sir. {e}",
            "type": "error"
        })


@app.route("/stats", methods=["GET"])
def stats():
    """Return live system stats as JSON (for sidebar polling)."""
    return jsonify(system_ops.get_system_stats())


@app.route("/commands", methods=["GET"])
def commands_list():
    """Return list of available commands."""
    cmds = []
    for name, info in sorted(registry.commands.items()):
        cmds.append({
            "name": name,
            "description": info["description"],
            "examples": info["examples"],
        })
    return jsonify(cmds)


@app.route("/upload", methods=["POST"])
def upload():
    """Handle file upload (images for analysis)."""
    if "file" not in request.files:
        return jsonify({"reply": "No file uploaded.", "type": "error"})

    f = request.files["file"]
    if f.filename == "":
        return jsonify({"reply": "No file selected.", "type": "error"})

    # Save the uploaded file
    upload_dir = os.path.join(os.getcwd(), "static", "img", "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, f.filename)
    f.save(filepath)

    # For images, we can send a description request to Ollama
    # For now, acknowledge the upload
    return jsonify({
        "reply": f"File `{f.filename}` uploaded successfully. I've saved it for you.",
        "type": "system",
        "filepath": f"/static/img/uploads/{f.filename}"
    })


@app.route("/model", methods=["POST"])
def switch_model():
    """Switch Ollama model via API."""
    data = request.json
    model = data.get("model", "")
    if not model:
        return jsonify({"reply": "No model specified."})
    reply = brain.set_model(model)
    return jsonify({"reply": reply})


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print()
    print("=" * 60)
    print("  [OK] J.A.R.V.I.S. AI Assistant -- v3.0")
    print(f"  [OK] Platform: {system_ops.PLATFORM.title()}")
    print(f"  [OK] Model: {brain.get_current_model()}")

    available_models = brain.list_models()
    if available_models:
        print(f"  [OK] Available models: {', '.join(available_models[:5])}")
    else:
        print("  [!] No Ollama models detected. Run `ollama pull llama3.2` first.")

    print(f"  [OK] Interface: http://127.0.0.1:5000")
    print(f"  [OK] Commands: {len(registry.commands)} registered")
    print("=" * 60)
    print()

    app.run(host="127.0.0.1", port=5000, debug=False)

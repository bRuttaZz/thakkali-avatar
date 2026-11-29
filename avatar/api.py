from flask import Flask, jsonify, request

from avatar.animator import ROLES, STATES

COMMANDS = ("happy", "sleep", "wake", "clear")


def create_app(commands, status):
    """Flask app that validates requests and queues them for the animator thread."""
    app = Flask(__name__)

    def body():
        return request.get_json(silent=True) or {}

    def queued(cmd):
        commands.put(cmd)
        return jsonify(ok=True), 202

    def bad(msg):
        return jsonify(ok=False, error=msg), 400

    @app.get("/status")
    def get_status():
        return jsonify(status())

    @app.post("/state")
    def set_state():
        state = body().get("state")
        if state not in STATES:
            return bad(f"state must be one of {STATES}")
        return queued(("state", state))

    @app.post("/text")
    def set_text():
        b = body()
        role, text = b.get("role", "assistant"), b.get("text")
        if role not in ROLES:
            return bad(f"role must be one of {ROLES}")
        if not isinstance(text, str):
            return bad("text must be a string")
        return queued(("text", role, text, bool(b.get("append", False))))

    @app.post("/thoughts")
    def set_thoughts():
        thoughts = body().get("thoughts")
        if not isinstance(thoughts, list) or not all(isinstance(t, str) for t in thoughts):
            return bad("thoughts must be a list of strings")
        return queued(("thoughts", thoughts))

    @app.post("/command")
    def command():
        name = body().get("name")
        if name not in COMMANDS:
            return bad(f"name must be one of {COMMANDS}")
        return queued((name,))

    return app

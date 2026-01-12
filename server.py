# server.py
import eventlet
eventlet.monkey_patch()

from flask import Flask, send_from_directory
from flask_socketio import SocketIO, emit
import jarvis_core as core
import os

# ---------------------------------------------------
# Flask Setup
# ---------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")

app = Flask(__name__, static_folder=WEB_DIR)
socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="eventlet",
    logger=True,
    engineio_logger=True
)

# ---------------------------------------------------
# Global variables
# ---------------------------------------------------
LANG = "en-IN"
vosk_model = None


# ---------------------------------------------------
# Initialize AI + Speech (for VOICE MODE only)
# ---------------------------------------------------
def init_models():
    global vosk_model, LANG
    MODEL_PATH = core.VOSK_EN
    vosk_model = core.init_vosk(MODEL_PATH)


init_models()


# ---------------------------------------------------
# Emit helper
# ---------------------------------------------------
def emit_event(name, payload):
    socketio.emit(name, payload)


# ---------------------------------------------------
# Listener Function (VOICE ASSISTANT)
# ---------------------------------------------------
def listen_and_handle():
    global vosk_model, LANG

    try:
        if not vosk_model:
            emit_event("reply", {"text": "Speech model not loaded."})
            return

        text = core.listen(vosk_model)

        if not text or text.strip() == "":
            emit_event("reply", {"text": "I didn't hear anything, try again."})
            return

        emit_event("transcript", {"text": text})
        core.execute(text, LANG, emit_event=emit_event)  # this one SPEAKS (OK for voice)

    except Exception as e:
        print("LISTEN ERROR:", e)
        emit_event("reply", {"text": "Listening error occurred."})


# ---------------------------------------------------
# WebSocket Events
# ---------------------------------------------------
@socketio.on("connect")
def on_connect():
    print("Client connected")
    emit("connected", {"msg": "connected"})


@socketio.on("start_listen")
def on_start_listen(data):
    """Used by VOICE ASSISTANT page only"""
    global LANG, vosk_model

    try:
        if data and data.get("lang"):
            LANG = data["lang"]
            MODEL_PATH = core.VOSK_HI if LANG == "hi-IN" else core.VOSK_EN
            vosk_model = core.init_vosk(MODEL_PATH)
            print(f"Language changed to {LANG}")

        emit("listening", {"status": "listening"})
        socketio.start_background_task(listen_and_handle)

    except Exception as e:
        print("start_listen ERROR:", e)
        emit("error", {"msg": str(e)})


# ---------------------------------------------------
# 🔥 MANUAL COMMAND = CHATBOT MODE (NO VOICE, NO SYSTEM COMMANDS)
# ---------------------------------------------------
@socketio.on("manual_command")
def on_manual_command(data):
    """
    This is used by chatbot.html
    - NO gTTS / speak
    - NO handle_system_commands (so YouTube/Google/time handled by AI text only)
    """
    text = data.get("text", "").strip()
    lang = data.get("lang", "en-IN")

    if not text:
        emit("reply", {"text": "Please type something."})
        return

    print(f"Manual command (chatbot): {text}")
    emit("transcript", {"text": text})

    try:
        # Only text AI response — NO SPEAK HERE
        reply = core.get_ai_response(text)
        emit("reply", {"text": reply})

    except Exception as e:
        print("MANUAL COMMAND ERROR:", e)
        emit("reply", {"text": "AI request failed."})


# ---------------------------------------------------
# ROUTES
# ---------------------------------------------------
@app.route("/")
def serve_index():
    # Your home screen with 2 buttons (Chatbot / Voice Assistant)
    return send_from_directory(WEB_DIR, "home.html")


@app.route("/<path:path>")
def serve_static(path):
    return send_from_directory(WEB_DIR, path)


@app.route("/health")
def health():
    return {"status": "ok", "language": LANG}


@app.route("/test_tts/<lang>/<text>")
def test_tts(lang, text):
    core.speak(text, lang)
    return {"status": "success"}


@app.route("/chat")
def chat():
    # Shortcut: http://localhost:5000/chat
    return send_from_directory(WEB_DIR, "chatbot.html")


# ---------------------------------------------------
# Start Server
# ---------------------------------------------------
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("🚀 JARVIS VOICE + CHATBOT ASSISTANT")
    print("=" * 60)
    print("📂 Web: http://localhost:5000")
    print(f"🎤 Language: {LANG}")
    print("=" * 60)
    print("🧠 Features: ChatGPT replies, voice (separate page), code runner")
    print("=" * 60)

    socketio.run(app, host="0.0.0.0", port=5000, debug=True, use_reloader=False)

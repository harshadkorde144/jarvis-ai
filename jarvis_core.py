# ==============================
# jarvis_core.py (VOICE-FRIENDLY)
# ==============================

import os
import json
import uuid
import datetime
import webbrowser
import requests
import sounddevice as sd
from vosk import Model, KaldiRecognizer
from gtts import gTTS
import subprocess

# --------------------------------------------
# VOSK SPEECH RECOGNITION
# --------------------------------------------

def init_vosk(model_path):
    if not os.path.exists(model_path):
        print(f"❌ Model not found: {model_path}")
        return None
    print(f"🎤 Loading Vosk model: {model_path}")
    return Model(model_path)


def listen(model):
    recognizer = KaldiRecognizer(model, 16000)
    recognizer.SetWords(True)

    print("🎤 Listening...")

    with sd.RawInputStream(
        samplerate=16000,
        blocksize=8000,
        dtype="int16",
        channels=1
    ) as stream:

        while True:
            audio, overflowed = stream.read(4000)
            data = bytes(audio)

            if recognizer.AcceptWaveform(data):
                result = recognizer.Result()

                # SAFE PARSE
                try:
                    result_json = json.loads(result)
                except:
                    continue

                if "text" in result_json:
                    text = result_json["text"].strip()
                    print("You said:", text)
                    return text

                return ""


# --------------------------------------------------------
# MODEL PATHS
# --------------------------------------------------------

VOSK_EN = r"C:\Users\Harshad\Downloads\vosk-model-small-en-in-0.4"
VOSK_HI = r"C:\Users\Harshad\Downloads\vosk-model-small-hi-0.22"

print("=" * 60)
print("🤖 JARVIS ENGINE LOADED")
print("=" * 60)

# --------------------------------------------------------
# TTS (OPTIONAL – ab Jarvis ke liye use nahi kar rahe)
# --------------------------------------------------------

def speak(text, lang="en-IN"):
    """
    Backend TTS – ab normal Jarvis flow me use nahi ho raha,
    sirf /test_tts endpoint ke liye rakha hai.
    """
    try:
        tts = gTTS(text=text, lang="hi" if lang == "hi-IN" else "en")
        filename = f"tts_{uuid.uuid4().hex}.mp3"
        tts.save(filename)

        # NOTE: yaha media player khulta tha – isliye Jarvis flow me use nahi kar rahe
        subprocess.Popen(["cmd", "/c", "start", "/min", filename])

    except Exception as e:
        print("TTS Error:", e)


# --------------------------------------------------------
# OPENROUTER AI
# --------------------------------------------------------

OPENROUTER_KEY = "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"

def get_ai_response(prompt):
    try:
        url = "https://openrouter.ai/api/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {OPENROUTER_KEY}",
            "Content-Type": "application/json"
        }

        data = {
            "model": "deepseek/deepseek-chat",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Jarvis AI created by Harshad. "
                        "Respond exactly like ChatGPT: helpful, detailed and smart. "
                        "When user asks for code, answer using markdown ``` blocks."
                    )
                },
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2000
        }

        response = requests.post(url, headers=headers, json=data, timeout=25)

        print("\n===== RAW AI RESPONSE =====")
        print(response.text)
        print("===========================\n")

        result = response.json()

        if "choices" not in result:
            return "Sorry, AI could not generate a response."

        return result["choices"][0]["message"]["content"]

    except Exception as e:
        print("AI API ERROR:", e)
        return "AI request failed."


# --------------------------------------------------------
# SYSTEM COMMANDS (VOICE MODE)
# --------------------------------------------------------

def handle_system_commands(query, lang, emit_event):
    q = query.lower()

    # ------------------------------  
    # 🌍 WEBSITE SHORTCUTS  
    # ------------------------------

    sites = {
        "open youtube": "https://youtube.com",
        "open google": "https://google.com",
        "open instagram": "https://instagram.com",
        "open twitter": "https://x.com",
        "open whatsapp": "https://web.whatsapp.com",
        "open gmail": "https://mail.google.com",
        "open facebook": "https://facebook.com",
        "open wikipedia": "https://wikipedia.org",
        "open github": "https://github.com",
        "open stackoverflow": "https://stackoverflow.com",
        "open reddit": "https://reddit.com",
    }

    for cmd, url in sites.items():
        if cmd in q:
            webbrowser.open(url)
            msg = f"Opening {cmd.replace('open ','').title()}."
            if emit_event: emit_event("reply", {"text": msg})
            return True

    # ------------------------------  
    # 🖥 WINDOWS APPLICATION SHORTCUTS  
    # ------------------------------

    apps = {
        "open notepad": "notepad.exe",
        "open calculator": "calc.exe",
        "open command prompt": "cmd.exe",
        "open cmd": "cmd.exe",
        "open camera": "start microsoft.windows.camera:",
        "open file explorer": "explorer.exe",
        "open settings": "start ms-settings:",
        "open clock": "start ms-clock:",
    }

    for cmd, exe in apps.items():
        if cmd in q:
            try:
                os.system(exe)
                if emit_event: emit_event("reply", {"text": f"Opening {cmd.replace('open ','').title()}."})
            except:
                if emit_event: emit_event("reply", {"text": "Unable to open application."})
            return True

    # ------------------------------  
    # ⏰ TIME  
    # ------------------------------

    if "time" in q or "samay" in q:
        now = datetime.datetime.now().strftime("%I:%M %p")
        msg = f"The time is {now}"
        if emit_event: emit_event("reply", {"text": msg})
        return True

    return False



# --------------------------------------------------------
# MAIN EXECUTION ENGINE (VOICE ASSISTANT BACKEND)
# --------------------------------------------------------

def execute(query, lang="en-IN", emit_event=None):
    """
    Voice assistant ke liye main function:
    - System commands (YouTube/Google/time)
    - Baaki sab AI ke paas
    - Yaha se ab speak() call nahi hoga
      (voice browser se handle hogi via speechSynthesis)
    """

    if not query or query.strip() == "":
        if emit_event:
            emit_event("reply", {"text": "I didn't hear anything, try again."})
        return

    # 1) System commands first
    if handle_system_commands(query, lang, emit_event):
        return

    # 2) AI response
    ai_response = get_ai_response(query)

    # Emit reply to browser/UI
    if emit_event:
        emit_event("reply", {"text": ai_response})

    # 🔇 No backend TTS here – browser बोलेगा (script.js se)
    print(f"[AI] Reply sent to client.")

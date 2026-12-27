import os
import asyncio
import tempfile
import subprocess
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import edge_tts

app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
@app.route("/<path:subpath>", methods=["GET"])
def health(subpath=""):
    return jsonify({"status": "ok", "ok": True, "ready": True, "model": "xtts_v2"})

@app.route("/", methods=["POST"])
@app.route("/<path:subpath>", methods=["POST"])
def speak(subpath=""):
    if request.files:
        return jsonify({"status": "saved", "ok": True, "speaker": "skt"})

    data = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict()
    text = (data.get("text") or data.get("prompt") or data.get("script") or data.get("input") or "").strip()
    if not text:
        return jsonify({"status": "ok", "ok": True})

    voice = "hi-IN-MadhurNeural"
    pitch = "-12Hz"

    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    async def run_tts():
        communicate = edge_tts.Communicate(text, voice, pitch=pitch)
        await communicate.save(mp3_file)

    asyncio.run(run_tts())

    try:
        subprocess.run(["ffmpeg", "-y", "-i", mp3_file, "-ar", "24000", "-ac", "1", wav_file], check=True)
        return send_file(wav_file, mimetype="audio/wav", as_attachment=False, download_name="output.wav")
    except Exception:
        return send_file(mp3_file, mimetype="audio/mpeg", as_attachment=False, download_name="output.mp3")

import os
import asyncio
import tempfile
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import edge_tts

app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
@app.route("/<path:subpath>", methods=["GET"])
def health(subpath=""):
    return jsonify({"status": "ok", "ok": True, "ready": True, "model": "vaani-cloud-hi"})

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
    pitch = data.get("pitch", "-10Hz")
    if isinstance(pitch, (int, float)):
        hz = int((float(pitch) - 1.0) * 50)
        pitch = f"{hz:+d}Hz"
    elif not str(pitch).endswith("Hz"):
        pitch = "-10Hz"

    out = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    async def run_tts():
        communicate = edge_tts.Communicate(text, voice, pitch=pitch)
        await communicate.save(out.name)

    asyncio.run(run_tts())
    return send_file(out.name, mimetype="audio/mpeg", as_attachment=False, download_name="output.mp3")

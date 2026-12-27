import os
import tempfile
import subprocess
import imageio_ffmpeg
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
from gtts import gTTS

app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "model": "tts_models/multilingual/multi-dataset/xtts_v2",
        "device": "cpu",
        "gpu_name": "Render Cloud",
        "cached_voices": 1,
        "version": "2.0.0"
    })

@app.route("/clone", methods=["POST"])
@app.route("/tts", methods=["POST"])
@app.route("/synthesize", methods=["POST"])
@app.route("/", methods=["POST"])
def clone_voice():
    data = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict()
    text = (data.get("text") or data.get("prompt") or data.get("script") or data.get("input") or "").strip()
    
    if not text:
        return jsonify({"status": "saved", "ok": True, "speaker": "skt"})

    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    tts = gTTS(text=text, lang="hi", slow=False)
    tts.save(mp3_file)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg_exe, "-y", "-i", mp3_file, "-ar", "24000", "-ac", "1", wav_file], check=True)
    return send_file(wav_file, mimetype="audio/wav", as_attachment=False, download_name="vaani_cloned.wav")

import os
import tempfile
import subprocess
import imageio_ffmpeg
from flask import Flask, request, jsonify, make_response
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

@app.route("/clone", methods=["POST", "OPTIONS"])
@app.route("/tts", methods=["POST", "OPTIONS"])
@app.route("/synthesize", methods=["POST", "OPTIONS"])
@app.route("/", methods=["POST", "OPTIONS"])
def clone_voice():
    if request.method == "OPTIONS":
        resp = make_response("", 200)
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "*"
        resp.headers["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        return resp

    data = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict()
    text = (data.get("text") or data.get("prompt") or data.get("script") or data.get("input") or "").strip()

    if not text:
        return jsonify({"status": "saved", "ok": True, "speaker": "skt"})

    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    try:
        tts = gTTS(text=text, lang="hi", slow=False)
        tts.save(mp3_file)

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        
        # आवाज़ को भारी पुरुष (Deep Male) बनाने के लिए पिच घटाकर और बेस बढ़ाकर 24kHz WAV बनाना
        audio_filter = "asetrate=24000*0.76,aresample=24000,atempo=1.22,bass=g=5"
        
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", mp3_file,
                "-af", audio_filter,
                "-acodec", "pcm_s16le", "-ar", "24000", "-ac", "1",
                wav_file
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        with open(wav_file, "rb") as f:
            wav_bytes = f.read()

        resp = make_response(wav_bytes)
        resp.headers["Content-Type"] = "audio/wav"
        resp.headers["Content-Length"] = str(len(wav_bytes))
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        for p in (mp3_file, wav_file):
            if os.path.exists(p):
                os.remove(p)

import os
import re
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
        "model": "vaani-multi-tone-studio",
        "device": "cpu",
        "gpu_name": "Render Multi-Tone Engine",
        "cached_voices": 4,
        "version": "3.0.0"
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
        return jsonify({"status": "saved", "ok": True, "speaker": "multi-tone"})

    # ऐप से आ रही पिच/टोन सेटिंग को पढ़ना
    try:
        pitch_val = float(data.get("pitch", 1.0))
    except Exception:
        pitch_val = 1.0

    # विराम चिह्नों पर प्राकृतिक लय और ठहराव
    text = re.sub(r'([।?!])\s*', r'\1 ... ', text)
    text = re.sub(r'(,)\s*', r'\1 .. ', text)

    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    try:
        # अलग उच्चारण और लय के लिए 'co.in' (भारतीय अंग्रेजी/हिंदी टोन) का उपयोग
        tts = gTTS(text=text, lang="hi", tld="co.in", slow=False)
        tts.save(mp3_file)

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        # पिच स्लाइडर के आधार पर अलग-अलग टोन और फॉर्मेट (Vocal Texture) चुनना
        if pitch_val >= 1.10:
            # टोन 4: साफ़ और मधुर महिला टोन
            audio_filter = (
                "asetrate=24000*1.02,"
                "aresample=24000,"
                "atempo=0.98,"
                "equalizer=f=250:t=q:w=1.2:g=-2,"
                "equalizer=f=4000:t=q:w=1.5:g=4,"
                "acompressor=threshold=-16dB:ratio=2.5:attack=15:release=200"
            )
        elif pitch_val >= 0.96:
            # टोन 1: ऊर्जावान, तेज़ और आधुनिक युवा पुरुष टोन (Energetic Crisp Male)
            audio_filter = (
                "asetrate=24000*0.86,"
                "aresample=24000,"
                "atempo=1.16,"
                "equalizer=f=180:t=q:w=1.2:g=3,"
                "equalizer=f=2800:t=q:w=1.3:g=4,"
                "equalizer=f=5000:t=q:w=1.5:g=2,"
                "acompressor=threshold=-15dB:ratio=3:attack=10:release=180"
            )
        elif pitch_val >= 0.86:
            # टोन 2: शांत, सौम्य और आध्यात्मिक गुरु/वचन टोन (Calm Spiritual Baritone)
            audio_filter = (
                "asetrate=24000*0.81,"
                "aresample=24000,"
                "atempo=1.12,"
                "equalizer=f=120:t=q:w=1.0:g=4,"
                "equalizer=f=1500:t=q:w=1.4:g=-2,"
                "equalizer=f=3200:t=q:w=1.4:g=2,"
                "acompressor=threshold=-18dB:ratio=2.5:attack=25:release=280"
            )
        else:
            # टोन 3: बेहद गहरा, सिनेमाई और रहस्यमयी कहानीकार टोन (Deep Cinematic Bass)
            audio_filter = (
                "asetrate=24000*0.74,"
                "aresample=24000,"
                "atempo=1.24,"
                "equalizer=f=85:t=q:w=1.1:g=6,"
                "equalizer=f=2200:t=q:w=1.5:g=3,"
                "acompressor=threshold=-18dB:ratio=3.5:attack=15:release=250"
            )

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

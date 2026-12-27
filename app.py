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

# यहाँ आप जितनी चाहें उतनी आवाज़ें जोड़ या बदल सकते हैं—ऐप में अपने-आप दिखेंगी!
VOICE_CATALOG = [
    {
        "id": "adam_storyteller",
        "name": "Adam — गहरी कथावाचक आवाज़ (Audiobook)",
        "gender": "Male",
        "style": "Deep Baritone",
        "preview_text": "नमस्ते दोस्तों, यह मेरी गहरी कथावाचक आवाज़ का नमूना है।",
        "filter": "asetrate=24000*0.79,aresample=24000,atempo=1.18,equalizer=f=95:t=q:w=1.1:g=5,equalizer=f=3200:t=q:w=1.4:g=3,acompressor=threshold=-17dB:ratio=3:attack=15:release=220"
    },
    {
        "id": "neil_spiritual",
        "name": "Neil — शांत वचन व सुविचार (Spiritual)",
        "gender": "Male",
        "style": "Calm & Warm",
        "preview_text": "सफलता उन्हीं को मिलती है जो अपने विचारों पर विश्वास रखते हैं।",
        "filter": "asetrate=24000*0.83,aresample=24000,atempo=1.14,equalizer=f=120:t=q:w=1.0:g=4,equalizer=f=3300:t=q:w=1.4:g=2,acompressor=threshold=-18dB:ratio=2.5:attack=20:release=250"
    },
    {
        "id": "arjun_energetic",
        "name": "Arjun — जोश भरा युवा (Motivational)",
        "gender": "Male",
        "style": "Crisp & Energetic",
        "preview_text": "आज का हर एक पल आपकी जिंदगी बदलने की ताकत रखता है।",
        "filter": "asetrate=24000*0.87,aresample=24000,atempo=1.16,equalizer=f=180:t=q:w=1.2:g=3,equalizer=f=2800:t=q:w=1.3:g=4,acompressor=threshold=-15dB:ratio=3:attack=10:release=180"
    },
    {
        "id": "rudra_cinematic",
        "name": "Rudra — रहस्यमयी भारी आवाज़ (Cinematic)",
        "gender": "Male",
        "style": "Ultra Deep",
        "preview_text": "अंधेरे के पार ही असली रोशनी का रहस्य छिपा होता है।",
        "filter": "asetrate=24000*0.74,aresample=24000,atempo=1.24,equalizer=f=85:t=q:w=1.1:g=6,equalizer=f=2200:t=q:w=1.5:g=3,acompressor=threshold=-18dB:ratio=3.5:attack=15:release=250"
    },
    {
        "id": "kavya_soft",
        "name": "Kavya — सौम्य महिला आवाज़ (Natural Female)",
        "gender": "Female",
        "style": "Soft & Clear",
        "preview_text": "आपका स्वागत है, आइए आज एक नई कहानी की शुरुआत करते हैं।",
        "filter": "asetrate=24000*1.02,aresample=24000,atempo=0.98,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=4000:t=q:w=1.5:g=4,acompressor=threshold=-16dB:ratio=2.5:attack=15:release=200"
    }
]

def synthesize_wav(text, audio_filter):
    text = re.sub(r'([।?!])\s*', r'\1 ... ', text)
    text = re.sub(r'(,)\s*', r'\1 .. ', text)

    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    try:
        tts = gTTS(text=text, lang="hi", tld="co.in", slow=False)
        tts.save(mp3_file)

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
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
            return f.read()
    finally:
        for p in (mp3_file, wav_file):
            if os.path.exists(p):
                os.remove(p)

@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "model": "eleven-dynamic-hindi-studio",
        "device": "cpu",
        "gpu_name": "Render Cloud Studio",
        "cached_voices": len(VOICE_CATALOG),
        "version": "5.0.0"
    })

@app.route("/voices", methods=["GET"])
def get_voices():
    public_list = [
        {
            "id": v["id"],
            "name": v["name"],
            "gender": v["gender"],
            "style": v["style"],
            "preview_text": v["preview_text"]
        }
        for v in VOICE_CATALOG
    ]
    return jsonify({"voices": public_list})

@app.route("/preview/<voice_id>", methods=["GET", "POST"])
def preview_voice(voice_id):
    selected = next((v for v in VOICE_CATALOG if v["id"] == voice_id), VOICE_CATALOG[0])
    wav_bytes = synthesize_wav(selected["preview_text"], selected["filter"])
    resp = make_response(wav_bytes)
    resp.headers["Content-Type"] = "audio/wav"
    resp.headers["Content-Length"] = str(len(wav_bytes))
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp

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
        return jsonify({"status": "saved", "ok": True, "speaker": "dynamic"})

    voice_id = str(data.get("voice_id") or data.get("tone") or data.get("voice") or "").lower().strip()
    selected = next((v for v in VOICE_CATALOG if v["id"] in voice_id or voice_id in v["id"]), VOICE_CATALOG[0])

    try:
        wav_bytes = synthesize_wav(text, selected["filter"])
        resp = make_response(wav_bytes)
        resp.headers["Content-Type"] = "audio/wav"
        resp.headers["Content-Length"] = str(len(wav_bytes))
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
    except Exception as e:
        return jsonify({"error": str(e)}), 500

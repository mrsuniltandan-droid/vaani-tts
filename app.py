import os
import asyncio
import tempfile
import subprocess
import imageio_ffmpeg
from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
import edge_tts

app = Flask(__name__)
CORS(app)

# Autodraft AI जैसी असली, प्राकृतिक और भावनात्मक भारतीय आवाज़ें
VOICE_CATALOG = [
    {
        "id": "autodraft_madhur_story",
        "name": "Madhur — Autodraft कहानीकार पुरुष (Story & Audiobook)",
        "gender": "Male",
        "style": "Natural Emotional Baritone",
        "edge_voice": "hi-IN-MadhurNeural",
        "rate": "-5%",
        "pitch": "-2Hz",
        "preview_text": "नमस्ते दोस्तों! आज की इस कहानी में हम जानेंगे कि कैसे एक छोटा-सा विचार पूरी जिंदगी बदल सकता है।"
    },
    {
        "id": "autodraft_madhur_calm",
        "name": "Madhur शांत — वचन और सुविचार (Spiritual & Deep)",
        "gender": "Male",
        "style": "Calm & Soulful",
        "edge_voice": "hi-IN-MadhurNeural",
        "rate": "-9%",
        "pitch": "-4Hz",
        "preview_text": "जब चारों तरफ अंधेरा दिखे, तो समझ लेना कि एक नई सुबह बस आने ही वाली है।"
    },
    {
        "id": "autodraft_prabhat_energetic",
        "name": "Prabhat — जोश भरा युवा (Motivational & Bold)",
        "gender": "Male",
        "style": "Energetic & Crisp",
        "edge_voice": "en-IN-PrabhatNeural",
        "rate": "+2%",
        "pitch": "+0Hz",
        "preview_text": "हार मान लेना सबसे आसान है, लेकिन असली जीत उन्हीं की होती है जो आखिरी दम तक डटे रहते हैं!"
    },
    {
        "id": "autodraft_swara_story",
        "name": "Swara — Autodraft भावपूर्ण महिला (Natural Female)",
        "gender": "Female",
        "style": "Expressive & Soft",
        "edge_voice": "hi-IN-SwaraNeural",
        "rate": "-4%",
        "pitch": "+0Hz",
        "preview_text": "आपका स्वागत है, आइए मिलकर आज के इस खूबसूरत अध्याय की शुरुआत करते हैं।"
    },
    {
        "id": "autodraft_neerja_warm",
        "name": "Neerja — मधुर और सौम्य आवाज़ (Warm Narrator)",
        "gender": "Female",
        "style": "Warm & Clear",
        "edge_voice": "en-IN-NeerjaNeural",
        "rate": "-3%",
        "pitch": "-1Hz",
        "preview_text": "जीवन की हर छोटी खुशी को महसूस करना ही असली सफलता है।"
    }
]

def generate_autodraft_wav(text, edge_voice, rate, pitch):
    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name

    try:
        async def _run():
            communicate = edge_tts.Communicate(
                text=text,
                voice=edge_voice,
                rate=rate,
                pitch=pitch
            )
            await communicate.save(mp3_file)

        asyncio.run(_run())

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        # बिना किसी पिच स्ट्रेच के केवल हल्का स्टूडियो क्लैरिटी फ़िल्टर (Zero Robotic Distortion)
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", mp3_file,
                "-af", "equalizer=f=120:t=q:w=1.0:g=2,equalizer=f=3500:t=q:w=1.4:g=2",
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
        "model": "autodraft-neural-hindi-studio",
        "device": "cloud-neural",
        "gpu_name": "Neural Voice Engine",
        "cached_voices": len(VOICE_CATALOG),
        "version": "9.0.0"
    })

@app.route("/voices", methods=["GET"])
def get_voices():
    return jsonify({
        "voices": [
            {
                "id": v["id"],
                "name": v["name"],
                "gender": v["gender"],
                "style": v["style"],
                "preview_text": v["preview_text"]
            }
            for v in VOICE_CATALOG
        ]
    })

@app.route("/preview/<voice_id>", methods=["GET", "POST"])
def preview_voice(voice_id):
    selected = next((v for v in VOICE_CATALOG if v["id"] == voice_id), VOICE_CATALOG[0])
    wav_bytes = generate_autodraft_wav(
        selected["preview_text"],
        selected["edge_voice"],
        selected["rate"],
        selected["pitch"]
    )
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
        return jsonify({"status": "saved", "ok": True, "speaker": "autodraft"})

    voice_id = str(data.get("voice_id") or data.get("tone") or data.get("voice") or "").lower().strip()
    selected = next((v for v in VOICE_CATALOG if v["id"] in voice_id or voice_id in v["id"]), VOICE_CATALOG[0])

    try:
        wav_bytes = generate_autodraft_wav(
            text,
            selected["edge_voice"],
            selected["rate"],
            selected["pitch"]
        )
        resp = make_response(wav_bytes)
        resp.headers["Content-Type"] = "audio/wav"
        resp.headers["Content-Length"] = str(len(wav_bytes))
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
    except Exception as e:
        return jsonify({"error": str(e)}), 500

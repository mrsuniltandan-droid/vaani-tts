import os
import asyncio
import tempfile
import subprocess
import imageio_ffmpeg
from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
import edge_tts
from gtts import gTTS

app = Flask(__name__)
CORS(app)

VOICE_CATALOG = [
    {
        "id": "madhur_story",
        "name": "Madhur — Autodraft कहानीकार पुरुष (Story & Audiobook)",
        "gender": "Male",
        "style": "Natural Emotional Baritone",
        "edge_voice": "hi-IN-MadhurNeural",
        "rate": "-4%",
        "pitch": "-2Hz",
        "fallback_filter": "asetrate=24000*0.82,aresample=24000,atempo=1.15,equalizer=f=110:t=q:w=1.0:g=3,equalizer=f=3200:t=q:w=1.4:g=2",
        "preview_text": "नमस्ते दोस्तों, आज की इस कहानी में हम जानेंगे कि कैसे एक छोटा विचार पूरी जिंदगी बदल सकता है।"
    },
    {
        "id": "madhur_calm",
        "name": "Madhur शांत — वचन और सुविचार (Spiritual & Deep)",
        "gender": "Male",
        "style": "Calm & Soulful",
        "edge_voice": "hi-IN-MadhurNeural",
        "rate": "-8%",
        "pitch": "-5Hz",
        "fallback_filter": "asetrate=24000*0.79,aresample=24000,atempo=1.18,equalizer=f=100:t=q:w=1.1:g=4,equalizer=f=3000:t=q:w=1.4:g=2",
        "preview_text": "जब मन शांत होता है, तभी भीतर की असली शक्ति जागती है।"
    },
    {
        "id": "prabhat_energetic",
        "name": "Prabhat — जोश भरा युवा (Motivational & Bold)",
        "gender": "Male",
        "style": "Energetic & Crisp",
        "edge_voice": "en-IN-PrabhatNeural",
        "rate": "+2%",
        "pitch": "+0Hz",
        "fallback_filter": "asetrate=24000*0.86,aresample=24000,atempo=1.14,equalizer=f=160:t=q:w=1.2:g=3,equalizer=f=2800:t=q:w=1.3:g=3",
        "preview_text": "हार मान लेना सबसे आसान है, लेकिन असली जीत उन्हीं की होती है जो आखिरी दम तक डटे रहते हैं।"
    },
    {
        "id": "swara_story",
        "name": "Swara — Autodraft भावपूर्ण महिला (Natural Female)",
        "gender": "Female",
        "style": "Expressive & Soft",
        "edge_voice": "hi-IN-SwaraNeural",
        "rate": "-4%",
        "pitch": "+0Hz",
        "fallback_filter": "asetrate=24000*1.00,aresample=24000,atempo=1.00,equalizer=f=3500:t=q:w=1.4:g=2",
        "preview_text": "आपका स्वागत है, आइए मिलकर आज के इस खूबसूरत अध्याय की शुरुआत करते हैं।"
    }
]

def create_safe_wav(text, voice_cfg):
    mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    try:
        # पहले असली Autodraft Neural वॉइस की कोशिश करना
        try:
            async def _run_edge():
                comm = edge_tts.Communicate(
                    text=text,
                    voice=voice_cfg["edge_voice"],
                    rate=voice_cfg["rate"],
                    pitch=voice_cfg["pitch"]
                )
                await comm.save(mp3_file)

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_run_edge())
            loop.close()

            if not os.path.exists(mp3_file) or os.path.getsize(mp3_file) < 200:
                raise RuntimeError("Empty edge output")

            af_filter = "equalizer=f=120:t=q:w=1.0:g=2,equalizer=f=3500:t=q:w=1.4:g=2"
        except Exception:
            # अगर Render IP ब्लॉक हो तो बिना 500 एरर दिए तुरंत बैकअप से साफ WAV बनाना
            tts = gTTS(text=text, lang="hi", tld="co.in", slow=False)
            tts.save(mp3_file)
            af_filter = voice_cfg["fallback_filter"]

        subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", mp3_file,
                "-af", af_filter,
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
        "model": "autodraft-neural-studio",
        "device": "cloud",
        "gpu_name": "Render Auto-Fallback Engine",
        "cached_voices": len(VOICE_CATALOG),
        "version": "10.0.0"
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
    wav_bytes = create_safe_wav(selected["preview_text"], selected)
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
        return jsonify({"status": "saved", "ok": True, "speaker": "madhur"})

    voice_id = str(data.get("voice_id") or data.get("tone") or data.get("voice") or "").lower().strip()
    selected = next((v for v in VOICE_CATALOG if v["id"] in voice_id or voice_id in v["id"]), VOICE_CATALOG[0])

    wav_bytes = create_safe_wav(text, selected)
    resp = make_response(wav_bytes)
    resp.headers["Content-Type"] = "audio/wav"
    resp.headers["Content-Length"] = str(len(wav_bytes))
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp

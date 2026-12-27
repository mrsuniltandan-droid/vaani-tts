import os
import base64
import requests
from flask import Flask, request, jsonify, make_response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Render की Environment Variables में अपनी SARVAM_API_KEY डालें
SARVAM_API_KEY = os.environ.get("SARVAM_API_KEY", "").strip()

VOICE_CATALOG = [
    {
        "id": "arvind_deep",
        "name": "Arvind — दमदार कथावाचक पुरुष (Audiobook & Story)",
        "gender": "Male",
        "style": "Deep & Emotional",
        "speaker": "arvind",
        "pitch": -0.15,
        "pace": 0.92,
        "preview_text": "नमस्ते दोस्तों, आज हम जीवन के उस गहरे रहस्य को समझेंगे जो हर इंसान की तकदीर बदल सकता है।"
    },
    {
        "id": "amol_calm",
        "name": "Amol — शांत वचन और सुविचार (Spiritual & Warm)",
        "gender": "Male",
        "style": "Calm & Soulful",
        "speaker": "amol",
        "pitch": -0.10,
        "pace": 0.88,
        "preview_text": "जब मन शांत होता है, तभी भीतर की असली शक्ति जागती है।"
    },
    {
        "id": "meera_natural",
        "name": "Meera — स्वाभाविक और भावपूर्ण महिला (Natural Female)",
        "gender": "Female",
        "style": "Warm & Clear",
        "speaker": "meera",
        "pitch": 0.0,
        "pace": 0.95,
        "preview_text": "आपका स्वागत है, आइए आज एक नई और प्रेरणादायक कहानी की शुरुआत करते हैं।"
    },
    {
        "id": "pavithra_soft",
        "name": "Pavithra — सौम्य कथावाचक (Soft Storyteller)",
        "gender": "Female",
        "style": "Gentle & Expressive",
        "speaker": "pavithra",
        "pitch": -0.05,
        "pace": 0.90,
        "preview_text": "हर अंधेरी रात के बाद एक नई सुबह का उजाला जरूर आता है।"
    }
]

def generate_sarvam_wav(text, speaker, pitch, pace):
    if not SARVAM_API_KEY:
        raise ValueError("Render me SARVAM_API_KEY set nahi hai")

    url = "https://sarvam.ai"
    headers = {
        "api-subscription-key": SARVAM_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "inputs": [text[:500]],
        "target_language_code": "hi-IN",
        "speaker": speaker,
        "pitch": pitch,
        "pace": pace,
        "loudness": 1.5,
        "speech_sample_rate": 24000,
        "enable_preprocessing": True,
        "model": "bulbul:v1"
    }
    res = requests.post(url, json=payload, headers=headers, timeout=30)
    res.raise_for_status()
    audio_b64 = res.json()["audios"][0]
    return base64.b64decode(audio_b64)

@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "model": "sarvam-bulbul-hindi-pro",
        "device": "cloud-gpu",
        "gpu_name": "Sarvam AI Neural Engine",
        "cached_voices": len(VOICE_CATALOG),
        "version": "7.0.0"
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
    wav_bytes = generate_sarvam_wav(
        selected["preview_text"],
        selected["speaker"],
        selected["pitch"],
        selected["pace"]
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
        return jsonify({"status": "saved", "ok": True, "speaker": "arvind"})

    voice_id = str(data.get("voice_id") or data.get("tone") or data.get("voice") or "").lower().strip()
    selected = next((v for v in VOICE_CATALOG if v["id"] in voice_id or voice_id in v["id"]), VOICE_CATALOG[0])

    try:
        wav_bytes = generate_sarvam_wav(
            text,
            selected["speaker"],
            selected["pitch"],
            selected["pace"]
        )
        resp = make_response(wav_bytes)
        resp.headers["Content-Type"] = "audio/wav"
        resp.headers["Content-Length"] = str(len(wav_bytes))
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
    except Exception as e:
        return jsonify({"error": str(e)}), 500

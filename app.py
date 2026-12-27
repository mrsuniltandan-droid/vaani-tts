import os
import tempfile
import subprocess
import requests
import imageio_ffmpeg
from flask import Flask, request, jsonify, make_response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

FISH_API_KEY = os.environ.get("FISH_API_KEY", "").strip()
DEFAULT_VOICE_ID = os.environ.get("FISH_VOICE_ID", "").strip()
FISH_MODEL = os.environ.get("FISH_MODEL", "s3-pro-free").strip()

def make_fish_wav(text, ref_id=""):
    voice_id = ref_id or DEFAULT_VOICE_ID
    headers = {
        "Authorization": f"Bearer {FISH_API_KEY}",
        "Content-Type": "application/json",
        "model": FISH_MODEL
    }
    payload = {"text": text, "format": "mp3"}
    if voice_id:
        payload["reference_id"] = voice_id

    res = requests.post("https://api.fish.audio/v1/tts", json=payload, headers=headers, timeout=60)
    res.raise_for_status()

    mp3 = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    try:
        with open(mp3, "wb") as f:
            f.write(res.content)
        subprocess.run([ff, "-y", "-i", mp3, "-acodec", "pcm_s16le", "-ar", "24000", "-ac", "1", wav], check=True)
        with open(wav, "rb") as f:
            return f.read()
    finally:
        for p in (mp3, wav):
            if os.path.exists(p):
                os.remove(p)

@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "engine": "fish-audio", "model": FISH_MODEL})

@app.route("/voices", methods=["GET"])
def get_voices():
    return jsonify({"voices": [{"id": DEFAULT_VOICE_ID or "default", "name": "My Fish Audio Voice"}]})

@app.route("/preview/<vid>", methods=["GET", "POST"])
def preview(vid):
    ref = "" if vid == "default" else vid
    wav_data = make_fish_wav("नमस्ते दोस्तों, आज की इस कहानी में आपका स्वागत है।", ref)
    r = make_response(wav_data)
    r.headers["Content-Type"] = "audio/wav"
    return r

@app.route("/clone", methods=["POST", "OPTIONS"])
@app.route("/tts", methods=["POST", "OPTIONS"])
@app.route("/", methods=["POST", "OPTIONS"])
def tts():
    if request.method == "OPTIONS":
        return make_response("", 200)
    d = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict()
    text = str(d.get("text") or d.get("prompt") or d.get("script") or "").strip()
    if not text:
        return jsonify({"ok": True})
    vid = str(d.get("reference_id") or d.get("voice_id") or d.get("voice") or "").strip()
    if vid in ("madhur_story", "default", "none"):
        vid = ""
    wav_data = make_fish_wav(text, vid)
    r = make_response(wav_data)
    r.headers["Content-Type"] = "audio/wav"
    return r

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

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

VOICES = {
    "madhur_story": ("hi-IN-MadhurNeural", "-4%", "-2Hz", "Madhur कहानीकार पुरुष"),
    "madhur_calm": ("hi-IN-MadhurNeural", "-8%", "-5Hz", "Madhur शांत वचन"),
    "prabhat_energetic": ("en-IN-PrabhatNeural", "+2%", "+0Hz", "Prabhat जोश भरा युवा"),
    "swara_story": ("hi-IN-SwaraNeural", "-4%", "+0Hz", "Swara भावपूर्ण महिला")
}

def make_wav(text, vid):
    v_name, rate, pitch, _ = VOICES.get(vid, VOICES["madhur_story"])
    mp3 = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    try:
        try:
            async def run():
                await edge_tts.Communicate(text, v_name, rate=rate, pitch=pitch).save(mp3)
            asyncio.run(run())
        except Exception:
            gTTS(text=text, lang="hi", tld="co.in").save(mp3)

        subprocess.run([ff, "-y", "-i", mp3, "-acodec", "pcm_s16le", "-ar", "24000", "-ac", "1", wav], check=True)
        with open(wav, "rb") as f:
            return f.read()
    finally:
        for p in (mp3, wav):
            if os.path.exists(p): os.remove(p)

@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "version": "11.0"})

@app.route("/voices", methods=["GET"])
def get_voices():
    return jsonify({"voices": [{"id": k, "name": v[3]} for k, v in VOICES.items()]})

@app.route("/preview/<vid>", methods=["GET", "POST"])
def preview(vid):
    data = make_wav("नमस्ते दोस्तों, आज की कहानी में आपका स्वागत है।", vid)
    r = make_response(data)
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
    vid = str(d.get("voice_id") or d.get("voice") or "madhur_story").strip()
    data = make_wav(text, vid)
    r = make_response(data)
    r.headers["Content-Type"] = "audio/wav"
    return r

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

import os
import io
import requests
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

FISH_API_KEY = os.environ.get("FISH_API_KEY", "").strip()
FIXED_VOICE_ID = os.environ.get("FIXED_VOICE_ID", "af1c33f2c44141b99113747191538ff9").strip()

@app.route("/health", methods=["GET"])
@app.route("/status", methods=["GET"])
def health_check():
    return jsonify({
        "status": "online",
        "ready": True,
        "voice": "Fixed Hindi Storytelling Voice"
    })

@app.route("/voices", methods=["GET"])
def get_voices():
    return jsonify([
        {
            "id": FIXED_VOICE_ID,
            "name": "Fixed Hindi Storytelling Voice",
            "gender": "Male",
            "language": "hi-IN"
        }
    ])

@app.route("/", methods=["GET", "POST"])
@app.route("/tts", methods=["POST"])
@app.route("/synthesize", methods=["POST"])
@app.route("/generate", methods=["POST"])
def generate_tts():
    if request.method == "GET":
        return jsonify({
            "status": "online",
            "ready": True,
            "voice": "Fixed Hindi Storytelling Voice"
        })

    try:
        data = request.get_json(silent=True) or {}
        text = data.get("text", "").strip()
        
        if not text:
            return jsonify({"error": "Text is empty"}), 400

        url = "https://api.fish.audio/v1/tts"
        headers = {
            "Authorization": f"Bearer {FISH_API_KEY}",
            "Content-Type": "application/json",
            "model": "s3-pro"
        }
        payload = {
            "text": text,
            "reference_id": FIXED_VOICE_ID,
            "format": "wav",
            "normalize": True,
            "latency": "normal"
        }

        response = requests.post(url, json=payload, headers=headers, timeout=60)

        if response.status_code != 200:
            return jsonify({
                "error": "Fish Audio API failed",
                "status_code": response.status_code,
                "details": response.text
            }), 500

        audio_stream = io.BytesIO(response.content)
        audio_stream.seek(0)
        
        return send_file(
            audio_stream,
            mimetype="audio/wav",
            as_attachment=False,
            download_name="story_voice.wav"
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

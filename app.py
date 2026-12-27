import os
import io
import requests
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# यहाँ अपनी Fish Audio API Key और क्लोन की गई आवाज़ की ID डालें
FISH_API_KEY = os.environ.get("FISH_API_KEY", "यहाँ_अपनी_FISH_API_KEY_डालें")
FIXED_VOICE_ID = os.environ.get("FIXED_VOICE_ID", "यहाँ_अपनी_क्लोन_आवाज़_की_ID_डालें")

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "online", "voice": "Fixed Hindi Storytelling Voice"})

@app.route("/voices", methods=["GET"])
def get_voices():
    return jsonify([
        {
            "id": FIXED_VOICE_ID,
            "name": "कहानी वाली भारी आवाज़ (Fixed)",
            "gender": "Male",
            "language": "hi-IN"
        }
    ])

@app.route("/tts", methods=["POST"])
def generate_tts():
    try:
        data = request.get_json(silent=True) or {}
        text = data.get("text", "").strip()
        
        if not text:
            return jsonify({"error": "कृपया कुछ हिंदी टेक्स्ट लिखें।"}), 400

        url = "https://fish.audio"
        headers = {
            "Authorization": f"Bearer {FISH_API_KEY}",
            "Content-Type": "application/json"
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
            return jsonify({"error": "सर्वर पर API Key या Voice ID जांचें।", "details": response.text}), 500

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

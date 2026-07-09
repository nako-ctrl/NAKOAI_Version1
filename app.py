from flask import Flask, render_template, request, jsonify
import requests
import os

app = Flask(__name__)

NEGOTIATION_API_URL = os.getenv("NEGOTIATION_API_URL", "http://localhost:8000/negotiate")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        user_message = request.json.get("message")
        if not user_message:
            return jsonify({"response": ["Please send a message to start chatting!"]}), 400
        
        response = requests.post(NEGOTIATION_API_URL, json={"message": user_message}, timeout=30)
        response.raise_for_status()
        
        bot_response = response.json().get("response", ["Sorry, I couldn’t process that—try again?"])
        return jsonify({"response": bot_response})
    except requests.RequestException as e:
        return jsonify({"response": [f"Error connecting to Ako Ai: {str(e)}"]}), 500

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
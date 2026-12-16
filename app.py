from html import escape
import os
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

PAGE = """
<h2>AI Log Analyzer</h2>
<form method="post" action="/analyze">
  <textarea name="log" rows="10" cols="70" placeholder="Paste error log here"></textarea><br>
  <button>Analyze</button>
</form>
"""

@app.route("/")
def home():
    return render_template_string(PAGE)

@app.route("/health")
def health():
    return jsonify(status="ok")

@app.route("/analyze", methods=["POST"])
def analyze():
    log = request.form.get("log", "")[:4000]
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return "AI key not set", 500
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + model + ":generateContent?key=" + key)
    body = {"contents": [{"parts": [{"text":
        "You are a DevOps engineer. Explain the cause and fix of this log "
        "in simple words:\n" + log}]}]}
    try:
        r = requests.post(url, json=body, timeout=60)
        data = r.json()
        if "candidates" not in data:
            return f"<pre>Gemini error ({r.status_code}):\n{data}</pre>", 502
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"<pre>Request failed: {e}</pre>", 502
    return f"<pre style='white-space:pre-wrap'>{escape(text)}</pre><a href='/'>Back</a>"
   

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    print("debug:", os.environ.get("GEMINI_API_KEY"))

import os
import sys
import urllib.parse

import joblib
from flask import Flask, jsonify, render_template, request

MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model", "waf_model.joblib")
MAX_LEN = 2000
SUSPICIOUS = ("'", '"', "<", ">", ";", "--", "/*", "../", "..\\", "\x00", "|", "`", "$(",
              "union", "select", "drop ", "insert ", "delete ", "script", "onerror", "onload",
              "alert(", "/etc/", "cmd.exe", "or 1=1")

if not os.path.exists(MODEL_FILE):
    sys.exit("Model not found. Run python train_model.py first.")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
model = joblib.load(MODEL_FILE)


def clean(text):
    return urllib.parse.unquote_plus(str(text)).strip().lower()


def looks_suspicious(text):
    return any(sign in text for sign in SUSPICIOUS)


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/analyzer")
def analyzer():
    return render_template("analyzer.html")


@app.get("/vulnerabilities")
def vulnerabilities():
    return render_template("vulnerabilities.html")


@app.get("/model")
def analysis():
    return render_template("model.html")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/api/check")
def check():
    text = str((request.get_json(silent=True) or {}).get("text", "")).strip()
    if not text:
        return jsonify(error="Please enter a request to analyze."), 400
    if len(text) > MAX_LEN:
        return jsonify(error=f"Too long. Maximum is {MAX_LEN} characters."), 400
    if "\x00" in text or "\ufffd" in text:
        return jsonify(error="Unsupported characters. Please paste plain text (UTF-8)."), 400
    cleaned = clean(text)
    if not looks_suspicious(cleaned):
        return jsonify(label="Normal", is_attack=False, confidence=None, checked_by="rules")
    try:
        probs = model.predict_proba([cleaned])[0]
        best = int(probs.argmax())
        label = str(model.classes_[best])
        return jsonify(label=label, is_attack=label != "Normal",
                       confidence=round(float(probs[best]) * 100), checked_by="model")
    except Exception:
        app.logger.exception("prediction failed")
        return jsonify(error="Something went wrong. Please try again."), 500


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Request too large."), 413


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))

"""app.py - AI-WAF web app and JSON API (Flask).   Run: python app.py   ->   http://127.0.0.1:5000"""
import json
import os
import sys

import joblib
from flask import Flask, jsonify, render_template, request

from preprocess import clean_text

BASE = os.path.dirname(os.path.abspath(__file__))
MODEL_FILE = os.path.join(BASE, "model", "waf_model.joblib")
METRICS_FILE = os.path.join(BASE, "results", "metrics.json")
MAX_LEN = 2000

if not os.path.exists(MODEL_FILE):
    sys.exit("Model not found. Run  python train_model.py  first (see README).")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024            # reject huge request bodies
model = joblib.load(MODEL_FILE)
metrics = json.load(open(METRICS_FILE)) if os.path.exists(METRICS_FILE) else {}


def confidence_level(percent):
    return "High" if percent >= 90 else "Medium" if percent >= 70 else "Low"


def top_reasons(text, n=5):
    """The text fragments that influenced the decision the most (simple explanation)."""
    tfidf, clf = model[0], model[-1]
    importances = getattr(clf, "feature_importances_", None)
    if importances is None:
        return []
    vec = tfidf.transform([text])
    names = tfidf.get_feature_names_out()
    scored = sorted(((names[i], vec[0, i] * importances[i]) for i in vec.nonzero()[1]), key=lambda x: -x[1])
    return [s[0] for s in scored[:n]]


def error(message, status):
    return jsonify(error=message), status


@app.get("/")
def index():
    acc = metrics.get("main", {}).get("accuracy")
    return render_template("index.html", acc=f"{acc * 100:.1f}%" if acc else None)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/info")
def info():
    return jsonify(model="Random Forest + TF-IDF (character n-grams)", classes=[str(c) for c in model.classes_],
                   max_input_length=MAX_LEN, metrics=metrics.get("main", {}))


@app.post("/api/check")
def check():
    text = str((request.get_json(silent=True) or {}).get("text", "")).strip()
    if not text:
        return error("Please type or paste something first.", 400)
    if len(text) > MAX_LEN:
        return error(f"Too long. Maximum is {MAX_LEN} characters.", 400)
    if "\x00" in text or "\ufffd" in text:
        return error("This text uses an unsupported encoding. Please paste plain text (UTF-8).", 400)
    try:
        cleaned = clean_text(text)
        probs = model.predict_proba([cleaned])[0]
        best = int(probs.argmax())
        label = str(model.classes_[best])
        percent = round(float(probs[best]) * 100, 1)
        is_attack = label != "Normal"
        return jsonify(
            label=label, is_attack=is_attack, confidence=percent, confidence_level=confidence_level(percent),
            message=("This input contains patterns that are common in web attacks (for example SQL or script injection). "
                     "A firewall should block it." if is_attack else
                     "Nothing suspicious found. This looks like a regular request."),
            reasons=top_reasons(cleaned) if is_attack else [])
    except Exception:
        app.logger.exception("prediction failed")
        return error("Something went wrong. Please try again.", 500)


@app.errorhandler(404)
def not_found(_):
    return error("Not found.", 404)


@app.errorhandler(405)
def bad_method(_):
    return error("Method not allowed.", 405)


@app.errorhandler(413)
def too_big(_):
    return error("Request too large.", 413)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

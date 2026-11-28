"""
train_model.py - Train and evaluate the AI-WAF model.

Input : data/dataset.csv   (CSIC 2010 HTTP dataset, see README)
Output: model/waf_model.joblib       the trained main model (used by app.py)
        results/metrics.json         scores of all models (shown in the app)
        results/confusion_matrix.png

Run:    python train_model.py
"""
import json
import os
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from preprocess import clean_text

DATA_FILE = "data/dataset.csv"
TARGET_ROWS = 40000     # large files are sampled down to about this many rows
CHUNK = 100000          # the file is read in chunks so it never has to fit in memory

# ---------------------------------------------------------------- 1) Load data
if not os.path.exists(DATA_FILE):
    sys.exit(f"{DATA_FILE} not found. Put the dataset there first (see README).")

# Find the text column(s) and the label column automatically
TEXT_NAMES = ["payload", "payloads", "sentence", "text", "query", "request", "input", "data"]
LABEL_NAMES = ["label", "labels", "class", "classification", "category", "type", "attack_type", "target"]
header = pd.read_csv(DATA_FILE, nrows=5, encoding_errors="replace")
low = {c.lower().strip(): c for c in header.columns}
text_cols = [low[n] for n in TEXT_NAMES if n in low][:1]
if not text_cols:   # CSIC 2010: the request is split into "URL" and "content" columns
    text_cols = [low[n] for n in ("url", "content") if n in low]
label_col = next((low[n] for n in LABEL_NAMES if n in low), None)
if not text_cols or label_col is None:
    sys.exit(f"Could not find the columns. Columns in file: {list(header.columns)}")


def read_chunks():
    return pd.read_csv(DATA_FILE, usecols=text_cols + [label_col], chunksize=CHUNK, encoding_errors="replace")


total = sum(len(c) for c in read_chunks())                     # pass 1: count rows
frac = min(1.0, TARGET_ROWS / total)
parts = [c.dropna(subset=[label_col]).sample(frac=frac, random_state=42) for c in read_chunks()]  # pass 2: sample
df = pd.concat(parts, ignore_index=True)
df["payload"] = df[text_cols].fillna("").astype(str).agg(" ".join, axis=1)   # join URL + content
df = df.rename(columns={label_col: "label"})[["payload", "label"]]
if set(df["label"].astype(str).unique()) <= {"0", "1"}:
    df["label"] = df["label"].astype(int).map({0: "Normal", 1: "Attack"})   # 0 = normal, 1 = attack
df["label"] = df["label"].astype(str)

# ---------------------------------------------------------------- 2) Clean
df["text"] = df["payload"].map(clean_text)      # URL-decode, trim, lowercase (see preprocess.py)
df = df[df["text"] != ""]
rows_sampled = len(df)
df = df.drop_duplicates(subset="text")          # remove duplicates BEFORE splitting (no leakage)
print(f"Rows in file: {total} | sampled: {rows_sampled} | after removing duplicates: {len(df)}")
print("Class counts:\n", df["label"].value_counts(), "\n")

# ---------------------------------------------------------------- 3) Split 80% train / 20% test
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"])

# ---------------------------------------------------------------- 4) Train and compare models
# Each model = TF-IDF (text -> numbers) + classifier. TF-IDF is inside the pipeline,
# so it learns from the training data only.
models = {
    "Baseline 1: Majority class": DummyClassifier(strategy="most_frequent"),
    "Baseline 2: Logistic Regression": LogisticRegression(max_iter=1000),
    "Main: Random Forest": RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
}
scores = {}
for name, clf in models.items():
    pipe = make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(2, 4), max_features=20000), clf)
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    acc, f1 = float((pred == y_test).mean()), float(f1_score(y_test, pred, average="macro"))
    scores[name] = {"accuracy": round(acc, 4), "macro_f1": round(f1, 4)}
    print(f"{name:34s} accuracy={acc:.3f}   macro-F1={f1:.3f}")
    if name.startswith("Main"):
        main_pipe, main_pred = pipe, pred

# ---------------------------------------------------------------- 5) Details of the main model
print("\nPer-class precision / recall (Main: Random Forest):\n")
print(classification_report(y_test, main_pred))
os.makedirs("results", exist_ok=True)
ConfusionMatrixDisplay.from_predictions(y_test, main_pred, xticks_rotation=30, cmap="Blues")
plt.title("Confusion Matrix - Random Forest")
plt.tight_layout()
plt.savefig("results/confusion_matrix.png", dpi=150)

# ---------------------------------------------------------------- 6) Save the model and the scores for the app
os.makedirs("model", exist_ok=True)
joblib.dump(main_pipe, "model/waf_model.joblib", compress=3)
labels = sorted(df["label"].unique())
with open("results/metrics.json", "w") as f:
    json.dump({"data": {"rows_in_file": int(total), "rows_after_dedup": int(len(df)),
                        "class_counts": {k: int(v) for k, v in df["label"].value_counts().items()}},
               "models": scores,
               "main": {"name": "Random Forest", **scores["Main: Random Forest"], "labels": labels,
                        "confusion_matrix": confusion_matrix(y_test, main_pred, labels=labels).tolist()}}, f, indent=2)
print("Saved: results/confusion_matrix.png, results/metrics.json, model/waf_model.joblib")

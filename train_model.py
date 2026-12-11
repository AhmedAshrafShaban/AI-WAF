import os
import sys
import urllib.parse

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

DATA_FILE = "data/dataset.csv"
TARGET_ROWS = 40000
CHUNK = 100000

if not os.path.exists(DATA_FILE):
    sys.exit(f"{DATA_FILE} not found. Download the real dataset and put it there first.")

TEXT_NAMES = ["payload", "payloads", "sentence", "text", "query", "request", "input", "data"]
LABEL_NAMES = ["label", "labels", "class", "classification", "category", "type", "attack_type", "target"]
header = pd.read_csv(DATA_FILE, nrows=5, encoding_errors="replace")
low = {c.lower().strip(): c for c in header.columns}
text_cols = [low[n] for n in TEXT_NAMES if n in low][:1]
if not text_cols:
    text_cols = [low[n] for n in ("url", "content") if n in low]
label_col = next((low[n] for n in LABEL_NAMES if n in low), None)
if not text_cols or label_col is None:
    sys.exit(f"Could not find the columns. Columns in file: {list(header.columns)}\n"
             f"Rename the text column to 'payload' and the class column to 'label'.")

def read_chunks():
    return pd.read_csv(DATA_FILE, usecols=text_cols + [label_col], chunksize=CHUNK, encoding_errors="replace")

total = sum(len(c) for c in read_chunks())
frac = min(1.0, TARGET_ROWS / total)
parts = [c.dropna(subset=[label_col]).sample(frac=frac, random_state=42) for c in read_chunks()]
df = pd.concat(parts, ignore_index=True)
df["payload"] = df[text_cols].fillna("").astype(str).agg(" ".join, axis=1)
df = df.rename(columns={label_col: "label"})[["payload", "label"]]
if set(df["label"].astype(str).unique()) <= {"0", "1"}:
    df["label"] = df["label"].astype(int).map({0: "Normal", 1: "Attack"})
df["label"] = df["label"].astype(str)
before = df["label"].value_counts()

df["text"] = df["payload"].map(lambda t: urllib.parse.unquote_plus(str(t)).strip().lower())
df = df[df["text"] != ""]
rows_before = len(df)
df = df.drop_duplicates(subset="text")
print(f"Rows in file: {total} | sampled: {rows_before} | after removing duplicates: {len(df)}")
print("Class counts:\n", df["label"].value_counts(), "\n")

os.makedirs("results", exist_ok=True)
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
pd.DataFrame({"Before removing duplicates": before, "After removing duplicates": df["label"].value_counts()}).plot.bar(ax=axes[0], rot=0)
axes[0].set_title("Class distribution")
lengths = df["text"].str.len()
lengths.clip(upper=lengths.quantile(0.99)).hist(bins=40, ax=axes[1])
axes[1].set_title("Request length (characters)")
plt.tight_layout()
plt.savefig("results/preprocessing.png", dpi=150)
plt.close()

X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"])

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
    scores[name] = [(pred == y_test).mean(), f1_score(y_test, pred, average="macro")]
    print(f"{name:34s} accuracy={scores[name][0]:.3f}   macro-F1={scores[name][1]:.3f}")

pd.DataFrame(scores, index=["Accuracy", "Macro-F1"]).T.plot.bar(rot=10, ylim=(0, 1))
plt.title("Model comparison")
plt.tight_layout()
plt.savefig("results/model_comparison.png", dpi=150)
plt.close()

print("\nPer-class precision / recall (Main: Random Forest):\n")
print(classification_report(y_test, pred))
os.makedirs("results", exist_ok=True)
ConfusionMatrixDisplay.from_predictions(y_test, pred, xticks_rotation=30, cmap="Blues")
plt.title("Confusion Matrix - Random Forest")
plt.tight_layout()
plt.savefig("results/confusion_matrix.png", dpi=150)
print("Saved: results/preprocessing.png, results/model_comparison.png, results/confusion_matrix.png")

os.makedirs("model", exist_ok=True)
joblib.dump(pipe, "model/waf_model.joblib", compress=3)
print("Saved: model/waf_model.joblib")

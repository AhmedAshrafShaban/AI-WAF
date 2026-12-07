# Documentation

## 1. Architecture

```mermaid
flowchart LR
  U[Browser] -->|POST /api/check| A[Flask app: app.py]
  A --> R[Pattern check]
  R -->|suspicious| M[Model: TF-IDF + Random Forest]
  M --> A
  R -->|clean| A
  A -->|JSON| U
  D[(data/dataset.csv)] --> T[train_model.py]
  T -->|saves| F[(model/waf_model.joblib)]
  F --> M
```

| Part | File | Job |
|---|---|---|
| Web pages | `templates/`, `static/style.css` | Landing page, request analyzer, vulnerabilities guide, model analysis |
| Web server and API | `app.py` | Validates input, runs the pattern check and the model, returns JSON |
| Training | `train_model.py` | Reads the dataset, cleans it, trains and evaluates three models, saves the main model |
| Model | `model/waf_model.joblib` | The trained pipeline loaded by `app.py` |

### Training pipeline
1. Read `data/dataset.csv` in chunks and sample up to 40,000 rows.
2. Join the `URL` and `content` columns into one text; labels become Normal or Attack.
3. Decode URL encoding, trim, lowercase, and remove duplicates **before** splitting (no data leakage).
4. Split 80% train and 20% test (stratified).
5. Train three models: Majority class (baseline), Logistic Regression (baseline), Random Forest (main). Each is a pipeline of TF-IDF on 2–4 character pieces followed by the classifier, so TF-IDF learns from training data only.
6. Report accuracy, macro-F1, precision and recall, and save the confusion matrix and the main model.

### Request flow
1. The browser sends the text to `POST /api/check`.
2. The server rejects empty, too long, or unreadable input with HTTP 400.
3. The text is cleaned the same way as in training.
4. **Pattern check:** if the text has no suspicious character or keyword, it is marked safe (`checked_by: rules`) and the model is not used.
5. Otherwise the model returns a class with its probability (`checked_by: model`).
6. The page shows **Attack detected** or **Safe request**, with the confidence when the model was used.

## 2. User guide

1. Open the app and choose **Launch analyzer**.
2. Paste a URL, request parameter, or text, or click an example (**Normal**, **SQL injection**, **XSS**, **Path traversal**, **Command injection**).
3. Click **Analyze request**.
4. Read the result card.

| Result | Meaning |
|---|---|
| **Safe request** (green) | No malicious patterns were detected. |
| **Attack detected** (red) | The request was classified as potentially malicious. |
| **Prediction confidence** | How sure the model is about its answer. Shown when the model was used. |
| **Checked by: Pattern check** | No suspicious characters or keywords were found, so the model was not needed. |
| **Recent checks** | Your last checks, kept until you refresh the page. |

Other pages: **Vulnerabilities** explains each attack in English and Arabic, and **Model** shows the dataset, the model comparison and the confusion matrix.

| Message | What to do |
|---|---|
| Please enter a request to analyze. | The box is empty; paste a request. |
| Too long. Maximum is 2000 characters. | Shorten the text. |
| Unsupported characters. Please paste plain text (UTF-8). | Paste plain text only. |
| Something went wrong. Please try again. | Wait a moment and retry. |

## 3. API

All responses are JSON.

### `POST /api/check`
Request:
```json
{"text": "http://localhost:8080/tienda1/publico/anadir.jsp?id=3' OR '1'='1"}
```
Response `200`:
```json
{"label": "Attack", "is_attack": true, "confidence": 96, "checked_by": "model"}
```
`checked_by` is `model` or `rules`. When it is `rules`, `confidence` is `null` and the label is `Normal`.
Errors:

| Status | `error` |
|---|---|
| 400 | Please enter a request to analyze. |
| 400 | Too long. Maximum is 2000 characters. |
| 400 | Unsupported characters. Please paste plain text (UTF-8). |
| 413 | Request too large. |
| 500 | Something went wrong. Please try again. |

Example:
```
curl -X POST http://127.0.0.1:5000/api/check -H "Content-Type: application/json" -d "{\"text\": \"search?q=shoes\"}"
```

### `GET /health`
Returns `{"status": "ok"}`. Used by the hosting platform to check that the app is running.

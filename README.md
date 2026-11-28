# 🛡️ AI-WAF – AI Web Application Firewall

AI-WAF reads the text of a web request and tells you whether it looks like an **attack** (SQL injection, script injection, ...) or a **normal** request. It comes with a simple web page and a JSON API.

**Live demo:** `<add your Render URL here>`

![Home](docs/screenshots/1-home.png)

## Features
- Paste a request URL and get a clear answer: **Looks safe** or **Possible attack detected**.
- Confidence percentage with a plain-language level (High / Medium / Low).
- “Why?” – the text fragments that influenced the decision.
- Input validation: empty input, more than 2000 characters, unsupported characters.
- Friendly error messages, responsive layout (desktop, tablet, mobile).
- JSON API (`/api/check`, `/api/info`, `/health`) – see [docs/API.md](docs/API.md).

## Screenshots
| Safe request | Attack detected |
|---|---|
| ![safe](docs/screenshots/2-result-safe.png) | ![attack](docs/screenshots/3-result-attack.png) |

| Empty input | Too long | Mobile |
|---|---|---|
| ![empty](docs/screenshots/4-error-empty.png) | ![long](docs/screenshots/5-error-too-long.png) | ![mobile](docs/screenshots/6-mobile.png) |

*(UI screenshots. Scores shown in the app come from your own training run.)*

## Quick start

**1. Install** (Python 3.12 recommended)
```
pip install -r requirements.txt
```

**2. Get the dataset** – download `csic_database.csv` from
[Kaggle – CSIC 2010 Web Application Attacks](https://www.kaggle.com/datasets/ispangler/csic-2010-web-application-attacks)
and save it as `data/dataset.csv`.

**3. Train and evaluate** (a few minutes)
```
python train_model.py
```
This creates `model/waf_model.joblib`, `results/metrics.json` and `results/confusion_matrix.png`.

**4. Run the app**
```
python app.py
```
Open http://127.0.0.1:5000

### Run with Docker
```
docker build -t ai-waf .
docker run -p 5000:5000 ai-waf
```
(The trained model in `model/` must exist before building – run step 3 first.)

### Deploy
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) (Render, free tier, one click from this repo).

## How it works
```
request text -> clean (URL-decode, lowercase) -> TF-IDF on 2-4 character pieces -> Random Forest -> Attack / Normal + confidence
```
Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Results (CSIC 2010, 20% unseen test set)
| Model | Accuracy | Macro-F1 |
|---|---|---|
| Baseline 1: Majority class | 0.625 | 0.385 |
| Baseline 2: Logistic Regression | 0.926 | 0.922 |
| **Main: Random Forest** | **0.919** | **0.914** |

Random Forest confusion matrix: 1941 attacks caught, **177 attacks missed**, **98 normal requests blocked by mistake**, 1171 normal requests allowed.
The simple Logistic Regression baseline scores about the same, which shows the patterns in this dataset are easy to learn.

## Limitations
- Binary classification only (Normal / Attack) – it does not say which attack type.
- Trained on one public dataset (CSIC 2010): traffic generated with security tools on one demo web shop, not real users.
- About 8% of attacks were missed and about 8% of normal requests were blocked in our test.
- Works best on full request text like the training data; very short fragments are less reliable.
- Not a replacement for a production firewall. More in [docs/MARKET_READINESS.md](docs/MARKET_READINESS.md).

## Documentation
| Document | Content |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, data flow, model |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | How to use the app, how to read results |
| [docs/API.md](docs/API.md) | API endpoints and examples |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Docker and Render deployment |
| [docs/MARKET_READINESS.md](docs/MARKET_READINESS.md) | Value, competitors, business idea, limitations |
| [docs/ui_design/](docs/ui_design/) | Original UI/UX design screens |

## Project structure
```
app.py            web app + API (Flask)
train_model.py    data cleaning, training, evaluation
preprocess.py     the cleaning function shared by training and app
templates/ static/   the web page
model/ results/   created by train_model.py
data/             put dataset.csv here
docs/             documentation
Dockerfile, render.yaml, requirements.txt
```

## Dataset credit
HTTP DATASET CSIC 2010 – Carmen Torrano Giménez, Alejandro Pérez Villegas, Gonzalo Álvarez Marañón, Information Security Institute, CSIC (Spanish National Research Council). DOI 10.23721/100/1478804. Original: http://www.isi.csic.es/dataset/

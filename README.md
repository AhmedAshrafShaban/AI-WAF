<h1 align="center">🛡️ AI-WAF</h1>
<p align="center"><b>Detect web attacks before they reach your application, using machine learning.</b></p>
<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.8-F7931E?logo=scikitlearn&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white">
</p>

<p align="center"><img src="docs/screenshots/1-landing.png" alt="AI-WAF landing page" width="100%"></p>

**Live demo:** `<add your Render URL here>`

AI-WAF reads a request (a URL, a request parameter, or any text) and tells you whether it looks like a web attack. The project includes the training code, a web interface, and a small JSON API.

## Features
- Four pages: landing page, request analyzer, vulnerabilities guide (English and Arabic), and model analysis.
- Result card: **Attack detected** or **Safe request**, with a prediction confidence bar.
- One-click examples (normal, SQL injection, XSS, path traversal, command injection) and a list of recent checks.
- Two-step check: a quick pattern check, then the machine learning model for suspicious requests.
- Input validation: empty input, more than 2000 characters, unsupported characters.
- Friendly error messages and a responsive layout (desktop and mobile).
- JSON API: `POST /api/check`, `GET /health`.

## Screenshots
<table>
  <tr>
    <td width="50%"><b>Attack detected</b><br><img src="docs/screenshots/3-attack.png" alt="Attack detected" width="100%"></td>
    <td width="50%"><b>Safe request</b><br><img src="docs/screenshots/4-safe.png" alt="Safe request" width="100%"></td>
  </tr>
  <tr>
    <td width="50%"><b>Vulnerabilities guide</b><br><img src="docs/screenshots/6-vulnerabilities.png" alt="Vulnerabilities guide" width="100%"></td>
    <td width="50%"><b>Model analysis</b><br><img src="docs/screenshots/7-model.png" alt="Model analysis" width="100%"></td>
  </tr>
  <tr>
    <td width="50%"><b>Request analyzer</b><br><img src="docs/screenshots/2-analyzer.png" alt="Request analyzer" width="100%"></td>
    <td width="50%"><b>Input validation</b><br><img src="docs/screenshots/5-error-empty.png" alt="Validation error" width="100%"></td>
  </tr>
</table>

<p align="center"><b>Mobile</b><br><img src="docs/screenshots/8-mobile.png" alt="Mobile view" width="300"></p>

## How it works
1. **Pattern check:** the request is decoded and scanned for suspicious characters and keywords (quotes, `<`, `;`, `../`, `union`, `script`, ...). A request with none of them is marked safe.
2. **Machine learning model:** a suspicious request is sent to a Random Forest (TF-IDF on 2–4 character pieces), which answers attack or normal with a confidence score.

## Installation
Python 3.12 is recommended.
```
pip install -r requirements.txt
```

## Dataset
Download `csic_database.csv` from [Kaggle – CSIC 2010 Web Application Attacks](https://www.kaggle.com/datasets/ispangler/csic-2010-web-application-attacks) and save it as `data/dataset.csv`.

HTTP DATASET CSIC 2010 was created by Carmen Torrano Giménez, Alejandro Pérez Villegas and Gonzalo Álvarez Marañón (Information Security Institute, CSIC, Spain). DOI 10.23721/100/1478804. Original files: http://www.isi.csic.es/dataset/

## Running
```
python train_model.py
python app.py
```
Run both commands inside the project folder, then open http://127.0.0.1:5000 in your browser.

`train_model.py` trains and evaluates the models, saves `results/confusion_matrix.png`, and saves the model to `model/waf_model.joblib`, which `app.py` loads.

### Docker
```
docker build -t ai-waf .
docker run -p 5000:5000 ai-waf
```
Run `python train_model.py` first, so `model/waf_model.joblib` exists.

### Deploy on Render
1. Push this repository (including `model/waf_model.joblib`) to GitHub.
2. On https://render.com choose **New → Web Service**, connect the repository, and select **Docker** as the runtime.
3. Set the health check path to `/health`, deploy, and copy the public URL into this README.

## Results
Evaluated on a held-out 20% test set from CSIC 2010.

| Model | Accuracy | Macro-F1 |
|---|---|---|
| Baseline 1: Majority class | 0.625 | 0.385 |
| Baseline 2: Logistic Regression | 0.926 | 0.922 |
| Main: Random Forest | 0.919 | 0.914 |

Random Forest confusion matrix: 1941 attacks caught, 177 attacks missed, 98 normal requests blocked by mistake, 1171 normal requests allowed.

## Limitations
- Two classes only (Normal and Attack); the attack type is not identified.
- Trained on one public dataset generated with security tools on a demo web shop, not on real users' traffic.
- About 8% of attacks were missed and about 8% of normal requests were blocked in our test.
- The model learned from one demo web shop, so very different requests (for example a link to another website) are not reliable. The pattern check runs first to avoid wrong blocks on such requests.
- The evaluation numbers above measure the model alone, not the pattern check.
- It is a student project and does not replace a production firewall.

## Documentation
- [Architecture, user guide and API](docs/DOCUMENTATION.md)
- [Market readiness](docs/MARKET_READINESS.md)

## Project structure
```
app.py            web app and API
train_model.py    data preparation, training, evaluation
templates/        landing page and analyzer
static/           styles
data/             dataset.csv goes here
model/            trained model (created by train_model.py)
results/          confusion matrix (created by train_model.py)
docs/             documentation and screenshots
Dockerfile, requirements.txt
```

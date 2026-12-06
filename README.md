# GBP Review Sentiment & Attribute-Level Intelligence Agent

Assignment 3 from the ProManage GBP assessment. This prototype analyzes customer reviews at two levels and exports the required two-sheet Excel report.

## Features
- Category-aware attribute catalog for restaurant, hotel, healthcare, retail, banking and automobile businesses.
- Review-level sentiment, confidence indicator, customer intent and complaint themes.
- Attribute-level Positive / Negative / Neutral / Mixed labels, confidence, evidence and improvement suggestions.
- Custom attributes per review.
- Excel upload and export (`Review Summary`, `Attribute Sentiment`).
- SQLite processing history and FastAPI endpoints.
- Optional local Ollama LLM. **No OpenAI API key is required.**

## Important model limitation
The default engine is an explainable local keyword/sentence baseline so the prototype runs immediately without credentials or network access. It is not a calibrated ML model and can miss sarcasm, nuanced implicit sentiment or multilingual feedback. For stronger contextual analysis, install Ollama and set `USE_OLLAMA=true` in `.env`; the app falls back to the local baseline if Ollama is unavailable.

## Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Run the UI
```bash
streamlit run streamlit_app.py
```
Open the local URL shown by Streamlit.

## Run the API
```bash
uvicorn api:app --reload
```
- `GET /health`
- `POST /analyze` JSON: `{"review_id":"R101","business_name":"The Green Fork","business_category":"Restaurant","review_text":"Staff were friendly but the waiting area was dirty."}`
- `GET /history`
- `POST /analyze-excel` multipart Excel upload; returns an Excel report.

## Excel format
Required column: `Review Text`. Optional: `Review ID`, `Business Name`, `Business Category`.
Output contains:
1. `Review Summary`
2. `Attribute Sentiment` (one row per detected attribute).

## Optional local LLM (Ollama)
1. Install Ollama and pull a model, e.g. `ollama pull llama3.1`.
2. Set `USE_OLLAMA=true` in `.env`.
3. Start Ollama, then run the app. No cloud API key is needed.

## Structure
- `src/analyzer.py`: category catalogs, sentiment analysis and optional Ollama call.
- `src/storage.py`: SQLite history.
- `src/exports.py`: Excel report builder.
- `api.py`: REST endpoints.
- `streamlit_app.py`: interactive demo UI.


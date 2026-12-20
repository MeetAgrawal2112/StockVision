# StockVision

**Full-Stack Multimodal Stock Price Prediction & Sentiment Analytics Platform**

StockVision predicts the next trading session's **OHLCV** (Open, High, Low, Close, Volume) for major **NSE India** equities by combining a **3-member LSTM neural network ensemble** over engineered technical indicators with live **Google Gemini LLM news sentiment**, served through a production-style **FastAPI** backend, **MongoDB** persistence layer, and a **React + Vite + Tailwind CSS** frontend.

---

## Highlights

- **Multimodal ML Inference**: 3-model Keras/TensorFlow LSTM ensemble (`window=5`, `20` engineered features) paired with per-ticker `StandardScaler` preprocessing and target reconstruction (`gap`, `intra`, `up`, `dn`, `vol`).
- **Live News Sentiment Pipeline**: Google Gemini REST integration (`gemini-3-flash-preview` with automatic fallback models) scores recent company news and computes 5-day sentiment moving averages (`Sentiment_Score`, `Sentiment_MA5`).
- **Non-Blocking FastAPI Backend**: Typed Pydantic v2 request/response schemas, interactive Swagger UI (`/docs`) and ReDoc (`/redoc`), threadpool-offloaded ML inference (`run_in_threadpool`), lazy MongoDB connection & indexing, and structured HTTP status mapping (`400`, `404`, `500`, `502`, `503`).
- **Offline Evaluation & Explainability**: Live endpoint (`/metrics/`) computes `MAE`, `RMSE`, `MAPE`, and `R²` directly from 4,842 held-out test predictions across 20 NSE stocks.
- **Full-Stack Web UI**: Multi-page React 18 application supporting single-stock forecasting, sentiment & news breakdown, offline model metrics, paginated MongoDB prediction history, and side-by-side multi-ticker comparison (up to 5 tickers).
- **CI Verified**: Automated GitHub Actions workflow runs offline `pytest` (29 tests) and builds the production React bundle on every push and pull request.

---

## Architecture

```mermaid
flowchart LR
    UI["React + Vite UI<br/>(localhost:5173)"] -->|REST / JSON| API["FastAPI + Uvicorn<br/>(localhost:8000)"]
    API -->|run_in_threadpool| SVC["Prediction Service"]
    SVC --> INF["LSTM Ensemble Inference<br/>(3 Keras Models + 20 Scalers)"]
    INF -->|2y Daily OHLCV| YF["Yahoo Finance"]
    INF -->|5-Day News Sentiment| GEM["Google Gemini API"]
    SVC -->|Persist & Index| DB[("MongoDB<br/>predictions collection")]
    API -->|/metrics/| CSV["Offline Test Artifact<br/>(4,842 rows)"]
```

---

## Offline Evaluation Metrics

Computed from [`artifacts/test_predictions.csv`](artifacts/test_predictions.csv) (`n = 4,842` held-out test samples across 20 NSE tickers):

| Target | MAE | RMSE | MAPE | R² | Samples |
|---|---:|---:|---:|---:|---:|
| **Open** | 11.76 | 33.19 | 0.59% | 0.9998 | 4,842 |
| **High** | 19.11 | 45.45 | 0.91% | 0.9997 | 4,842 |
| **Low** | 19.63 | 46.54 | 0.98% | 0.9996 | 4,842 |
| **Close** | 25.29 | 54.65 | 1.20% | 0.9995 | 4,842 |
| **Volume** | 2,364,293.31 | 5,819,387.68 | 38.99% | 0.6399 | 4,842 |

### Supported NSE Tickers (20)

`ADANIENT`, `ADANIPORTS`, `APOLLOHOSP`, `ASIANPAINT`, `BAJAJ-AUTO`, `BAJAJFINSV`, `BAJFINANCE`, `ONGC`, `POWERGRID`, `RELIANCE`, `SBILIFE`, `SBIN`, `SHRIRAMFIN`, `SUNPHARMA`, `TATASTEEL`, `TECHM`, `TITAN`, `TMPV`, `TRENT`, `WIPRO` *(append `.NS` for Yahoo Finance lookup, e.g. `RELIANCE.NS`)*

### Engineered Features (20)

`Log_Return`, `Log_Return_lag1`, `Log_Return_lag2`, `Return_3d`, `Return_5d`, `Overnight_Gap`, `RSI_14`, `MACD_Hist_Pct`, `Close_to_SMA5`, `Stoch_K`, `Volatility_5d`, `ATR_14_Pct`, `HL_Range_Pct`, `Volume_Zscore_20`, `Volume_to_SMA20`, `OBV_Slope_10`, `Sentiment_Score`, `Sentiment_MA5`, `DOW_sin`, `DOW_cos`

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2, Starlette |
| **ML / Data** | TensorFlow / Keras, Scikit-learn, Joblib, Pandas, NumPy, yfinance |
| **LLM Sentiment** | Google Gemini REST API (`generateContent`), `requests`, `python-dotenv` |
| **Database** | MongoDB, PyMongo (lazy client with compound & descending indexes) |
| **Frontend** | React 18, Vite 5, Tailwind CSS 3, React Router 7, Lucide Icons |
| **Testing & CI** | Pytest, HTTPX (`TestClient`), GitHub Actions |

---

## Project Structure

```text
.
├── .github/workflows/ci.yml        # GitHub Actions CI (backend tests + frontend build)
├── artifacts/                      # Saved Keras ensemble, scalers, and test predictions
│   ├── best_lstm_ohlcv.keras
│   ├── lstm_ohlcv_member_1.keras
│   ├── lstm_ohlcv_member_2.keras
│   ├── lstm_ohlcv_member_3.keras
│   ├── preprocessing_metadata.joblib
│   └── test_predictions.csv
├── frontend/                       # React 18 + Vite + Tailwind CSS client
│   ├── .env.example
│   └── src/
│       ├── components/             # Navbar, PredictionCard, SentimentSummary, MetricCard, etc.
│       ├── pages/                  # Predict, Metrics, History, PredictionDetail, Compare
│       ├── services/api.js         # Centralized REST client
│       └── utils/formatters.js
├── predictor/                      # Core API & ML package
│   ├── check_gemini_models.py      # Helper script to list accessible Gemini models
│   ├── db.py                       # Lazy PyMongo client & index setup
│   ├── gemini_sentiment.py         # Gemini LLM news sentiment pipeline
│   ├── inference.py                # Feature engineering, scaling & LSTM ensemble inference
│   ├── schemas.py                  # Pydantic v2 request/response models
│   ├── services.py                 # Prediction orchestration & persistence
│   ├── tests.py                    # Core unit & API tests (25 tests)
│   ├── urls.py                     # Router export
│   └── views.py                    # FastAPI APIRouter endpoints
├── tests/
│   └── test_endpoints.py           # Integration & routing tests (4 tests)
├── conftest.py                     # Pytest root path bootstrap
├── pytest.ini                      # Pytest discovery config (tests/ + predictor/tests.py)
├── main.py                         # FastAPI app entrypoint, CORS & lifespan hooks
├── run.py                          # Uvicorn launcher script
├── requirements.txt                # Backend dependencies
├── .env.example                    # Backend environment template
├── .gitignore
├── LICENSE                         # MIT License
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11+ (tested on Python 3.13)
- Node.js 18+ and npm
- MongoDB running locally (`mongodb://localhost:27017`) or a MongoDB Atlas URI
- A [Google Gemini API key](https://aistudio.google.com/) (required for live `/predict/` and `/compare/` calls; `/metrics/`, `/history/`, and the test suite work without it)

### 1. Clone the Repository

```bash
git clone https://github.com/MeetAgrawal2112/StockVision.git
cd StockVision
```

### 2. Backend Setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and set MONGODB_URI, MONGODB_DB_NAME, and GEMINI_API_KEY

python run.py
# Or: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Verify the running server:
- **API Root**: `http://localhost:8000/`
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **Health Check**: `http://localhost:8000/health/`

### 3. Frontend Setup

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. By default, Vite proxies API paths (`/predict`, `/history`, `/predictions`, `/compare`, `/metrics`, `/health`) directly to `http://localhost:8000`.

---

## API Reference

Both trailing-slash (`/predict/`) and non-trailing-slash (`/predict`) paths are supported.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API metadata and endpoint catalog |
| `POST` | `/predict/` | Predict next trading session's OHLCV + sentiment |
| `GET` | `/history/?ticker=RELIANCE.NS&days=30` | Fetch historical daily OHLCV (1–365 days) |
| `GET` | `/predictions/?page=1&page_size=10&ticker=` | Paginated past predictions from MongoDB |
| `GET` | `/predictions/{prediction_id}/` | Retrieve a single prediction by MongoDB ObjectId |
| `GET` | `/compare/?tickers=RELIANCE.NS,SBIN.NS` | Compare forecasts for 1–5 comma-separated tickers |
| `GET` | `/metrics/` | Offline evaluation metrics (`MAE`, `RMSE`, `MAPE`, `R²`) |
| `GET` | `/health/` | Model ensemble and MongoDB readiness probe |

### Example Request

```bash
curl -X POST http://localhost:8000/predict/ \
  -H "Content-Type: application/json" \
  -d '{"ticker": "RELIANCE.NS"}'
```

---

## Running Tests

The test suite runs completely offline (mocking external Yahoo Finance, Gemini, and MongoDB calls):

```bash
source .venv/bin/activate
pytest -v
```

---

## Known Limitations & Disclaimer

- **Model Compatibility**: Predictions are supported only for the 20 NSE tickers that have saved training-time scalers in `artifacts/preprocessing_metadata.joblib`. Requesting unsupported tickers returns HTTP `400` (or per-ticker error in `/compare/`).
- **Scikit-learn Version**: Saved scalers were pickled with scikit-learn `1.6.1`; newer versions emit an `InconsistentVersionWarning` at load time.
- **Educational Purpose Only**: StockVision is a research and portfolio project. Forecast outputs are **not financial or investment advice**.

---

## License

This project is licensed under the [MIT License](LICENSE) — © 2026 Meet Agrawal.

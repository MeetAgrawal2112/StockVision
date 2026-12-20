
# predictor/inference.py

from pathlib import Path
import logging
import os
import re
import tempfile
import threading

import joblib
import numpy as np
import pandas as pd
import yfinance as yf
from tensorflow.keras.models import load_model

logger = logging.getLogger(__name__)

# ============================================================
# PATHS AND MODEL CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
import sys
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
ARTIFACTS_DIR = BASE_DIR / "artifacts"

MODEL_PATHS = [
    ARTIFACTS_DIR / "lstm_ohlcv_member_1.keras",
    ARTIFACTS_DIR / "lstm_ohlcv_member_2.keras",
    ARTIFACTS_DIR / "lstm_ohlcv_member_3.keras",
]

METADATA_PATH = ARTIFACTS_DIR / "preprocessing_metadata.joblib"

REQUIRED_RAW_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
DEFAULT_HISTORY_PERIOD = "2y"
VALID_HISTORY_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}
DEFAULT_SENTIMENT_SCORE = 0.0
_YFINANCE_CACHE_LOCK = threading.Lock()
_YFINANCE_CACHE_CONFIGURED = False


class StockDataError(RuntimeError):
    """Raised when Yahoo Finance cannot provide usable daily OHLCV data."""


class DrishtiTrainingCompatibilityError(RuntimeError):
    """Retained safeguard until the training-time sentiment transform is verified."""

# ============================================================
# LOAD TRAINING METADATA AND MODELS ONCE
# ============================================================

def load_artifacts():
    required_paths = [*MODEL_PATHS, METADATA_PATH]
    missing = [str(p) for p in required_paths if not p.is_file()]

    if missing:
        raise FileNotFoundError(
            "Required model artifacts are missing:\n"
            + "\n".join(missing)
        )

    metadata = joblib.load(METADATA_PATH)

    features = metadata.get("features")
    targets = metadata.get("targets")
    window = metadata.get("window")
    ticker_splits = metadata.get("ticker_splits")

    if not features or not targets or not window or not ticker_splits:
        raise ValueError("The preprocessing metadata is incomplete.")

    if len(features) != 20:
        raise ValueError(
            f"Expected 20 trained features, found {len(features)}."
        )

    if len(targets) != 5:
        raise ValueError(
            f"Expected 5 prediction targets, found {len(targets)}."
        )

    models = [load_model(str(path), compile=False) for path in MODEL_PATHS]

    for model in models:
        expected_shape = tuple(model.input_shape[1:])
        if expected_shape != (int(window), len(features)):
            raise ValueError(
                f"Model expects input {expected_shape}, but metadata "
                f"specifies ({window}, {len(features)})."
            )

    return models, metadata


MODELS, METADATA = load_artifacts()

FEATURES = METADATA["features"]
TARGETS = METADATA["targets"]
WINDOW = int(METADATA["window"])

# The metadata notes that preprocessing scalers are ticker-specific.
TICKER_SCALERS = METADATA["ticker_splits"]


def get_ticker_scaler(ticker: str):
    """Return only an exact training key or an evidenced NSE symbol match.

    Training metadata and saved evaluation rows use bare symbols (for example,
    RELIANCE). RELIANCE.NS is an established API input for that training symbol;
    no other exchange suffix is stripped or mapped.
    """
    requested = str(ticker).strip().upper()
    candidate_keys = [requested]
    if requested.endswith(".NS"):
        base_symbol = requested[:-3]
        if base_symbol in TICKER_SCALERS:
            candidate_keys.append(base_symbol)

    logger.info(
        "Resolving preprocessing scaler: requested_ticker=%s candidate_keys=%s available_keys=%s",
        requested,
        candidate_keys,
        sorted(TICKER_SCALERS),
    )
    for key in candidate_keys:
        if key in TICKER_SCALERS:
            return key, TICKER_SCALERS[key]

    raise ValueError(
        f"No saved ticker-specific preprocessing scaler is compatible with "
        f"'{requested}'. Available training ticker keys: "
        f"{', '.join(sorted(TICKER_SCALERS))}."
    )


# ============================================================
# COMPANY NAME / TICKER RESOLUTION
# ============================================================

def resolve_yahoo_ticker(company_name: str) -> str:
    name = str(company_name).strip()

    if not name:
        raise ValueError("Provide a company name or stock ticker.")

    is_ticker = "." in name or (
        name.isupper() and " " not in name and len(name) <= 20
    )
    if is_ticker:
        return name.upper()

    try:
        search = yf.Search(name, max_results=10)
        quotes = getattr(search, "quotes", []) or []

        equities = [
            q for q in quotes
            if q.get("quoteType") == "EQUITY" and q.get("symbol")
        ]

        if equities:
            # Prefer Indian exchange listings when available.
            indian = [
                q for q in equities
                if q["symbol"].endswith((".NS", ".BO"))
            ]
            selected = (indian or equities)[0]
            return selected["symbol"].upper()

    except Exception:
        logger.exception("Yahoo Finance company search failed.")

    # A final direct lookup will validate the name/ticker via yfinance.
    return name.upper()


def configure_yfinance_cache() -> None:
    """Point yfinance's SQLite caches at a writable configurable directory."""
    global _YFINANCE_CACHE_CONFIGURED
    if _YFINANCE_CACHE_CONFIGURED:
        return
    with _YFINANCE_CACHE_LOCK:
        if _YFINANCE_CACHE_CONFIGURED:
            return
        cache_dir = os.getenv("YFINANCE_CACHE_DIR") or os.path.join(
            tempfile.gettempdir(), "stockvision", "yfinance"
        )
        try:
            os.makedirs(cache_dir, exist_ok=True)
            yf.set_tz_cache_location(cache_dir)
        except Exception as exc:
            logger.exception("Could not initialize the yfinance cache")
            raise StockDataError("Yahoo Finance local cache is unavailable.") from exc
        _YFINANCE_CACHE_CONFIGURED = True


def normalize_ohlcv_frame(
    history: pd.DataFrame,
    ticker: str,
    *,
    minimum_rows: int = 1,
) -> pd.DataFrame:
    """Normalize yfinance output into a validated, date-indexed OHLCV frame."""
    if history is None or not isinstance(history, pd.DataFrame) or history.empty:
        raise StockDataError(f"No historical stock data found for ticker: {ticker}.")

    history = history.copy()
    if isinstance(history.columns, pd.MultiIndex):
        levels = [history.columns.get_level_values(i) for i in range(history.columns.nlevels)]
        column_level = next(
            (i for i, values in enumerate(levels)
             if set(REQUIRED_RAW_COLUMNS).issubset(set(values))),
            None,
        )
        if column_level is None:
            raise StockDataError("Stock data is missing required OHLCV columns.")
        history.columns = levels[column_level]

    missing = [column for column in REQUIRED_RAW_COLUMNS if column not in history.columns]
    if missing:
        raise StockDataError(
            "Stock data is missing required OHLCV columns: " + ", ".join(missing)
        )

    history = history.loc[:, REQUIRED_RAW_COLUMNS].copy()
    try:
        parsed_index = pd.to_datetime(history.index, errors="coerce")
        valid_index = ~pd.isna(parsed_index)
        history = history.loc[valid_index].copy()
        history.index = pd.DatetimeIndex(parsed_index[valid_index], name="Date")
        for column in REQUIRED_RAW_COLUMNS:
            history[column] = pd.to_numeric(history[column], errors="coerce")
    except (TypeError, ValueError, OverflowError) as exc:
        raise StockDataError("Stock data contains invalid dates or OHLCV values.") from exc

    history = history.replace([np.inf, -np.inf], np.nan)
    history = history.dropna(subset=REQUIRED_RAW_COLUMNS)
    history = history[~history.index.duplicated(keep="last")].sort_index()
    positive_prices = (history[["Open", "High", "Low", "Close"]] > 0).all(axis=1)
    nonnegative_volume = history["Volume"] >= 0
    history = history.loc[positive_prices & nonnegative_volume]

    if len(history) < minimum_rows:
        raise StockDataError(
            f"Only {len(history)} valid daily OHLCV rows were returned for {ticker}; "
            f"at least {minimum_rows} are required."
        )
    return history


def download_history(ticker: str, period: str | None = None) -> pd.DataFrame:
    """Download validated daily OHLCV history with a date index.

    Two years is the default to cover rolling indicator warm-up plus the
    saved model's input window. Override with ``STOCK_HISTORY_PERIOD`` or the
    optional ``period`` argument when a longer period is needed.
    """
    if not isinstance(ticker, str) or not ticker.strip():
        raise ValueError("A valid stock ticker is required.")
    ticker = ticker.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.^=_-]{0,19}", ticker):
        raise ValueError("The stock ticker contains invalid characters.")

    period = (period or os.getenv("STOCK_HISTORY_PERIOD") or DEFAULT_HISTORY_PERIOD).strip().lower()
    if period not in VALID_HISTORY_PERIODS:
        raise ValueError(
            "STOCK_HISTORY_PERIOD must be one of: "
            + ", ".join(sorted(VALID_HISTORY_PERIODS))
        )

    configure_yfinance_cache()
    try:
        history = yf.download(
            ticker,
            period=period,
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
            timeout=20,
        )
    except Exception as exc:
        logger.exception("Yahoo Finance history download failed for %s", ticker)
        raise StockDataError(f"Stock data provider failed while retrieving {ticker}.") from exc

    minimum_rows = max(20, WINDOW) + WINDOW - 1
    return normalize_ohlcv_frame(history, ticker, minimum_rows=minimum_rows)


# ============================================================
# ============================================================
# Matches compute_live_features() in the training notebook
# ============================================================

def compute_live_features(
    history: pd.DataFrame,
    sentiment_score: float = 0.0,
    sentiment_ma5: float = 0.0,
    sentiment_days: list = None,
) -> pd.DataFrame:

    x = history.copy()

    close = x["Close"].astype(float)
    op = x["Open"].astype(float)
    high = x["High"].astype(float)
    low = x["Low"].astype(float)
    volume = x["Volume"].astype(float)

    # Returns
    log_close = np.log(close)
    log_return = log_close.diff()

    x["Log_Return"] = log_return
    x["Log_Return_lag1"] = log_return.shift(1)
    x["Log_Return_lag2"] = log_return.shift(2)

    x["Return_3d"] = close.pct_change(3)
    x["Return_5d"] = close.pct_change(5)
    x["Overnight_Gap"] = np.log(op / close.shift(1))

    # RSI-14 (same rolling-average calculation as notebook)
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)

    x["RSI_14"] = 100 - (100 / (1 + rs))

    # MACD histogram percentage
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()

    x["MACD_Hist_Pct"] = (macd - signal) / close

    # Price relative to SMA-5
    sma5 = close.rolling(5).mean()
    x["Close_to_SMA5"] = close / sma5 - 1

    # Stochastic %K
    low14 = low.rolling(14).min()
    high14 = high.rolling(14).max()

    x["Stoch_K"] = (
        100 * (close - low14)
        / (high14 - low14).replace(0, np.nan)
    )

    # Volatility and true range
    x["Volatility_5d"] = log_return.rolling(5).std()

    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    x["ATR_14_Pct"] = true_range.rolling(14).mean() / close
    x["HL_Range_Pct"] = (high - low) / close

    # Volume indicators
    volume_mean20 = volume.rolling(20).mean()
    volume_std20 = volume.rolling(20).std()

    x["Volume_Zscore_20"] = (
        (volume - volume_mean20)
        / volume_std20.replace(0, np.nan)
    )
    x["Volume_to_SMA20"] = volume / volume_mean20

    direction = np.sign(close.diff()).fillna(0)
    obv = (direction * volume).cumsum()
    x["OBV_Slope_10"] = obv.diff(10) / 10

    # Sentiment features
    x["Sentiment_Score"] = float(sentiment_score)
    x["Sentiment_MA5"] = float(sentiment_ma5)

    if sentiment_days and isinstance(sentiment_days, list):
        daily_scores = [
            float(d.get("sentiment_score", 0.5))
            for d in sentiment_days
            if isinstance(d, dict) and "sentiment_score" in d
        ]
        if len(daily_scores) == WINDOW and len(x) >= WINDOW:
            x.iloc[-WINDOW:, x.columns.get_loc("Sentiment_Score")] = daily_scores
            x.iloc[-1, x.columns.get_loc("Sentiment_Score")] = float(sentiment_score)
            x.iloc[-1, x.columns.get_loc("Sentiment_MA5")] = float(sentiment_ma5)

    # Calendar features
    dow = x.index.day_of_week
    x["DOW_sin"] = np.sin(2 * np.pi * dow / 5)
    x["DOW_cos"] = np.cos(2 * np.pi * dow / 5)

    x = x.replace([np.inf, -np.inf], np.nan)

    return x


# ============================================================
# TARGET RECONSTRUCTION
# Targets: gap, intra, up, dn, vol
# ============================================================

def reconstruct_ohlcv(
    relative_targets: np.ndarray,
    close: np.ndarray,
    vol_reference: np.ndarray,
) -> pd.DataFrame:

    relative_targets = np.asarray(relative_targets, dtype=float)
    close = np.asarray(close, dtype=float).reshape(-1)
    vol_reference = np.asarray(vol_reference, dtype=float).reshape(-1)

    # Prevent numerical overflow from extreme model outputs.
    relative_targets = np.clip(relative_targets, -20, 20)

    open_price = close * np.exp(relative_targets[:, 0])
    close_price = open_price * np.exp(relative_targets[:, 1])

    high_price = (
        np.maximum(open_price, close_price)
        * np.exp(np.maximum(relative_targets[:, 2], 0))
    )

    low_price = (
        np.minimum(open_price, close_price)
        / np.exp(np.maximum(relative_targets[:, 3], 0))
    )

    predicted_volume = vol_reference * np.exp(relative_targets[:, 4])

    return pd.DataFrame({
        "Open": open_price,
        "High": high_price,
        "Low": low_price,
        "Close": close_price,
        "Volume": predicted_volume,
    })



# ============================================================
# MAIN PREDICTION FUNCTION
# ============================================================


def predict_stock(company_name: str) -> dict:
    """
    Predict the next session's OHLCV.
    """

    if not isinstance(company_name, str) or not company_name.strip():
        raise ValueError("Provide a company name or stock ticker.")

    try:
        from .gemini_sentiment import fetch_company_sentiment
    except ImportError:
        from predictor.gemini_sentiment import fetch_company_sentiment

    finance_ticker = resolve_yahoo_ticker(company_name)
    scaler_key, scaler_pack = get_ticker_scaler(finance_ticker)

    logger.info(
        "Using preprocessing scaler key %s for ticker %s",
        scaler_key,
        finance_ticker,
    )

    # If company_name is bare ticker, resolve full name to enhance Gemini news retrieval
    resolved_name = company_name.strip()
    if resolved_name.upper() == finance_ticker.upper() or "." in resolved_name:
        try:
            info_name = yf.Ticker(finance_ticker).info.get("longName")
            if info_name:
                resolved_name = info_name
        except Exception:
            pass

    sentiment = fetch_company_sentiment(resolved_name, finance_ticker)
    history = download_history(finance_ticker)

    sentiment_score = float(sentiment.get("sentiment_score", 0.5))
    sentiment_ma5 = float(sentiment.get("sentiment_ma5", 0.5))

    logger.info(
        "Feeding sentiment to LSTM model: ticker=%s sentiment_score=%.4f sentiment_ma5=%.4f",
        finance_ticker,
        sentiment_score,
        sentiment_ma5,
    )

    # 4. Build features and run the existing LSTM.
    # -------------------------------------------------
    features_df = compute_live_features(
        history,
        sentiment_score=sentiment_score,
        sentiment_ma5=sentiment_ma5,
        sentiment_days=sentiment.get("days"),
    )
    features_df = features_df.dropna(subset=FEATURES)

    if len(features_df) < WINDOW:
        raise StockDataError(
            "Not enough complete feature rows remain to create "
            f"the model's {WINDOW}-day input sequence."
        )

    latest_features = features_df[FEATURES].astype(float)

    clipped = latest_features.clip(
        lower=scaler_pack["clip_low"],
        upper=scaler_pack["clip_high"],
        axis=1,
    )

    scaled_features = scaler_pack["scaler_x"].transform(clipped)
    sequence = scaled_features[-WINDOW:][None, :, :]

    scaled_predictions = np.mean(
        [
            model.predict(sequence, verbose=0)
            for model in MODELS
        ],
        axis=0,
    )

    relative_targets = scaler_pack["scaler_y"].inverse_transform(
        scaled_predictions
    )

    volume_reference = np.exp(
        np.log(history["Volume"].astype(float))
        .ewm(span=10, min_periods=5)
        .mean()
        .iloc[-1]
    )

    last_close = float(history["Close"].iloc[-1])

    predicted = reconstruct_ohlcv(
        relative_targets,
        np.array([last_close]),
        np.array([volume_reference]),
    ).iloc[0]

    last_date = pd.Timestamp(history.index[-1])

    if last_date.tzinfo is not None:
        last_date = last_date.tz_localize(None)

    next_date = last_date + pd.offsets.BDay(1)

    articles_list = [
        {
            "date": day.get("date"),
            "published_date": article.get("published_date") or day.get("date"),
            "title": article.get("title"),
            "source_url": article.get("source_url") or article.get("url"),
            "body": article.get("body"),
        }
        for day in sentiment.get("days", [])
        for article in day.get("articles", [])
    ]

    return {
        "ticker": finance_ticker,
        "last_historical_date": last_date.date().isoformat(),
        "estimated_next_trading_date": next_date.date().isoformat(),

        "predicted_open": round(float(predicted["Open"]), 4),
        "predicted_high": round(float(predicted["High"]), 4),
        "predicted_low": round(float(predicted["Low"]), 4),
        "predicted_close": round(float(predicted["Close"]), 4),
        "predicted_volume": round(float(predicted["Volume"]), 2),
        "sentiment_score_used": sentiment_score,
        "sentiment_ma5": sentiment_ma5,
        "articles": articles_list,
        "news_articles": articles_list,
        "news_article_count": len(articles_list),
        "sentiment_by_day": [
            {
                "date": day["date"],
                "sentiment_score": day["sentiment_score"],
                "news": day.get("articles", []) or [{"title": None, "source_url": None, "body": None}],
            }
            for day in sentiment.get("days", [])
        ],
        "gdelt_tone": 0,
        "gdelt_article_count": 0,
    }


if __name__ == "__main__":
    import sys
    import json

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    target = sys.argv[1] if len(sys.argv) > 1 else "Reliance Industries"
    print("=" * 65)
    print(f" Running Stock Prediction for: {target}")
    print("=" * 65)

    try:
        res = predict_stock(target)
        print("\n[SUCCESS] Prediction Generated:")
        print(f"-> Ticker                 : {res['ticker']}")
        print(f"-> Last Historical Date   : {res['last_historical_date']}")
        print(f"-> Next Trading Date      : {res['estimated_next_trading_date']}")
        print(f"-> Predicted Close Price  : {res['predicted_close']}")
        print(f"-> Predicted Open Price   : {res['predicted_open']}")
        print(f"-> Predicted High Price   : {res['predicted_high']}")
        print(f"-> Predicted Low Price    : {res['predicted_low']}")
        print(f"-> Predicted Volume       : {res['predicted_volume']}")
        print(f"-> Sentiment Score Used   : {res['sentiment_score_used']:.4f}")
        print(f"-> Sentiment MA5 Used     : {res['sentiment_ma5']:.4f}")
        print(f"-> Articles Count         : {len(res['articles'])}\n")

        print("Gemini Articles:")
        for idx, art in enumerate(res["articles"], 1):
            print(f"  {idx}. [{art.get('date')}] {art.get('title')}")
            print(f"     Source: {art.get('source_url')}")
            print(f"     Summary: {art.get('body')}\n")

        print("=" * 65)
        print("Output (without articles in training features):")
        display_res = {k: v for k, v in res.items() if k not in ("articles", "news_articles", "sentiment_by_day")}
        print(json.dumps(display_res, indent=2))
        print("=" * 65)
    except Exception as exc:
        print(f"\n[ERROR] Prediction failed: {exc}", file=sys.stderr)
        sys.exit(1)


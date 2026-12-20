import logging
import math
import re
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd
import yfinance as yf
from fastapi import APIRouter, Body, Query
from fastapi.responses import JSONResponse
from starlette import status
from starlette.concurrency import run_in_threadpool

try:
    from bson import ObjectId
except ImportError:
    class ObjectId:
        def __init__(self, value):
            self.value = str(value)

        @staticmethod
        def is_valid(value):
            return bool(re.fullmatch(r"[0-9a-fA-F]{24}", str(value)))

        def __str__(self):
            return self.value

        def __repr__(self):
            return f"ObjectId('{self.value}')"

try:
    from pymongo.errors import PyMongoError
except ImportError:
    class PyMongoError(RuntimeError):
        pass

from . import db
from . import inference
from .gemini_sentiment import GeminiNewsError
from .inference import StockDataError
from .schemas import (
    CompareResponse,
    ErrorResponse,
    HealthResponse,
    HistoryResponse,
    MetricsResponse,
    PaginatedPredictionsResponse,
    PredictRequest,
    PredictionDetailResponse,
    PredictionResponse,
)
from .services import prediction_for

logger = logging.getLogger("predictor.views")
TICKER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.^=_-]{0,19}$")

router = APIRouter()


def safe_doc(document):
    document["_id"] = str(document["_id"])
    for key, value in list(document.items()):
        if isinstance(value, datetime):
            document[key] = value.astimezone(timezone.utc).isoformat()
    return document


def api_error(message: str, code: int) -> JSONResponse:
    return JSONResponse(status_code=code, content={"success": False, "error": message})


def validate_identifier(value):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 100:
        return None
    value = value.strip()
    if "." in value or (value.isupper() and " " not in value):
        if not TICKER_RE.fullmatch(value):
            return None
    return value


@router.post("/predict", include_in_schema=False)
@router.post(
    "/predict/",
    tags=["Predictions"],
    summary="Forecast next trading session OHLCV",
    response_model=PredictionResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def predict(payload: Optional[PredictRequest] = Body(default=None)):
    body = payload.model_dump() if payload is not None else {}

    identifier = validate_identifier(body.get("ticker") or body.get("company_name"))
    if identifier is None:
        return api_error("Provide a valid ticker or company_name.", status.HTTP_400_BAD_REQUEST)

    requested_date = body.get("date")
    if requested_date is not None:
        try:
            if not isinstance(requested_date, str):
                raise ValueError
            parsed_date = datetime.strptime(requested_date, "%Y-%m-%d")
            if parsed_date.date().isoformat() != requested_date:
                raise ValueError
        except ValueError:
            return api_error("date must use YYYY-MM-DD format.", status.HTTP_400_BAD_REQUEST)

    try:
        # Run blocking ML inference, yfinance fetch, and Gemini request off the event loop.
        result = await run_in_threadpool(prediction_for, identifier)
        if requested_date and requested_date != result.get("estimated_next_trading_date"):
            return api_error(
                "The saved model predicts only the next trading session: "
                f"{result.get('estimated_next_trading_date')}.",
                status.HTTP_400_BAD_REQUEST,
            )
        return JSONResponse(status_code=status.HTTP_200_OK, content=result)
    except ValueError as exc:
        return api_error(str(exc), status.HTTP_400_BAD_REQUEST)
    except StockDataError as exc:
        logger.exception("Stock data retrieval failed")
        return api_error(str(exc), status.HTTP_502_BAD_GATEWAY)
    except GeminiNewsError as exc:
        logger.exception(
            "Gemini news sentiment failed (stage=%s upstream_status=%s)",
            exc.stage,
            exc.upstream_status,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            if exc.stage == "configuration"
            else status.HTTP_502_BAD_GATEWAY,
            content={"success": False, "error": str(exc), "stage": exc.stage},
        )
    except (PyMongoError, db.DatabaseConfigurationError):
        logger.exception("Prediction persistence failed")
        return api_error(
            "Prediction could not be saved because the database is unavailable.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        logger.exception("Prediction service failed")
        return api_error("An internal prediction error occurred.", status.HTTP_500_INTERNAL_SERVER_ERROR)


@router.get("/history", include_in_schema=False)
@router.get(
    "/history/",
    tags=["Market Data"],
    summary="Fetch historical daily OHLCV data from Yahoo Finance",
    response_model=HistoryResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
def history(
    ticker: Optional[str] = Query(default=None, description="Stock ticker symbol (e.g., RELIANCE.NS)"),
    days: str = Query(default="30", description="Number of calendar days (1 to 365)"),
):
    ticker_val = validate_identifier(ticker)
    if not ticker_val:
        return api_error("A valid ticker query parameter is required.", status.HTTP_400_BAD_REQUEST)

    try:
        days_int = int(days)
        if not 1 <= days_int <= 365:
            raise ValueError
    except (TypeError, ValueError):
        return api_error("days must be an integer from 1 to 365.", status.HTTP_400_BAD_REQUEST)

    try:
        inference.configure_yfinance_cache()
        frame = yf.download(
            ticker_val,
            period=f"{days_int}d",
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
            timeout=10,
        )
        if frame is None or frame.empty:
            return api_error("No historical market data found for this ticker.", status.HTTP_404_NOT_FOUND)
        fields = ["Open", "High", "Low", "Close", "Volume"]
        frame = inference.normalize_ohlcv_frame(frame, ticker_val, minimum_rows=1)
        rows = [
            {
                "date": pd.Timestamp(date).date().isoformat(),
                **{k.lower(): float(row[k]) for k in fields if k in row},
            }
            for date, row in frame.iterrows()
        ]
        if not rows:
            return api_error("No complete historical OHLCV rows found.", status.HTTP_404_NOT_FOUND)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"success": True, "ticker": ticker_val.upper(), "data": rows},
        )
    except Exception:
        logger.exception("Yahoo Finance history request failed")
        return api_error("Historical market data is temporarily unavailable.", status.HTTP_502_BAD_GATEWAY)


@router.get("/predictions", include_in_schema=False)
@router.get(
    "/predictions/",
    tags=["Predictions"],
    summary="List paginated past predictions from MongoDB",
    response_model=PaginatedPredictionsResponse,
    responses={
        400: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
def predictions(
    ticker: Optional[str] = Query(default=None, description="Optional ticker filter"),
    page: str = Query(default="1", description="Page number (>= 1)"),
    page_size: str = Query(default="10", description="Items per page (1 to 100)"),
):
    if ticker and not validate_identifier(ticker):
        return api_error("Invalid ticker.", status.HTTP_400_BAD_REQUEST)

    try:
        page_int = int(page)
        size_int = int(page_size)
        if page_int < 1 or size_int < 1 or size_int > 100:
            raise ValueError
    except (TypeError, ValueError):
        return api_error(
            "page must be >= 1 and page_size must be between 1 and 100.",
            status.HTTP_400_BAD_REQUEST,
        )

    try:
        collection = db.get_predictions()
        query = {"ticker": ticker.upper()} if ticker else {}
        total = collection.count_documents(query)
        docs = [
            safe_doc(d)
            for d in collection.find(query)
            .sort("created_at", -1)
            .skip((page_int - 1) * size_int)
            .limit(size_int)
        ]
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "page": page_int,
                "page_size": size_int,
                "total": total,
                "total_pages": math.ceil(total / size_int) if size_int else 0,
                "results": docs,
            },
        )
    except Exception:
        logger.exception("Prediction history query failed")
        return api_error("Prediction history is unavailable.", status.HTTP_503_SERVICE_UNAVAILABLE)


@router.get("/predictions/{prediction_id}", include_in_schema=False)
@router.get(
    "/predictions/{prediction_id}/",
    tags=["Predictions"],
    summary="Fetch a single prediction record by MongoDB ObjectId",
    response_model=PredictionDetailResponse,
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
def prediction_detail(prediction_id: str):
    if not ObjectId.is_valid(prediction_id):
        return api_error("Prediction not found.", status.HTTP_404_NOT_FOUND)
    try:
        doc = db.get_predictions().find_one({"_id": ObjectId(prediction_id)})
        return (
            JSONResponse(
                status_code=status.HTTP_200_OK,
                content={"success": True, "prediction": safe_doc(doc)},
            )
            if doc
            else api_error("Prediction not found.", status.HTTP_404_NOT_FOUND)
        )
    except Exception:
        logger.exception("Prediction lookup failed")
        return api_error("Prediction lookup is unavailable.", status.HTTP_503_SERVICE_UNAVAILABLE)


@router.get("/compare", include_in_schema=False)
@router.get(
    "/compare/",
    tags=["Predictions"],
    summary="Compare next-session forecasts across 1 to 5 tickers",
    response_model=CompareResponse,
    responses={400: {"model": ErrorResponse}},
)
def compare(
    tickers: str = Query(default="", description="Comma-separated list of 1 to 5 tickers"),
):
    ticker_list = [x.strip() for x in tickers.split(",") if x.strip()]
    if not ticker_list or len(ticker_list) > 5 or any(not validate_identifier(x) for x in ticker_list):
        return api_error(
            "Provide between one and five valid comma-separated tickers.",
            status.HTTP_400_BAD_REQUEST,
        )

    results = []
    for t in ticker_list:
        try:
            results.append(prediction_for(t))
        except ValueError as exc:
            logger.info("Comparison prediction rejected for %s: %s", t, exc)
            results.append({"ticker": t.upper(), "success": False, "error": str(exc)})
        except Exception:
            logger.exception("Comparison prediction failed for %s", t)
            results.append({"ticker": t.upper(), "success": False, "error": "Prediction unavailable for this ticker."})
    return JSONResponse(status_code=status.HTTP_200_OK, content={"success": True, "results": results})


@router.get("/metrics", include_in_schema=False)
@router.get(
    "/metrics/",
    tags=["Model & System"],
    summary="Compute offline evaluation metrics (MAE, RMSE, MAPE, R²)",
    response_model=MetricsResponse,
    responses={503: {"model": ErrorResponse}},
)
def metrics():
    path = inference.ARTIFACTS_DIR / "test_predictions.csv"
    if not path.exists():
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"success": False, "available": False, "error": "Saved offline test predictions are unavailable."},
        )
    try:
        data = pd.read_csv(path)
        metrics_data = {}
        for field in ["Open", "High", "Low", "Close", "Volume"]:
            actual, pred = f"Actual_{field}", f"Predicted_{field}"
            if actual not in data or pred not in data:
                continue
            a, p = data[actual].astype(float), data[pred].astype(float)
            valid = a.notna() & p.notna()
            a, p = a[valid], p[valid]
            if not len(a):
                continue
            err = p - a
            mape = float((err.abs()[a != 0] / a[a != 0].abs()).mean() * 100) if (a != 0).any() else None
            ss_tot = float(((a - a.mean()) ** 2).sum())
            metrics_data[field.lower()] = {
                "mae": float(err.abs().mean()),
                "rmse": float(np.sqrt((err ** 2).mean())),
                "mape": mape,
                "r2": 1 - float((err ** 2).sum()) / ss_tot if ss_tot else None,
                "samples": int(len(a)),
            }
        if not metrics_data:
            raise ValueError("Required actual/prediction columns are missing")
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"success": True, "available": True, "source": path.name, "metrics": metrics_data},
        )
    except Exception:
        logger.exception("Saved offline metrics could not be read")
        return api_error("Saved offline test metrics could not be read.", status.HTTP_503_SERVICE_UNAVAILABLE)


@router.get("/health", include_in_schema=False)
@router.get(
    "/health/",
    tags=["Model & System"],
    summary="Check ensemble model and MongoDB readiness",
    response_model=HealthResponse,
    responses={503: {"model": HealthResponse}},
)
def health():
    try:
        models_loaded = len(inference.MODELS) == 3
    except Exception:
        models_loaded = False
    try:
        db.check_database()
        mongo = True
    except Exception:
        mongo = False
    healthy = models_loaded and mongo
    return JSONResponse(
        status_code=status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "healthy" if healthy else "degraded", "model_loaded": models_loaded, "mongodb_connected": mongo},
    )

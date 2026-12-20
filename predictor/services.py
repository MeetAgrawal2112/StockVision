from datetime import datetime, timezone

from . import db
from .inference import predict_stock


def prediction_for(identifier):
    result = predict_stock(identifier)
    doc = {
        "ticker": result["ticker"],
        "company_name": identifier if identifier != result["ticker"] else None,
        "last_historical_date": result["last_historical_date"],
        "prediction_date": result.get("prediction_date", result["estimated_next_trading_date"]),
        "predicted_open": result["predicted_open"],
        "predicted_high": result["predicted_high"],
        "predicted_low": result["predicted_low"],
        "predicted_close": result["predicted_close"],
        "predicted_volume": result["predicted_volume"],
        "sentiment_score_used": 0.0,
        "sentiment_ma5": 0.0,
        "sentiment_by_day": [],
        "articles": [],
        "news_articles": [],
        "news_article_count": 0,
        "gdelt_tone": 0,
        "gdelt_article_count": 0,
        "model_version": "lstm_ohlcv_ensemble_v1",
        "created_at": datetime.now(timezone.utc),
    }
    for field in ("sentiment_score_used", "sentiment_ma5", "sentiment_by_day", "articles", "news_articles", "news_article_count"):
        if field in result:
            doc[field] = result[field]
    inserted = db.get_predictions().insert_one(doc)
    result["prediction_date"] = doc["prediction_date"]
    result["prediction_id"] = str(inserted.inserted_id)
    result["success"] = True
    return result

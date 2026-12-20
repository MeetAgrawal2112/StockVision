from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    ticker: Optional[str] = Field(
        None,
        description="Stock ticker symbol (e.g., RELIANCE.NS, SBIN.NS)",
        examples=["RELIANCE.NS"],
    )
    company_name: Optional[str] = Field(
        None,
        description="Company name fallback resolved via Yahoo Finance search",
        examples=["Reliance Industries"],
    )
    date: Optional[str] = Field(
        None,
        description="Optional target trading date in YYYY-MM-DD format (must match next session)",
        examples=["2026-12-21"],
    )


class SentimentDayItem(BaseModel):
    date: str
    sentiment_score: float
    news: List[Dict[str, Any]] = Field(default_factory=list)


class PredictionResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    success: bool = True
    prediction_id: str
    ticker: str
    last_historical_date: str
    estimated_next_trading_date: str
    prediction_date: str
    predicted_open: float
    predicted_high: float
    predicted_low: float
    predicted_close: float
    predicted_volume: float
    sentiment_score_used: float = 0.0
    sentiment_ma5: float = 0.0
    news_article_count: int = 0
    articles: List[Dict[str, Any]] = Field(default_factory=list)
    news_articles: List[Dict[str, Any]] = Field(default_factory=list)
    sentiment_by_day: List[SentimentDayItem] = Field(default_factory=list)


class OHLCVItem(BaseModel):
    date: str
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[float] = None


class HistoryResponse(BaseModel):
    success: bool = True
    ticker: str
    data: List[OHLCVItem]


class PaginatedPredictionsResponse(BaseModel):
    success: bool = True
    page: int
    page_size: int
    total: int
    total_pages: int
    results: List[Dict[str, Any]]


class PredictionDetailResponse(BaseModel):
    success: bool = True
    prediction: Dict[str, Any]


class CompareResponse(BaseModel):
    success: bool = True
    results: List[Dict[str, Any]]


class TargetMetrics(BaseModel):
    mae: float
    rmse: float
    mape: Optional[float] = None
    r2: Optional[float] = None
    samples: int


class MetricsResponse(BaseModel):
    success: bool = True
    available: bool = True
    source: str
    metrics: Dict[str, TargetMetrics]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    mongodb_connected: bool


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    stage: Optional[str] = None

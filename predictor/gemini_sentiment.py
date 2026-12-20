"""Company-news sentiment using Gemini LLM and optional grounding."""

from datetime import date, timedelta
import json
import logging
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Resolve the project root directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

# Load the root .env regardless of the working directory used to launch the server.
load_dotenv(ENV_PATH)

DEFAULT_GEMINI_MODEL = "gemini-3-flash-preview"
FALLBACK_MODELS = ["gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.5-flash"]
REQUEST_TIMEOUT_SECONDS = 30

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent"
)


class GeminiNewsError(RuntimeError):
    """Gemini could not provide a news sentiment result."""

    def __init__(self, message, *, stage, upstream_status=None):
        super().__init__(message)
        self.stage = stage
        self.upstream_status = upstream_status



def _prompt(company_name, ticker, start_date, end_date):
    return f"""You are a professional financial news analyst and sentiment evaluator.
Analyze recent news, market developments, and sentiment for this specific company:

Company name: {company_name}
Yahoo Finance ticker: {ticker}
Required publication date range (inclusive): {start_date} through {end_date}

RULES:
1. Include news, market developments, corporate filings, earnings, or key events concerning this exact company.
2. Group events by each calendar date within the specified date range.
3. Scores must be numbers between 0.0 and 1.0:
   - 0.0 = very negative
   - 0.5 = neutral or mixed
   - 1.0 = very positive
4. If no notable event occurred for a specific date, return an empty articles array and sentiment_score 0.5.
5. Return an entry for EVERY calendar date in the requested range: {start_date} through {end_date}.
6. Article URLs must be valid web URLs (e.g. news publisher or finance portal).
7. Summaries must be concise and factual.

Return ONLY a valid JSON object matching this structure. Do not use Markdown fences or add conversational text.

{{
  "days": [
    {{
      "date": "YYYY-MM-DD",
      "sentiment_score": 0.5,
      "articles": [
        {{
          "published_date": "YYYY-MM-DD",
          "title": "Article or event headline",
          "url": "https://actual-source.com/article",
          "body": "Concise factual summary supported by the article"
        }}
      ]
    }}
  ]
}}

The dates and article publication dates must use YYYY-MM-DD format.
Every article's published_date must match the date of its corresponding daily entry.
"""



def _grounded_urls(candidate):
    """Extract source URLs returned in Gemini grounding metadata."""
    metadata = (
        candidate.get("groundingMetadata")
        or candidate.get("grounding_metadata")
        or {}
    )

    chunks = (
        metadata.get("groundingChunks")
        or metadata.get("grounding_chunks")
        or []
    )

    urls = set()

    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue

        web = chunk.get("web") or {}
        uri = web.get("uri") or web.get("url")

        if isinstance(uri, str) and uri.startswith(("https://", "http://")):
            urls.add(uri.rstrip("/"))

    return urls



def _parse_json(text):
    """Parse JSON, optionally removing Markdown code fences."""
    if not isinstance(text, str) or not text.strip():
        raise GeminiNewsError(
            "Gemini returned an empty result.",
            stage="response-parse",
        )

    cleaned = text.strip()

    # Remove an optional opening and closing Markdown code fence.
    cleaned = re.sub(
        r"\A```(?:json)?[ \t]*\r?\n?",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\r?\n?```[ \t]*\Z", "", cleaned).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Fallback if Gemini includes text before or after the JSON object.
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)

        if not match:
            raise GeminiNewsError(
                "Gemini returned an unreadable result.",
                stage="response-parse",
            )

        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise GeminiNewsError(
                "Gemini returned an unreadable result.",
                stage="response-parse",
            ) from exc




def fetch_company_sentiment(company_name, ticker, *, today=None):
    """
    Fetch five calendar days of company-news sentiment using Gemini LLM.

    Returns:
        {
            "days": [
                {
                    "date": "YYYY-MM-DD",
                    "sentiment_score": 0.5,
                    "articles": [
                        {
                            "title": "...",
                            "source_url": "...",
                            "body": "..."
                        }
                    ]
                }
            ],
            "sentiment_score": 0.5,
            "sentiment_ma5": 0.5
        }

    A score of 0.5 represents neutral sentiment when no articles
    are available for a day.
    """
    import time
    from datetime import datetime, timezone
    from email.utils import parsedate_to_datetime

    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise GeminiNewsError(
            f"GEMINI_API_KEY is missing. Checked environment and {ENV_PATH}.",
            stage="configuration",
        )

    if not isinstance(company_name, str) or not company_name.strip():
        raise ValueError("company_name must be a non-empty string.")

    if not isinstance(ticker, str) or not ticker.strip():
        raise ValueError("ticker must be a non-empty string.")

    # Sanitize inputs by stripping enclosing brackets or accidental shell quote characters
    company_name = re.sub(r"^[\[\(\"']+|[\]\)\"']+$", "", company_name.strip()).strip()
    ticker = re.sub(r"^[\[\(\"']+|[\]\)\"']+$", "", ticker.strip()).strip()

    end_date = today or date.today()
    start_date = end_date - timedelta(days=4)

    expected_dates = [
        (start_date + timedelta(days=i)).isoformat()
        for i in range(5)
    ]

    primary_model = (
        os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
        or DEFAULT_GEMINI_MODEL
    ).removeprefix("models/")

    # Ordered list of models to try in case of 503 high demand or 429 quota
    models_to_try = [primary_model]
    for m in FALLBACK_MODELS:
        if m not in models_to_try:
            models_to_try.append(m)

    prompt_text = _prompt(
        company_name,
        ticker,
        expected_dates[0],
        expected_dates[-1],
    )

    # Allow optional search grounding if explicitly enabled and quota exists.
    use_grounding = os.getenv("GEMINI_USE_GROUNDING", "false").strip().lower() in ("true", "1", "yes")

    def _build_payload(with_search):
        p = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {"temperature": 0.2},
        }
        if with_search:
            p["tools"] = [{"google_search": {}}]
        else:
            p["generationConfig"]["response_mime_type"] = "application/json"
        return p

    payload = _build_payload(use_grounding)
    response = None
    successful_model = primary_model

    for current_model in models_to_try:
        url = GEMINI_API_URL.format(model=current_model)
        logger.info(
            "Gemini sentiment started: ticker=%s model=%s date_range=%s..%s grounding=%s",
            ticker,
            current_model,
            expected_dates[0],
            expected_dates[-1],
            use_grounding,
        )

        model_succeeded = False
        max_attempts = 2

        for attempt in range(1, max_attempts + 1):
            try:
                response = requests.post(
                    url,
                    headers={
                        "x-goog-api-key": api_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
            except requests.RequestException as exc:
                logger.warning(
                    "Gemini request failed: model=%s ticker=%s attempt=%s/%s error=%s",
                    current_model,
                    ticker,
                    attempt,
                    max_attempts,
                    type(exc).__name__,
                )
                time.sleep(1)
                continue

            if response.status_code < 400:
                model_succeeded = True
                successful_model = current_model
                break

            # If search grounding failed with 429 quota or 400 unsupported tool, fall back to direct LLM immediately
            if use_grounding and response.status_code in {400, 429}:
                logger.warning(
                    "Search grounding returned HTTP %s (quota/unsupported). Falling back to direct LLM generation.",
                    response.status_code,
                )
                use_grounding = False
                payload = _build_payload(False)
                continue

            # If high demand (503) or rate limit (429), break immediately to try next fallback model
            if response.status_code in {429, 503}:
                logger.warning(
                    "Model %s returned HTTP %s. Trying fallback model if available.",
                    current_model,
                    response.status_code,
                )
                break

            time.sleep(1)

        if model_succeeded:
            break

    if response is None or response.status_code >= 400:
        raise GeminiNewsError(
            f"Gemini sentiment request failed after model retries (HTTP {response.status_code if response else 'None'}).",
            stage="upstream-http",
            upstream_status=(
                response.status_code if response is not None else None
            ),
        )

    try:
        response_data = response.json()
    except ValueError as exc:
        raise GeminiNewsError(
            "Gemini returned a non-JSON API response.",
            stage="response-parse",
        ) from exc

    candidates = response_data.get("candidates") or []

    if not candidates:
        block_reason = (
            response_data.get("promptFeedback", {}).get("blockReason")
        )
        logger.warning(
            "Gemini returned no candidates: ticker=%s block_reason=%s",
            ticker,
            block_reason,
        )
        raise GeminiNewsError(
            "Gemini returned no usable candidate.",
            stage="response-parse",
        )

    candidate = candidates[0]
    parts = (candidate.get("content") or {}).get("parts") or []

    response_text = "".join(
        part.get("text", "")
        for part in parts
        if isinstance(part, dict)
    )

    parsed = _parse_json(response_text)

    if not isinstance(parsed, dict) or not isinstance(
        parsed.get("days"), list
    ):
        raise GeminiNewsError(
            "Gemini returned an unexpected JSON structure.",
            stage="response-parse",
        )

    grounded_urls = _grounded_urls(candidate)

    # Match each expected date to its daily result.
    by_date = {}

    for item in parsed["days"]:
        if not isinstance(item, dict):
            continue

        day = item.get("date")
        if day in expected_dates:
            by_date[day] = item

    # Ensure all expected 5 dates are present (provide fallback for any missing day)
    for day in expected_dates:
        if day not in by_date:
            by_date[day] = {
                "date": day,
                "sentiment_score": 0.5,
                "articles": [],
            }

    days = []

    for day in expected_dates:
        item = by_date[day]
        articles = []
        raw_articles = item.get("articles", [])

        if isinstance(raw_articles, list):
            for article in raw_articles:
                if not isinstance(article, dict):
                    continue

                published_date = article.get("published_date") or day
                source_url = article.get("url") or article.get("source_url") or ""
                title = article.get("title") or ""
                body = article.get("body") or ""

                if not isinstance(source_url, str) or not source_url.strip():
                    source_url = f"https://finance.yahoo.com/quote/{ticker}"
                else:
                    source_url = source_url.strip()
                    if not source_url.startswith(("https://", "http://")):
                        source_url = f"https://{source_url}"

                # If grounded metadata is present, check against grounded URLs;
                # otherwise in direct LLM mode, accept valid URLs.
                if grounded_urls and source_url.rstrip("/") not in grounded_urls:
                    continue

                if not (isinstance(title, str) and title.strip()):
                    continue

                if not (isinstance(body, str) and body.strip()):
                    body = title.strip()

                articles.append(
                    {
                        "title": title.strip(),
                        "source_url": source_url,
                        "body": body.strip(),
                    }
                )

        raw_score = item.get("sentiment_score")

        try:
            score = float(raw_score)
        except (TypeError, ValueError):
            score = 0.5

        if not 0.0 <= score <= 1.0:
            score = 0.5

        # If no articles were reported for this day, default to neutral sentiment
        if not articles:
            score = 0.5

        days.append(
            {
                "date": day,
                "sentiment_score": round(score, 4),
                "articles": articles,
            }
        )

    result = {
        "days": days,
        "sentiment_score": days[-1]["sentiment_score"],
        "sentiment_ma5": round(
            sum(day["sentiment_score"] for day in days) / len(days),
            4,
        ),
    }

    logger.info(
        "Gemini sentiment completed: model=%s ticker=%s "
        "articles=%d sentiment_score=%.4f sentiment_ma5=%.4f",
        successful_model,
        ticker,
        sum(len(day["articles"]) for day in days),
        result["sentiment_score"],
        result["sentiment_ma5"],
    )

    return result


if __name__ == "__main__":
    import sys

    # Configure logging for standalone script execution
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    def _clean_arg(val, default):
        if not val:
            return default
        cleaned = re.sub(r"^[\[\(\"']+|[\]\)\"']+$", "", val.strip()).strip()
        return cleaned if cleaned else default

    raw_company = sys.argv[1] if len(sys.argv) > 1 else ""
    raw_ticker = sys.argv[2] if len(sys.argv) > 2 else ""

    company = _clean_arg(raw_company, "Reliance Industries")
    stock_ticker = _clean_arg(raw_ticker, "RELIANCE.NS")

    print("=" * 65)
    print(" Running Gemini Sentiment Analysis via LLM")
    print(f" Target Company: {company}")
    print(f" Target Ticker:  {stock_ticker}")
    print("=" * 65)

    try:
        data = fetch_company_sentiment(company, stock_ticker)
        print("\n[SUCCESS] Sentiment Analysis Generated:")
        print(f"-> Latest Day Sentiment Score : {data['sentiment_score']:.4f}")
        print(f"-> 5-Day Moving Average (MA5) : {data['sentiment_ma5']:.4f}\n")

        print("Daily Timeline:")
        for day_entry in data["days"]:
            print(f"  [{day_entry['date']}] Sentiment: {day_entry['sentiment_score']:.2f}")
            if not day_entry["articles"]:
                print("    - No major news recorded (Neutral 0.50)")
            for art in day_entry["articles"]:
                print(f"    - Title  : {art['title']}")
                print(f"      Source : {art['source_url']}")
                print(f"      Summary: {art['body']}")

        print("\n" + "=" * 65)
        print("Raw JSON Data:")
        print(json.dumps(data, indent=2))
        print("=" * 65)
    except Exception as exc:
        print(f"\n[ERROR] Sentiment analysis failed: {exc}", file=sys.stderr)
        sys.exit(1)

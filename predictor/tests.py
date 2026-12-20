import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import numpy as np
import pandas as pd

from fastapi.testclient import TestClient
from main import app

from .views import safe_doc
from . import inference
try:
    from bson import ObjectId
except ImportError:
    from .views import ObjectId


class FastAPIClient:
    def __init__(self, client=None):
        self._client = client or TestClient(app, raise_server_exceptions=False)

    def get(self, url, **kwargs):
        return self._client.get(url, **kwargs)

    def post(self, url, data=None, format=None, **kwargs):
        if format == "json" or isinstance(data, dict):
            return self._client.post(url, json=data, **kwargs)
        return self._client.post(url, data=data, **kwargs)


APIClient = FastAPIClient
SimpleTestCase = unittest.TestCase


class ApiTests(SimpleTestCase):
    def setUp(self):
        self.client = FastAPIClient()

    def test_invalid_prediction_input(self):
        response = self.client.post("/predict/", {}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_predict_route_and_service_preserve_exchange_qualified_ticker(self):
        result = {
            "ticker": "RELIANCE.NS",
            "last_historical_date": "2026-10-26",
            "estimated_next_trading_date": "2026-10-27",
            "predicted_open": 100.0,
            "predicted_high": 102.0,
            "predicted_low": 99.0,
            "predicted_close": 101.0,
            "predicted_volume": 12345.0,
        }
        with patch("predictor.services.predict_stock", return_value=result) as predict_stock, \
             patch("predictor.services.db.get_predictions") as collection:
            collection.return_value.insert_one.return_value.inserted_id = "prediction-id"
            response = self.client.post(
                "/predict/", {"ticker": "RELIANCE.NS"}, format="json"
            )
        self.assertEqual(response.status_code, 200)
        predict_stock.assert_called_once_with("RELIANCE.NS")

    def test_prediction_rejects_malformed_target_date(self):
        response = self.client.post(
            "/predict/", {"ticker": "RELIANCE.NS", "date": "2026-2-7"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_missing_prediction_id(self):
        with patch("predictor.views.db.get_predictions") as collection:
            collection.return_value.find_one.return_value = None
            response = self.client.get(f"/predictions/{ObjectId('a' * 24)}/")
        self.assertEqual(response.status_code, 404)

    def test_invalid_id_is_404(self):
        self.assertEqual(self.client.get("/predictions/nope/").status_code, 404)

    def test_pagination_validation(self):
        self.assertEqual(self.client.get("/predictions/?page=0").status_code, 400)
        self.assertEqual(self.client.get("/predictions/?page_size=101").status_code, 400)

    def test_mongo_document_is_json_safe(self):
        doc = safe_doc({"_id": ObjectId('a' * 24), "created_at": datetime(2025, 1, 1, tzinfo=timezone.utc)})
        self.assertIsInstance(doc["_id"], str)
        self.assertEqual(doc["created_at"], "2025-01-01T00:00:00+00:00")

    @patch("predictor.views.yf.download", side_effect=TimeoutError())
    def test_external_history_failure_is_gateway_error(self, _download):
        response = self.client.get("/history/?ticker=TCS.NS")
        self.assertEqual(response.status_code, 502)

    def test_ticker_specific_scaler_resolution(self):
        key, pack = inference.get_ticker_scaler("RELIANCE.NS")
        self.assertEqual(key, "RELIANCE")
        self.assertIs(pack, inference.TICKER_SCALERS["RELIANCE"])
        for ticker in ("TCS.NS", "INFY.NS", "UNSUPPORTED.NS", "RELIANCE.BO"):
            with self.subTest(ticker=ticker):
                with self.assertRaisesRegex(ValueError, "No saved ticker-specific preprocessing scaler"):
                    inference.get_ticker_scaler(ticker)

    def test_yahoo_ticker_resolution_preserves_exchange_suffixes(self):
        with patch("predictor.inference.yf.Search") as search:
            self.assertEqual(inference.resolve_yahoo_ticker("RELIANCE.NS"), "RELIANCE.NS")
            self.assertEqual(inference.resolve_yahoo_ticker("RELIANCE.BO"), "RELIANCE.BO")
        search.assert_not_called()

    def test_compare_reports_per_ticker_scaler_failures(self):
        def predict_for(identifier):
            key, _ = inference.get_ticker_scaler(identifier)
            return {"ticker": key, "success": True}

        with patch("predictor.views.prediction_for", side_effect=predict_for):
            response = self.client.get("/compare/?tickers=RELIANCE.NS,TCS.NS,INFY.NS,UNSUPPORTED.NS")
        self.assertEqual(response.status_code, 200)
        rows = response.json()["results"]
        self.assertEqual([row["success"] for row in rows], [True, False, False, False])
        self.assertIn("TCS.NS", rows[1]["error"])
        self.assertIn("INFY.NS", rows[2]["error"])
        self.assertIn("UNSUPPORTED.NS", rows[3]["error"])


class DownloadHistoryTests(SimpleTestCase):
    def make_history(self, rows=60, dates=None):
        dates = dates if dates is not None else pd.bdate_range("2025-01-01", periods=rows)
        steps = np.arange(len(dates), dtype=float)
        close = 100.0 + steps * 0.2 + 2.0 * np.sin(steps / 3.0)
        return pd.DataFrame({
            "Open": close - 0.5,
            "High": close + 1.0,
            "Low": close - 1.0,
            "Close": close,
            "Volume": np.linspace(1000.0, 2000.0, len(dates)),
        }, index=dates)

    @patch("predictor.inference.yf.download")
    def test_download_returns_sorted_deduplicated_ohlcv_and_preserves_dates(self, download):
        source = self.make_history(dates=pd.bdate_range("2025-01-01", periods=35)[::-1])
        source = pd.concat([source, source.iloc[[0]]])
        download.return_value = source

        result = inference.download_history("reliance.ns")

        self.assertEqual(list(result.columns), inference.REQUIRED_RAW_COLUMNS)
        self.assertTrue(result.index.is_monotonic_increasing)
        self.assertEqual(result.index[0], pd.Timestamp("2025-01-01"))
        self.assertEqual(result.index[-1], pd.Timestamp("2025-02-18"))
        self.assertEqual(result.index.nunique(), len(result))
        download.assert_called_once_with(
            "RELIANCE.NS", period="2y", interval="1d", auto_adjust=False,
            progress=False, threads=False, timeout=20,
        )

    @patch("predictor.inference.yf.download")
    def test_download_handles_yfinance_multiindex_columns(self, download):
        source = self.make_history()
        source.columns = pd.MultiIndex.from_product([source.columns, ["RELIANCE.NS"]])
        download.return_value = source
        result = inference.download_history("RELIANCE.NS")
        self.assertEqual(list(result.columns), inference.REQUIRED_RAW_COLUMNS)

    @patch("predictor.inference.yf.download")
    def test_download_preserves_bse_suffix(self, download):
        download.return_value = self.make_history()
        inference.download_history("RELIANCE.BO")
        self.assertEqual(download.call_args.args[0], "RELIANCE.BO")

    @patch("predictor.inference.yf.download")
    def test_download_handles_ticker_first_multiindex_columns(self, download):
        source = self.make_history()
        source.columns = pd.MultiIndex.from_product([["RELIANCE.NS"], source.columns])
        download.return_value = source
        result = inference.download_history("RELIANCE.NS")
        self.assertEqual(list(result.columns), inference.REQUIRED_RAW_COLUMNS)

    @patch("predictor.inference.yf.download")
    def test_empty_download_has_clear_provider_error(self, download):
        download.return_value = pd.DataFrame()
        with self.assertRaisesRegex(inference.StockDataError, "No historical stock data"):
            inference.download_history("TCS.NS")

    def test_invalid_ticker_is_rejected_before_provider_call(self):
        with patch("predictor.inference.yf.download") as download:
            with self.assertRaisesRegex(ValueError, "valid stock ticker"):
                inference.download_history("  ")
            with self.assertRaisesRegex(ValueError, "invalid characters"):
                inference.download_history("TCS/NEWS")
        download.assert_not_called()

    @patch("predictor.inference.yf.download")
    def test_missing_required_column_has_clear_error(self, download):
        download.return_value = self.make_history().drop(columns=["Volume"])
        with self.assertRaisesRegex(inference.StockDataError, "missing required OHLCV"):
            inference.download_history("TCS.NS")

    @patch("predictor.inference.yf.download")
    def test_missing_ohlcv_rows_are_removed_and_checked(self, download):
        source = self.make_history()
        source.iloc[2, source.columns.get_loc("Close")] = np.nan
        download.return_value = source
        result = inference.download_history("RELIANCE.NS")
        self.assertEqual(len(result), len(source) - 1)
        self.assertFalse(result[inference.REQUIRED_RAW_COLUMNS].isna().any().any())

    @patch("predictor.inference.yf.download", side_effect=TimeoutError("upstream timeout"))
    def test_provider_exception_is_logged_and_wrapped(self, _download):
        with self.assertLogs("predictor.inference", level="ERROR") as captured:
            with self.assertRaisesRegex(inference.StockDataError, "provider failed"):
                inference.download_history("RELIANCE.NS")
        self.assertTrue(any(record.exc_info for record in captured.records))

    @patch("predictor.inference.yf.download")
    def test_insufficient_history_is_rejected(self, download):
        download.return_value = self.make_history(rows=10)
        with self.assertRaisesRegex(inference.StockDataError, "at least 24"):
            inference.download_history("TCS.NS")

    @patch("predictor.inference.yf.download")
    def test_downloaded_data_feeds_current_feature_and_model_contract(self, download):
        download.return_value = self.make_history()
        history = inference.download_history("RELIANCE.NS")
        features = inference.compute_live_features(history)
        features = features.dropna(subset=inference.FEATURES)
        sequence = features[inference.FEATURES].tail(inference.WINDOW).to_numpy()[None, :, :]

        self.assertEqual(sequence.shape, (1, inference.WINDOW, len(inference.FEATURES)))
        self.assertEqual(inference.WINDOW, 5)
        self.assertEqual(len(inference.FEATURES), 20)
        self.assertTrue((features['Sentiment_Score'] == 0).all())
        self.assertTrue((features['Sentiment_MA5'] == 0).all())
        self.assertTrue(all(tuple(model.input_shape[1:]) == (5, 20) for model in inference.MODELS))
        self.assertTrue(all(tuple(model.output_shape[1:]) == (5,) for model in inference.MODELS))
        outputs = [model.predict(sequence, verbose=0) for model in inference.MODELS]
        self.assertTrue(all(output.shape == (1, 5) for output in outputs))

    def test_prediction_passes_finance_ticker_unchanged_to_history_download(self):
        mock_sentiment = {"sentiment_score": 0.5, "sentiment_ma5": 0.5, "days": []}
        with patch.object(inference, "resolve_yahoo_ticker", return_value="RELIANCE.NS"), \
             patch.object(inference, "get_ticker_scaler", return_value=("RELIANCE", object())), \
             patch("predictor.gemini_sentiment.fetch_company_sentiment", return_value=mock_sentiment) as sentiment, \
             patch("predictor.inference.yf.Ticker") as yf_ticker, \
             patch.object(inference, "download_history", side_effect=inference.StockDataError("stop after check")) as download:
            yf_ticker.return_value.info = {"longName": "Reliance Industries Limited"}
            with self.assertRaises(inference.StockDataError):
                inference.predict_stock("RELIANCE.NS")
        sentiment.assert_called_once()
        download.assert_called_once_with("RELIANCE.NS")

    def test_predict_endpoint_maps_stock_provider_errors_to_502(self):
        with patch("predictor.views.prediction_for", side_effect=inference.StockDataError("provider unavailable")):
            response = APIClient().post(
                "/predict/", {"ticker": "RELIANCE.NS"}, format="json"
            )
        self.assertEqual(response.status_code, 502)
        self.assertIn("provider unavailable", response.json()["error"])

    def test_only_database_failures_return_503(self):
        from .db import DatabaseConfigurationError
        with self.assertLogs("predictor.views", level="ERROR") as captured:
            with patch("predictor.views.prediction_for", side_effect=DatabaseConfigurationError("missing database config")):
                database_response = APIClient().post(
                    "/predict/", {"ticker": "RELIANCE.NS"}, format="json"
                )
        self.assertEqual(database_response.status_code, 503)
        self.assertTrue(any(record.exc_info for record in captured.records))

        with self.assertLogs("predictor.views", level="ERROR"):
            with patch("predictor.views.prediction_for", side_effect=RuntimeError("unexpected local failure")):
                internal_response = APIClient().post(
                    "/predict/", {"ticker": "RELIANCE.NS"}, format="json"
                )
        self.assertEqual(internal_response.status_code, 500)


if __name__ == "__main__":
    unittest.main()

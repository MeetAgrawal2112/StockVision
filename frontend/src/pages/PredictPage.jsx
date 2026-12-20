import React, { useState } from 'react';
import { Search, Loader2, Sparkles, TrendingUp, AlertCircle } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import PredictionCard from '../components/PredictionCard';
import SentimentSummary from '../components/SentimentSummary';
import NewsArticlesList from '../components/NewsArticleCard';
import ErrorAlert from '../components/ErrorAlert';
import SkeletonLoader from '../components/SkeletonLoader';
import { predictStock } from '../services/api';

const SAMPLE_TICKERS = ['TITAN.NS', 'RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'WIPRO.NS'];

export default function PredictPage() {
  const [tickerInput, setTickerInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [prediction, setPrediction] = useState(null);

  async function handlePredict(tickerToRun) {
    const symbol = (tickerToRun || tickerInput).trim().toUpperCase();
    if (!symbol) {
      setError('Please enter a valid stock ticker (e.g. TITAN.NS).');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const data = await predictStock(symbol);
      setPrediction(data);
      setTickerInput(symbol);
    } catch (err) {
      setError(err.message || 'Failed to generate prediction. Please verify the ticker symbol.');
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    handlePredict();
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Stock Prediction"
        description="Forecast the next trading day's stock prices using historical market data and news sentiment."
      />

      {/* Input Card */}
      <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="ticker"
              className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5"
            >
              Stock Ticker
            </label>
            <div className="flex flex-col sm:flex-row gap-2.5">
              <div className="relative flex-1">
                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                  <Search className="w-4 h-4" />
                </div>
                <input
                  id="ticker"
                  type="text"
                  value={tickerInput}
                  onChange={(e) => setTickerInput(e.target.value)}
                  placeholder="Enter ticker (e.g. TITAN.NS, RELIANCE.NS)"
                  className="w-full pl-9 pr-4 py-2 text-sm bg-white border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 font-mono"
                  disabled={loading}
                />
              </div>
              <button
                type="submit"
                disabled={loading || !tickerInput.trim()}
                className="inline-flex items-center justify-center gap-2 px-5 py-2 text-sm font-semibold text-white bg-slate-900 hover:bg-slate-800 disabled:bg-slate-300 rounded-md shadow-sm transition-colors cursor-pointer disabled:cursor-not-allowed"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Forecasting...</span>
                  </>
                ) : (
                  <>
                    <TrendingUp className="w-4 h-4" />
                    <span>Generate Prediction</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Sample quick-select ticker pills */}
          <div className="flex flex-wrap items-center gap-1.5 pt-1 text-xs text-slate-500">
            <span className="font-medium mr-1">Quick Select:</span>
            {SAMPLE_TICKERS.map((sym) => (
              <button
                key={sym}
                type="button"
                onClick={() => {
                  setTickerInput(sym);
                  handlePredict(sym);
                }}
                disabled={loading}
                className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-mono text-xs border border-slate-200 transition-colors cursor-pointer"
              >
                {sym}
              </button>
            ))}
          </div>
        </form>
      </div>

      {/* Error Banner */}
      {error && <ErrorAlert message={error} onRetry={() => handlePredict()} />}

      {/* Loading Skeleton */}
      {loading && (
        <div className="bg-white rounded-lg border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm text-slate-600 font-medium pb-2 border-b border-slate-100">
            <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
            <span>Fetching historical market data and calculating LLM news sentiment...</span>
          </div>
          <SkeletonLoader rows={5} />
        </div>
      )}

      {/* Prediction Output Results */}
      {!loading && prediction && (
        <div className="space-y-6">
          <PredictionCard prediction={prediction} />

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <SentimentSummary
              sentimentScore={prediction.sentiment_score_used}
              sentimentMa5={prediction.sentiment_ma5}
              sentimentByDay={prediction.sentiment_by_day}
              newsCount={prediction.news_article_count}
            />

            <NewsArticlesList
              sentimentByDay={prediction.sentiment_by_day}
              rawArticles={prediction.articles || prediction.news_articles}
            />
          </div>
        </div>
      )}

      {/* Empty Initial State Info */}
      {!loading && !prediction && !error && (
        <div className="p-8 text-center rounded-lg border border-dashed border-slate-300 bg-white text-slate-500">
          <Sparkles className="w-8 h-8 mx-auto text-slate-400 mb-2" />
          <h3 className="text-sm font-semibold text-slate-800">
            No Forecast Generated Yet
          </h3>
          <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
            Enter an Indian stock ticker (such as <code className="font-mono text-slate-700">TITAN.NS</code> or <code className="font-mono text-slate-700">RELIANCE.NS</code>) above to compute the next trading session's OHLCV and news sentiment.
          </p>
        </div>
      )}
    </div>
  );
}

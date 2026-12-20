import React, { useState } from 'react';
import { GitCompare, Loader2, ArrowRightLeft, AlertCircle } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import ErrorAlert from '../components/ErrorAlert';
import SkeletonLoader from '../components/SkeletonLoader';
import { compareStocks } from '../services/api';
import { formatCurrency, formatVolume, formatPercent, formatNumber, formatDate, getSentimentTone } from '../utils/formatters';

const PRESET_PAIRS = [
  { t1: 'TITAN.NS', t2: 'RELIANCE.NS', label: 'Titan vs Reliance' },
  { t1: 'TCS.NS', t2: 'INFY.NS', label: 'TCS vs Infosys' },
  { t1: 'WIPRO.NS', t2: 'INFY.NS', label: 'Wipro vs Infosys' },
];

export default function ComparePage() {
  const [ticker1, setTicker1] = useState('TITAN.NS');
  const [ticker2, setTicker2] = useState('RELIANCE.NS');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [comparisonResults, setComparisonResults] = useState(null);

  async function handleCompare(customT1, customT2) {
    const t1 = (customT1 || ticker1).trim().toUpperCase();
    const t2 = (customT2 || ticker2).trim().toUpperCase();

    if (!t1 || !t2) {
      setError('Please provide two valid stock tickers to compare.');
      return;
    }
    if (t1 === t2) {
      setError('Please select two distinct stock tickers for comparison.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const data = await compareStocks([t1, t2]);
      if (data && Array.isArray(data.results)) {
        setComparisonResults(data.results);
      } else {
        setError('Invalid response received from compare endpoint.');
      }
    } catch (err) {
      setError(err.message || 'Failed to compare tickers. Please try again.');
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    handleCompare();
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Compare Stock Forecasts"
        description="Evaluate and contrast next-session price projections, spreads, volume, and sentiment for two Indian equities."
      />

      {/* Input Selection Form */}
      <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="ticker1"
                className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5"
              >
                Stock Ticker 1
              </label>
              <input
                id="ticker1"
                type="text"
                value={ticker1}
                onChange={(e) => setTicker1(e.target.value)}
                placeholder="e.g. TITAN.NS"
                className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono"
                disabled={loading}
              />
            </div>

            <div>
              <label
                htmlFor="ticker2"
                className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1.5"
              >
                Stock Ticker 2
              </label>
              <input
                id="ticker2"
                type="text"
                value={ticker2}
                onChange={(e) => setTicker2(e.target.value)}
                placeholder="e.g. RELIANCE.NS"
                className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono"
                disabled={loading}
              />
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-2">
            <div className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
              <span className="font-medium">Preset Pairs:</span>
              {PRESET_PAIRS.map((pair) => (
                <button
                  key={pair.label}
                  type="button"
                  onClick={() => {
                    setTicker1(pair.t1);
                    setTicker2(pair.t2);
                    handleCompare(pair.t1, pair.t2);
                  }}
                  disabled={loading}
                  className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium border border-slate-200 transition-colors cursor-pointer text-xs"
                >
                  {pair.label}
                </button>
              ))}
            </div>

            <button
              type="submit"
              disabled={loading || !ticker1.trim() || !ticker2.trim()}
              className="inline-flex items-center justify-center gap-2 px-5 py-2 text-sm font-semibold text-white bg-slate-900 hover:bg-slate-800 disabled:bg-slate-300 rounded-md shadow-sm transition-colors cursor-pointer disabled:cursor-not-allowed"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Comparing...</span>
                </>
              ) : (
                <>
                  <GitCompare className="w-4 h-4" />
                  <span>Compare Forecasts</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {error && <ErrorAlert message={error} onRetry={() => handleCompare()} />}

      {loading && (
        <div className="bg-white rounded-lg border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm text-slate-600 font-medium pb-2 border-b border-slate-100">
            <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
            <span>Generating comparative predictions and sentiment for both stocks...</span>
          </div>
          <SkeletonLoader rows={6} />
        </div>
      )}

      {/* Comparison Results Table */}
      {!loading && comparisonResults && (
        <div className="space-y-6">
          <div className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
                Direct Metric Comparison
              </h3>
              <span className="text-xs text-slate-500">Side-by-side session forecast</span>
            </div>

            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-slate-600 font-semibold text-xs uppercase tracking-wider">
                  <tr>
                    <th scope="col" className="px-6 py-3.5 text-left">Metric</th>
                    {comparisonResults.map((r, i) => (
                      <th key={r.ticker || i} scope="col" className="px-6 py-3.5 text-right">
                        <span className="font-bold text-slate-900 text-sm">{r.ticker}</span>
                        {r.company_name && (
                          <span className="block text-[10px] text-slate-500 font-normal">
                            {r.company_name}
                          </span>
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white tabular-nums">
                  {/* Status Check if any failed */}
                  {comparisonResults.some((r) => r.success === false) && (
                    <tr className="bg-amber-50/50">
                      <td className="px-6 py-3 text-xs font-semibold text-amber-800">Status</td>
                      {comparisonResults.map((r, i) => (
                        <td key={i} className="px-6 py-3 text-right text-xs">
                          {r.success === false ? (
                            <span className="text-rose-600 font-medium">{r.error}</span>
                          ) : (
                            <span className="text-emerald-700 font-medium">Predicted</span>
                          )}
                        </td>
                      ))}
                    </tr>
                  )}

                  {/* Target Session */}
                  <tr>
                    <td className="px-6 py-3 text-slate-500 text-xs font-medium">Target Session</td>
                    {comparisonResults.map((r, i) => (
                      <td key={i} className="px-6 py-3 text-right text-slate-800 text-xs">
                        {formatDate(r.estimated_next_trading_date || r.prediction_date)}
                      </td>
                    ))}
                  </tr>

                  {/* Predicted Open */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Predicted Open</td>
                    {comparisonResults.map((r, i) => (
                      <td key={i} className="px-6 py-3 text-right font-semibold text-slate-900">
                        {formatCurrency(r.predicted_open)}
                      </td>
                    ))}
                  </tr>

                  {/* Predicted High */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Predicted High</td>
                    {comparisonResults.map((r, i) => (
                      <td key={i} className="px-6 py-3 text-right font-semibold text-emerald-800">
                        {formatCurrency(r.predicted_high)}
                      </td>
                    ))}
                  </tr>

                  {/* Predicted Low */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Predicted Low</td>
                    {comparisonResults.map((r, i) => (
                      <td key={i} className="px-6 py-3 text-right font-semibold text-rose-800">
                        {formatCurrency(r.predicted_low)}
                      </td>
                    ))}
                  </tr>

                  {/* Predicted Close */}
                  <tr className="bg-blue-50/20 font-bold">
                    <td className="px-6 py-3 text-blue-900">Predicted Close</td>
                    {comparisonResults.map((r, i) => (
                      <td key={i} className="px-6 py-3 text-right text-base text-blue-950 font-bold">
                        {formatCurrency(r.predicted_close)}
                      </td>
                    ))}
                  </tr>

                  {/* Predicted Intraday Delta */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Delta (Close - Open)</td>
                    {comparisonResults.map((r, i) => {
                      const delta =
                        r.predicted_close != null && r.predicted_open != null
                          ? r.predicted_close - r.predicted_open
                          : null;
                      const pct = delta != null && r.predicted_open ? (delta / r.predicted_open) * 100 : null;
                      const isPos = delta != null && delta >= 0;
                      return (
                        <td
                          key={i}
                          className={`px-6 py-3 text-right font-semibold ${
                            isPos ? 'text-emerald-700' : 'text-rose-700'
                          }`}
                        >
                          {delta != null ? formatCurrency(delta) : '—'}
                          {pct != null && ` (${formatPercent(pct)})`}
                        </td>
                      );
                    })}
                  </tr>

                  {/* Predicted Daily Spread */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Spread (High - Low)</td>
                    {comparisonResults.map((r, i) => {
                      const spread =
                        r.predicted_high != null && r.predicted_low != null
                          ? r.predicted_high - r.predicted_low
                          : null;
                      return (
                        <td key={i} className="px-6 py-3 text-right text-slate-800">
                          {spread != null ? formatCurrency(spread) : '—'}
                        </td>
                      );
                    })}
                  </tr>

                  {/* Predicted Volume */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Predicted Volume</td>
                    {comparisonResults.map((r, i) => (
                      <td key={i} className="px-6 py-3 text-right text-slate-800">
                        {formatVolume(r.predicted_volume)}
                      </td>
                    ))}
                  </tr>

                  {/* Sentiment Score */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Sentiment Score</td>
                    {comparisonResults.map((r, i) => {
                      const tone = getSentimentTone(r.sentiment_score_used);
                      return (
                        <td key={i} className="px-6 py-3 text-right">
                          <span
                            className={`inline-block text-xs font-semibold px-2 py-0.5 rounded border ${tone.badgeClass}`}
                          >
                            {formatNumber(r.sentiment_score_used, 4)} ({tone.label})
                          </span>
                        </td>
                      );
                    })}
                  </tr>

                  {/* Sentiment MA5 */}
                  <tr>
                    <td className="px-6 py-3 font-medium text-slate-700">Sentiment MA5</td>
                    {comparisonResults.map((r, i) => {
                      const tone = getSentimentTone(r.sentiment_ma5);
                      return (
                        <td key={i} className="px-6 py-3 text-right">
                          <span
                            className={`inline-block text-xs font-semibold px-2 py-0.5 rounded border ${tone.badgeClass}`}
                          >
                            {formatNumber(r.sentiment_ma5, 4)}
                          </span>
                        </td>
                      );
                    })}
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

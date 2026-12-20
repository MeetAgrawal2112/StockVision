import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { History, Search, ChevronLeft, ChevronRight, Eye, Calendar, ArrowRight } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import ErrorAlert from '../components/ErrorAlert';
import SkeletonLoader from '../components/SkeletonLoader';
import { getPredictions } from '../services/api';
import { formatCurrency, formatVolume, formatNumber, formatDate, formatDateTime, getSentimentTone } from '../utils/formatters';

export default function HistoryPage() {
  const navigate = useNavigate();
  const [tickerQuery, setTickerQuery] = useState('');
  const [activeFilter, setActiveFilter] = useState('');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [historyData, setHistoryData] = useState({ results: [], total: 0, total_pages: 1 });

  async function loadHistory(pageToLoad = page, tickerToFilter = activeFilter) {
    setLoading(true);
    setError(null);
    try {
      const data = await getPredictions({
        ticker: tickerToFilter,
        page: pageToLoad,
        pageSize,
      });
      setHistoryData(data);
    } catch (err) {
      setError(err.message || 'Failed to fetch historical predictions.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadHistory(page, activeFilter);
  }, [page, pageSize, activeFilter]);

  function handleFilterSubmit(e) {
    e.preventDefault();
    setPage(1);
    setActiveFilter(tickerQuery.trim().toUpperCase());
  }

  function handleClearFilter() {
    setTickerQuery('');
    setActiveFilter('');
    setPage(1);
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Prediction History"
        description="Historical stock forecasts recorded in the database, with sentiment scores and predicted OHLCV values."
      />

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-4">
        <form onSubmit={handleFilterSubmit} className="flex flex-col sm:flex-row gap-2.5 items-stretch sm:items-center justify-between">
          <div className="relative flex-1 max-w-md">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
              <Search className="w-4 h-4" />
            </div>
            <input
              type="text"
              value={tickerQuery}
              onChange={(e) => setTickerQuery(e.target.value)}
              placeholder="Filter by ticker (e.g. TITAN.NS)"
              className="w-full pl-9 pr-3 py-1.5 text-sm bg-white border border-slate-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono"
            />
          </div>

          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="px-3.5 py-1.5 text-xs font-semibold text-white bg-slate-900 hover:bg-slate-800 rounded-md shadow-sm transition-colors cursor-pointer"
            >
              Filter
            </button>
            {activeFilter && (
              <button
                type="button"
                onClick={handleClearFilter}
                className="px-3 py-1.5 text-xs font-medium text-slate-600 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 rounded-md transition-colors cursor-pointer"
              >
                Clear
              </button>
            )}

            <div className="ml-auto sm:ml-4 flex items-center gap-1.5 text-xs text-slate-500">
              <span>Rows:</span>
              <select
                value={pageSize}
                onChange={(e) => {
                  setPageSize(Number(e.target.value));
                  setPage(1);
                }}
                className="py-1 px-2 border border-slate-300 rounded bg-white text-xs font-medium text-slate-700"
              >
                <option value={5}>5</option>
                <option value={10}>10</option>
                <option value={20}>20</option>
                <option value={50}>50</option>
              </select>
            </div>
          </div>
        </form>
      </div>

      {error && <ErrorAlert message={error} onRetry={() => loadHistory(page, activeFilter)} />}

      {/* Table Section */}
      <div className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-6">
            <SkeletonLoader rows={6} />
          </div>
        ) : historyData.results.length === 0 ? (
          <div className="p-12 text-center text-slate-500">
            <History className="w-8 h-8 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-semibold text-slate-700">No Historical Records Found</p>
            <p className="text-xs text-slate-400 mt-1">
              {activeFilter
                ? `No past predictions found matching "${activeFilter}".`
                : 'No forecasts have been recorded yet. Generate one on the Predict page!'}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold text-xs uppercase tracking-wider">
                <tr>
                  <th scope="col" className="px-5 py-3">Ticker</th>
                  <th scope="col" className="px-5 py-3">Target Date</th>
                  <th scope="col" className="px-5 py-3 text-right">Predicted Close</th>
                  <th scope="col" className="px-5 py-3 text-right">Pred. Range (H - L)</th>
                  <th scope="col" className="px-5 py-3 text-right">Predicted Volume</th>
                  <th scope="col" className="px-5 py-3 text-center">Sentiment Score</th>
                  <th scope="col" className="px-5 py-3">Recorded At</th>
                  <th scope="col" className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white tabular-nums">
                {historyData.results.map((item) => {
                  const tone = getSentimentTone(item.sentiment_score_used);
                  const range =
                    item.predicted_high != null && item.predicted_low != null
                      ? item.predicted_high - item.predicted_low
                      : null;

                  return (
                    <tr
                      key={item._id}
                      onClick={() => navigate(`/history/${item._id}`)}
                      className="hover:bg-slate-50/80 transition-colors cursor-pointer group"
                    >
                      <td className="px-5 py-3.5">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900 group-hover:text-blue-600 transition-colors">
                            {item.ticker}
                          </span>
                          {item.company_name && (
                            <span className="text-[11px] px-1.5 py-0.2 rounded bg-slate-100 text-slate-600">
                              {item.company_name}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-5 py-3.5 text-slate-700 whitespace-nowrap text-xs">
                        {formatDate(item.prediction_date || item.estimated_next_trading_date)}
                      </td>
                      <td className="px-5 py-3.5 text-right font-semibold text-slate-900">
                        {formatCurrency(item.predicted_close)}
                      </td>
                      <td className="px-5 py-3.5 text-right text-xs text-slate-600">
                        {range != null ? formatCurrency(range) : '—'}
                      </td>
                      <td className="px-5 py-3.5 text-right text-xs text-slate-600">
                        {formatVolume(item.predicted_volume)}
                      </td>
                      <td className="px-5 py-3.5 text-center">
                        <span
                          className={`inline-block text-[11px] font-medium px-2 py-0.5 rounded border ${tone.badgeClass}`}
                        >
                          {formatNumber(item.sentiment_score_used, 2)} ({tone.label})
                        </span>
                      </td>
                      <td className="px-5 py-3.5 text-slate-400 text-xs whitespace-nowrap">
                        {formatDateTime(item.created_at)}
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            navigate(`/history/${item._id}`);
                          }}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 group-hover:text-blue-800"
                        >
                          <span>View</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Bar */}
        {!loading && historyData.total > 0 && (
          <div className="px-6 py-3 bg-slate-50 border-t border-slate-200 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-600">
            <div>
              Showing{' '}
              <strong className="text-slate-800">
                {(page - 1) * pageSize + 1}
              </strong>{' '}
              to{' '}
              <strong className="text-slate-800">
                {Math.min(page * pageSize, historyData.total)}
              </strong>{' '}
              of <strong className="text-slate-800">{historyData.total}</strong> forecasts
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setPage(page - 1)}
                disabled={page <= 1}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
                <span>Prev</span>
              </button>
              <span className="font-medium text-slate-700 px-1">
                Page {page} of {historyData.total_pages || 1}
              </span>
              <button
                type="button"
                onClick={() => setPage(page + 1)}
                disabled={page >= historyData.total_pages}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
              >
                <span>Next</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

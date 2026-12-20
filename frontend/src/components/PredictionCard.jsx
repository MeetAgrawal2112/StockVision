import React from 'react';
import { Calendar, ArrowUpRight, ArrowDownRight, Layers, BarChart3 } from 'lucide-react';
import { formatCurrency, formatVolume, formatPercent, formatDate } from '../utils/formatters';

export default function PredictionCard({ prediction }) {
  if (!prediction) return null;

  const {
    ticker,
    company_name,
    last_historical_date,
    estimated_next_trading_date,
    prediction_date,
    predicted_open,
    predicted_high,
    predicted_low,
    predicted_close,
    predicted_volume,
    model_version,
  } = prediction;

  const targetDate = estimated_next_trading_date || prediction_date;

  // Intraday spread calculation
  const spread = predicted_high != null && predicted_low != null ? predicted_high - predicted_low : null;
  const spreadPct = spread != null && predicted_open ? (spread / predicted_open) * 100 : null;

  // Predicted intraday delta (Close vs Open)
  const intradayDelta = predicted_close != null && predicted_open != null ? predicted_close - predicted_open : null;
  const intradayPct = intradayDelta != null && predicted_open ? (intradayDelta / predicted_open) * 100 : null;
  const isPositive = intradayDelta != null && intradayDelta >= 0;

  return (
    <div className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden">
      {/* Header Bar */}
      <div className="px-6 py-4 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 bg-slate-50/50">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded bg-slate-900 text-white flex items-center justify-center font-bold text-sm tracking-wider">
            {ticker?.slice(0, 3)}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold text-slate-900 tracking-tight">{ticker}</h2>
              {company_name && (
                <span className="text-xs px-2 py-0.5 rounded bg-slate-200 text-slate-700 font-medium">
                  {company_name}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500">
              National Stock Exchange of India (NSE)
            </p>
          </div>
        </div>

        {/* Date context */}
        <div className="flex items-center gap-3 text-xs text-slate-500">
          <div className="flex items-center gap-1.5 bg-white px-2.5 py-1 rounded border border-slate-200">
            <Calendar className="w-3.5 h-3.5 text-slate-400" />
            <span>Target Session:</span>
            <strong className="text-slate-800">{formatDate(targetDate)}</strong>
          </div>
          {last_historical_date && (
            <span className="hidden sm:inline text-slate-400">
              (from {formatDate(last_historical_date)})
            </span>
          )}
        </div>
      </div>

      {/* Main OHLCV Metrics Grid */}
      <div className="p-6">
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {/* Open */}
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-100">
            <span className="block text-xs font-medium uppercase tracking-wider text-slate-500">
              Predicted Open
            </span>
            <span className="mt-2 block text-xl font-semibold tabular-nums text-slate-900">
              {formatCurrency(predicted_open)}
            </span>
          </div>

          {/* High */}
          <div className="p-4 rounded-lg bg-emerald-50/40 border border-emerald-100/80">
            <div className="flex items-center justify-between">
              <span className="block text-xs font-medium uppercase tracking-wider text-emerald-800">
                Predicted High
              </span>
              <ArrowUpRight className="w-3.5 h-3.5 text-emerald-600" />
            </div>
            <span className="mt-2 block text-xl font-semibold tabular-nums text-emerald-950">
              {formatCurrency(predicted_high)}
            </span>
          </div>

          {/* Low */}
          <div className="p-4 rounded-lg bg-rose-50/40 border border-rose-100/80">
            <div className="flex items-center justify-between">
              <span className="block text-xs font-medium uppercase tracking-wider text-rose-800">
                Predicted Low
              </span>
              <ArrowDownRight className="w-3.5 h-3.5 text-rose-600" />
            </div>
            <span className="mt-2 block text-xl font-semibold tabular-nums text-rose-950">
              {formatCurrency(predicted_low)}
            </span>
          </div>

          {/* Close */}
          <div className="p-4 rounded-lg bg-blue-50/40 border border-blue-100">
            <span className="block text-xs font-medium uppercase tracking-wider text-blue-800">
              Predicted Close
            </span>
            <span className="mt-2 block text-xl font-semibold tabular-nums text-blue-950">
              {formatCurrency(predicted_close)}
            </span>
          </div>

          {/* Volume */}
          <div className="col-span-2 md:col-span-1 p-4 rounded-lg bg-slate-50 border border-slate-100">
            <div className="flex items-center justify-between">
              <span className="block text-xs font-medium uppercase tracking-wider text-slate-500">
                Predicted Volume
              </span>
              <BarChart3 className="w-3.5 h-3.5 text-slate-400" />
            </div>
            <span className="mt-2 block text-xl font-semibold tabular-nums text-slate-900">
              {formatVolume(predicted_volume)}
            </span>
          </div>
        </div>

        {/* Secondary Details Row */}
        <div className="mt-5 pt-4 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs text-slate-600">
          <div className="flex items-center justify-between sm:justify-start sm:gap-2">
            <span className="text-slate-500">Intraday Delta (Close - Open):</span>
            <span
              className={`font-semibold tabular-nums inline-flex items-center gap-0.5 ${
                isPositive ? 'text-emerald-700' : 'text-rose-700'
              }`}
            >
              {intradayDelta != null ? formatCurrency(intradayDelta) : '—'}
              {intradayPct != null && ` (${formatPercent(intradayPct)})`}
            </span>
          </div>

          <div className="flex items-center justify-between sm:justify-start sm:gap-2">
            <span className="text-slate-500">Predicted Range (High - Low):</span>
            <span className="font-semibold tabular-nums text-slate-800">
              {spread != null ? formatCurrency(spread) : '—'}
              {spreadPct != null && ` (${spreadPct.toFixed(2)}%)`}
            </span>
          </div>

          <div className="flex items-center justify-between sm:justify-end sm:gap-2 text-slate-400">
            <Layers className="w-3.5 h-3.5 text-slate-400" />
            <span>Architecture: {model_version || 'LSTM 3-Model Ensemble'}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

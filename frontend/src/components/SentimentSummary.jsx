import React from 'react';
import { Newspaper, Info } from 'lucide-react';
import { getSentimentTone, formatDate, formatNumber } from '../utils/formatters';

export default function SentimentSummary({
  sentimentScore = 0.5,
  sentimentMa5 = 0.5,
  sentimentByDay = [],
  newsCount = 0,
}) {
  const currentTone = getSentimentTone(sentimentScore);
  const ma5Tone = getSentimentTone(sentimentMa5);

  // Meter position: score 0 to 1 maps to 0% to 100%
  const scorePercent = Math.max(0, Math.min(100, (sentimentScore || 0.5) * 100));

  return (
    <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-4 border-b border-slate-100 gap-2">
        <div className="flex items-center gap-2">
          <Newspaper className="w-5 h-5 text-slate-700" />
          <h3 className="text-base font-semibold text-slate-900">
            News Sentiment Analysis
          </h3>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="text-slate-500">Classification:</span>
          <span
            className={`px-2 py-0.5 rounded font-medium border ${currentTone.badgeClass}`}
          >
            {currentTone.label} ({formatNumber(sentimentScore, 2)})
          </span>
        </div>
      </div>

      {/* Top metrics summary */}
      <div className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Latest day sentiment */}
        <div className="p-4 rounded-lg bg-slate-50 border border-slate-100">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              Latest Day Sentiment
            </span>
            <span
              className={`text-xs px-2 py-0.5 rounded font-medium border ${currentTone.badgeClass}`}
            >
              {currentTone.label}
            </span>
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold tabular-nums text-slate-900">
              {formatNumber(sentimentScore, 4)}
            </span>
            <span className="text-xs text-slate-400">scale 0.00 – 1.00</span>
          </div>
        </div>

        {/* 5-Day Moving Average (MA5) */}
        <div className="p-4 rounded-lg bg-slate-50 border border-slate-100">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
              5-Day Sentiment MA (MA5)
            </span>
            <span
              className={`text-xs px-2 py-0.5 rounded font-medium border ${ma5Tone.badgeClass}`}
            >
              {ma5Tone.label}
            </span>
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold tabular-nums text-slate-900">
              {formatNumber(sentimentMa5, 4)}
            </span>
            <span className="text-xs text-slate-400">weighted input to model</span>
          </div>
        </div>
      </div>

      {/* Horizontal Sentiment Spectrum Bar */}
      <div className="mt-6">
        <div className="flex justify-between text-xs text-slate-500 mb-1.5 font-medium">
          <span className="text-rose-600">0.0 (Bearish)</span>
          <span className="text-slate-500">0.5 (Neutral Baseline)</span>
          <span className="text-emerald-600">1.0 (Bullish)</span>
        </div>
        <div className="relative h-2.5 w-full bg-slate-100 rounded-full overflow-hidden border border-slate-200">
          {/* Neutral center mark */}
          <div className="absolute top-0 bottom-0 left-1/2 w-0.5 bg-slate-300 z-10" />
          {/* Gradient background track */}
          <div
            className="h-full rounded-full transition-all duration-300"
            style={{
              width: `${scorePercent}%`,
              backgroundColor:
                sentimentScore > 0.55
                  ? '#16a34a'
                  : sentimentScore < 0.45
                  ? '#dc2626'
                  : '#94a3b8',
            }}
          />
        </div>
      </div>

      {/* 5-Day Sentiment History Timeline */}
      {sentimentByDay && sentimentByDay.length > 0 && (
        <div className="mt-6 pt-5 border-t border-slate-100">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              5-Day Sentiment Breakdown
            </span>
            <span className="text-xs text-slate-400">
              {sentimentByDay.length} trading days analyzed
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
            {sentimentByDay.map((day, idx) => {
              const dayTone = getSentimentTone(day.sentiment_score);
              const hasNews = Array.isArray(day.news) && day.news.some((n) => n && n.title);
              return (
                <div
                  key={day.date || idx}
                  className="p-2.5 rounded border border-slate-100 bg-slate-50 text-center"
                >
                  <span className="block text-[11px] font-medium text-slate-500">
                    {formatDate(day.date)}
                  </span>
                  <span className="mt-1 block text-sm font-semibold tabular-nums text-slate-800">
                    {formatNumber(day.sentiment_score, 2)}
                  </span>
                  <div className="mt-1 flex items-center justify-center gap-1">
                    <span
                      className={`inline-block w-1.5 h-1.5 rounded-full ${
                        dayTone.tone === 'positive'
                          ? 'bg-emerald-500'
                          : dayTone.tone === 'negative'
                          ? 'bg-rose-500'
                          : 'bg-slate-400'
                      }`}
                    />
                    <span className="text-[10px] text-slate-500 capitalize">
                      {dayTone.tone}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Footnote */}
      <div className="mt-4 flex items-center gap-1.5 text-xs text-slate-400">
        <Info className="w-3.5 h-3.5 flex-shrink-0" />
        <span>
          Scores are generated from company-specific news via LLM sentiment analysis and fed directly to the LSTM model.
        </span>
      </div>
    </div>
  );
}

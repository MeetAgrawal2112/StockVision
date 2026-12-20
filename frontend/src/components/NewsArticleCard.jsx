import React, { useState } from 'react';
import { ExternalLink, Calendar, ChevronDown, ChevronUp, Newspaper } from 'lucide-react';
import { formatDate, getSentimentTone, formatNumber } from '../utils/formatters';

export function NewsArticleCard({ article, daySentiment }) {
  const [isExpanded, setIsExpanded] = useState(false);

  if (!article || !article.title) return null;

  const score = daySentiment ?? article.sentiment_score;
  const tone = score !== undefined ? getSentimentTone(score) : null;
  const url = article.source_url || article.url;

  let domain = 'News Source';
  if (url) {
    try {
      const parsed = new URL(url);
      domain = parsed.hostname.replace('www.', '');
    } catch {
      domain = 'External Link';
    }
  }

  const hasLongBody = article.body && article.body.length > 200;

  return (
    <div className="p-4 rounded-lg border border-slate-200 bg-white hover:border-slate-300 transition-colors shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
        <div className="flex-1">
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            {tone && (
              <span
                className={`text-[11px] font-semibold px-2 py-0.5 rounded border ${tone.badgeClass}`}
              >
                Sentiment: {formatNumber(score, 2)} ({tone.label})
              </span>
            )}
            <span className="text-xs text-slate-400 flex items-center gap-1">
              <Calendar className="w-3 h-3" />
              {formatDate(article.published_date || article.date)}
            </span>
            <span className="text-xs text-slate-400 font-medium">• {domain}</span>
          </div>

          <h4 className="text-sm font-semibold text-slate-900 leading-snug">
            {article.title}
          </h4>
        </div>

        {url && (
          <a
            href={url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-800 hover:underline flex-shrink-0 self-start mt-1"
          >
            <span>Read source</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>

      {article.body && (
        <div className="mt-2.5 text-xs text-slate-600 leading-relaxed">
          <p className={!isExpanded && hasLongBody ? 'line-clamp-2' : ''}>
            {article.body}
          </p>
          {hasLongBody && (
            <button
              type="button"
              onClick={() => setIsExpanded(!isExpanded)}
              className="mt-1 inline-flex items-center gap-0.5 text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              <span>{isExpanded ? 'Show less' : 'Read more'}</span>
              {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export default function NewsArticlesList({ sentimentByDay = [], rawArticles = [] }) {
  // Extract strictly non-neutral articles (score != 0.5) with valid titles
  const nonNeutralArticles = [];

  if (Array.isArray(sentimentByDay) && sentimentByDay.length > 0) {
    sentimentByDay.forEach((day) => {
      // Only include articles if the day's sentiment score is non-neutral (score != 0.5)
      const dayScore = Number(day.sentiment_score);
      const isNonNeutral = !isNaN(dayScore) && Math.abs(dayScore - 0.5) > 0.001;

      if (isNonNeutral && Array.isArray(day.news)) {
        day.news.forEach((art) => {
          if (art && art.title && art.title.trim()) {
            nonNeutralArticles.push({
              ...art,
              date: day.date,
              daySentiment: dayScore,
            });
          }
        });
      }
    });
  } else if (Array.isArray(rawArticles) && rawArticles.length > 0) {
    rawArticles.forEach((art) => {
      const artScore = Number(art.sentiment_score);
      const isNonNeutral = !isNaN(artScore) && Math.abs(artScore - 0.5) > 0.001;
      if (isNonNeutral && art && art.title && art.title.trim()) {
        nonNeutralArticles.push(art);
      }
    });
  }

  return (
    <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6">
      <div className="flex items-center justify-between pb-4 border-b border-slate-100 mb-4">
        <div className="flex items-center gap-2">
          <Newspaper className="w-5 h-5 text-slate-700" />
          <h3 className="text-base font-semibold text-slate-900">
            Relevant Non-Neutral News
          </h3>
        </div>
        <span className="text-xs text-slate-500 font-medium">
          {nonNeutralArticles.length} {nonNeutralArticles.length === 1 ? 'article' : 'articles'} with score ≠ 0.50
        </span>
      </div>

      {nonNeutralArticles.length === 0 ? (
        <div className="py-8 text-center rounded-lg bg-slate-50 border border-slate-100 text-slate-500">
          <Newspaper className="w-8 h-8 mx-auto text-slate-300 mb-2" />
          <p className="text-sm font-medium text-slate-700">No Non-Neutral News Articles</p>
          <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
            All news observed during the 5-day evaluation window evaluated to the neutral baseline (0.50) or had no actionable market sentiment.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {nonNeutralArticles.map((article, idx) => (
            <NewsArticleCard
              key={idx}
              article={article}
              daySentiment={article.daySentiment}
            />
          ))}
        </div>
      )}
    </div>
  );
}

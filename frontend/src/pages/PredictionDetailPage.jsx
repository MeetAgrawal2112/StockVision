import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, Clock, Database, Layers } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import PredictionCard from '../components/PredictionCard';
import SentimentSummary from '../components/SentimentSummary';
import NewsArticlesList from '../components/NewsArticleCard';
import ErrorAlert from '../components/ErrorAlert';
import SkeletonLoader from '../components/SkeletonLoader';
import { getPredictionDetail } from '../services/api';
import { formatDateTime } from '../utils/formatters';

export default function PredictionDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [prediction, setPrediction] = useState(null);

  useEffect(() => {
    async function fetchDetail() {
      if (!id) return;
      setLoading(true);
      setError(null);
      try {
        const response = await getPredictionDetail(id);
        if (response && response.prediction) {
          setPrediction(response.prediction);
        } else {
          setError('Prediction record not found.');
        }
      } catch (err) {
        setError(err.message || 'Failed to retrieve prediction detail.');
      } finally {
        setLoading(false);
      }
    }

    fetchDetail();
  }, [id]);

  return (
    <div className="space-y-6">
      {/* Back button */}
      <div>
        <Link
          to="/history"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Prediction History</span>
        </Link>
      </div>

      <PageHeader
        title={prediction ? `${prediction.ticker} Forecast Detail` : 'Forecast Detail'}
        description={`Record ID: ${id}`}
        action={
          prediction?.created_at && (
            <div className="flex items-center gap-1.5 text-xs text-slate-500 bg-white px-3 py-1.5 rounded border border-slate-200">
              <Clock className="w-3.5 h-3.5 text-slate-400" />
              <span>Saved on {formatDateTime(prediction.created_at)}</span>
            </div>
          )
        }
      />

      {error && (
        <ErrorAlert
          message={error}
          onRetry={() => navigate('/history')}
        />
      )}

      {loading && (
        <div className="bg-white rounded-lg border border-slate-200 p-6 shadow-sm space-y-4">
          <SkeletonLoader rows={6} />
        </div>
      )}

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
    </div>
  );
}

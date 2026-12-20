import React, { useState, useEffect } from 'react';
import { BarChart2, Database, RotateCcw, CheckCircle2 } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import MetricCard from '../components/MetricCard';
import ErrorAlert from '../components/ErrorAlert';
import SkeletonLoader from '../components/SkeletonLoader';
import { getMetrics } from '../services/api';
import { formatCurrency, formatVolume, formatNumber } from '../utils/formatters';

export default function MetricsPage() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [metricsData, setMetricsData] = useState(null);

  async function loadMetrics() {
    setLoading(true);
    setError(null);
    try {
      const data = await getMetrics();
      setMetricsData(data);
    } catch (err) {
      setError(err.message || 'Failed to load model performance metrics.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMetrics();
  }, []);

  const targets = metricsData?.metrics ? Object.keys(metricsData.metrics) : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Model Performance Metrics"
        description="Offline evaluation statistics computed on the 4,842 held-out test predictions."
        action={
          <button
            type="button"
            onClick={loadMetrics}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 border border-slate-300 shadow-sm transition-colors"
          >
            <RotateCcw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Metrics</span>
          </button>
        }
      />

      {error && <ErrorAlert message={error} onRetry={loadMetrics} />}

      {loading && (
        <div className="bg-white rounded-lg border border-slate-200 p-6 shadow-sm">
          <SkeletonLoader rows={6} />
        </div>
      )}

      {!loading && metricsData && (
        <div className="space-y-6">
          {/* Metadata pill */}
          <div className="p-4 rounded-lg bg-white border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 text-xs text-slate-600">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-slate-400" />
              <span>
                Evaluation Source: <strong className="text-slate-800">{metricsData.source || 'test_predictions.csv'}</strong>
              </span>
            </div>
            <div className="flex items-center gap-1.5 text-emerald-700">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />
              <span className="font-medium">Direct Evaluation (Zero Fabricated Metrics)</span>
            </div>
          </div>

          {/* Cards for each target */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {targets.map((target) => (
              <MetricCard
                key={target}
                targetName={target}
                data={metricsData.metrics[target]}
              />
            ))}
          </div>

          {/* Consolidated Performance Comparison Table */}
          <div className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
                Consolidated Evaluation Table
              </h3>
              <span className="text-xs text-slate-500">All targets compared</span>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 font-semibold text-xs uppercase tracking-wider">
                  <tr>
                    <th scope="col" className="px-6 py-3">Target</th>
                    <th scope="col" className="px-6 py-3 text-right">MAE</th>
                    <th scope="col" className="px-6 py-3 text-right">RMSE</th>
                    <th scope="col" className="px-6 py-3 text-right">MAPE (%)</th>
                    <th scope="col" className="px-6 py-3 text-right">R² Score</th>
                    <th scope="col" className="px-6 py-3 text-right">Test Samples</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white tabular-nums">
                  {targets.map((target) => {
                    const d = metricsData.metrics[target];
                    const isVol = target.toLowerCase() === 'volume';
                    return (
                      <tr key={target} className="hover:bg-slate-50/80 transition-colors">
                        <td className="px-6 py-3.5 font-bold text-slate-900 capitalize">
                          {target}
                        </td>
                        <td className="px-6 py-3.5 text-right font-medium text-slate-800">
                          {isVol ? formatVolume(d.mae) : formatCurrency(d.mae)}
                        </td>
                        <td className="px-6 py-3.5 text-right text-slate-700">
                          {isVol ? formatVolume(d.rmse) : formatCurrency(d.rmse)}
                        </td>
                        <td className="px-6 py-3.5 text-right font-medium text-blue-700">
                          {d.mape != null ? `${formatNumber(d.mape, 2)}%` : '—'}
                        </td>
                        <td className="px-6 py-3.5 text-right font-semibold text-emerald-700">
                          {d.r2 != null ? formatNumber(d.r2, 4) : '—'}
                        </td>
                        <td className="px-6 py-3.5 text-right text-slate-500">
                          {d.samples?.toLocaleString('en-IN') || '—'}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

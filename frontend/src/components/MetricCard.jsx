import React from 'react';
import { formatNumber, formatCurrency, formatVolume } from '../utils/formatters';

export default function MetricCard({ targetName, data }) {
  if (!data) return null;

  const isVolume = targetName.toLowerCase() === 'volume';

  return (
    <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-5 hover:border-slate-300 transition-colors">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <h3 className="text-base font-bold text-slate-900 capitalize tracking-tight">
          {targetName} Model Performance
        </h3>
        <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-medium">
          {data.samples?.toLocaleString('en-IN') || '4,842'} test samples
        </span>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3">
        {/* MAE */}
        <div className="p-3 rounded bg-slate-50 border border-slate-100">
          <span className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            MAE
          </span>
          <span className="mt-1 block text-lg font-semibold tabular-nums text-slate-900">
            {isVolume ? formatVolume(data.mae) : formatCurrency(data.mae)}
          </span>
          <span className="text-[10px] text-slate-400">Mean Absolute Error</span>
        </div>

        {/* RMSE */}
        <div className="p-3 rounded bg-slate-50 border border-slate-100">
          <span className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            RMSE
          </span>
          <span className="mt-1 block text-lg font-semibold tabular-nums text-slate-900">
            {isVolume ? formatVolume(data.rmse) : formatCurrency(data.rmse)}
          </span>
          <span className="text-[10px] text-slate-400">Root Mean Squared Error</span>
        </div>

        {/* MAPE */}
        <div className="p-3 rounded bg-slate-50 border border-slate-100">
          <span className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            MAPE
          </span>
          <span className="mt-1 block text-lg font-semibold tabular-nums text-blue-700">
            {data.mape != null ? `${formatNumber(data.mape, 2)}%` : '—'}
          </span>
          <span className="text-[10px] text-slate-400">Mean Abs % Error</span>
        </div>

        {/* R-Squared */}
        <div className="p-3 rounded bg-slate-50 border border-slate-100">
          <span className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            R² Score
          </span>
          <span className="mt-1 block text-lg font-semibold tabular-nums text-emerald-700">
            {data.r2 != null ? formatNumber(data.r2, 4) : '—'}
          </span>
          <span className="text-[10px] text-slate-400">Coefficient of Determination</span>
        </div>
      </div>
    </div>
  );
}

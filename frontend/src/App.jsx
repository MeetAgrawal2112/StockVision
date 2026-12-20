import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import PredictPage from './pages/PredictPage';
import MetricsPage from './pages/MetricsPage';
import HistoryPage from './pages/HistoryPage';
import PredictionDetailPage from './pages/PredictionDetailPage';
import ComparePage from './pages/ComparePage';

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-50 flex flex-col font-sans text-slate-800">
        <Navbar />

        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <Routes>
            <Route path="/" element={<Navigate to="/predict" replace />} />
            <Route path="/predict" element={<PredictPage />} />
            <Route path="/metrics" element={<MetricsPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/history/:id" element={<PredictionDetailPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="*" element={<Navigate to="/predict" replace />} />
          </Routes>
        </main>

        <footer className="border-t border-slate-200 bg-white py-6 text-xs text-slate-500">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-center sm:text-left">
            <p>
              Stock Forecast — Multimodal Next-Session Equity Analytics
            </p>
            <p className="text-slate-400">
              LSTM 3-Model Ensemble with Gemini News Sentiment • NSE India
            </p>
          </div>
        </footer>
      </div>
    </BrowserRouter>
  );
}

import React, { useState, useEffect } from 'react';
import { checkHealth } from '../services/api';

export default function BackendStatus() {
  const [status, setStatus] = useState('checking'); // 'healthy' | 'degraded' | 'offline' | 'checking'
  const [details, setDetails] = useState(null);

  useEffect(() => {
    let mounted = true;

    async function verify() {
      try {
        const data = await checkHealth();
        if (mounted) {
          if (data.status === 'healthy') {
            setStatus('healthy');
          } else {
            setStatus('degraded');
          }
          setDetails(data);
        }
      } catch {
        if (mounted) {
          setStatus('offline');
          setDetails(null);
        }
      }
    }

    verify();
    const interval = setInterval(verify, 30000); // 30s background check
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  let dotColor = 'bg-slate-400';
  let label = 'Checking API';
  let tooltip = 'Verifying backend service connection...';

  if (status === 'healthy') {
    dotColor = 'bg-emerald-500';
    label = 'API Connected';
    tooltip = 'Backend services healthy: LSTM Ensemble Loaded, MongoDB Connected';
  } else if (status === 'degraded') {
    dotColor = 'bg-amber-500';
    label = 'API Degraded';
    tooltip = `Backend running with partial services (Models: ${details?.model_loaded ? 'Ready' : 'Missing'}, DB: ${details?.mongodb_connected ? 'Connected' : 'Disconnected'})`;
  } else if (status === 'offline') {
    dotColor = 'bg-rose-500';
    label = 'API Offline';
    tooltip = 'Unable to connect to backend service at http://localhost:8000';
  }

  return (
    <div
      className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full text-xs font-medium border border-slate-200 bg-white text-slate-600 shadow-sm transition-colors cursor-help"
      title={tooltip}
    >
      <span className={`w-2 h-2 rounded-full ${dotColor} transition-colors`} />
      <span>{label}</span>
    </div>
  );
}

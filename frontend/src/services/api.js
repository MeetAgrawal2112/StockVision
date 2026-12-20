/**
 * Centralized API service layer for StockVision backend.
 * Uses VITE_API_BASE_URL (defaults to empty string to leverage Vite proxy, or http://localhost:8000).
 */

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const defaultHeaders = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  };

  try {
    const response = await fetch(url, {
      ...options,
      headers: {
        ...defaultHeaders,
        ...options.headers,
      },
    });

    const isJson = response.headers.get('content-type')?.includes('application/json');
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const errorMsg =
        (typeof data === 'object' && (data.error || data.detail || data.message)) ||
        `Request failed with status ${response.status}`;
      const error = new Error(errorMsg);
      error.status = response.status;
      error.data = data;
      throw error;
    }

    return data;
  } catch (err) {
    if (err.name === 'TypeError' && err.message.includes('Failed to fetch')) {
      const connectionErr = new Error(
        'Unable to connect to the backend server. Please verify the backend is running at ' +
          (API_BASE_URL || 'http://localhost:8000')
      );
      connectionErr.status = 0;
      throw connectionErr;
    }
    throw err;
  }
}

/**
 * Predict next trading day's OHLCV for a ticker or company.
 */
export async function predictStock(ticker, date = null) {
  const payload = { ticker: ticker.trim() };
  if (date) {
    payload.date = date;
  }
  return request('/predict/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * Fetch model evaluation metrics from offline test set.
 */
export async function getMetrics() {
  return request('/metrics/', {
    method: 'GET',
  });
}

/**
 * Fetch paginated historical predictions from MongoDB.
 */
export async function getPredictions({ ticker = '', page = 1, pageSize = 10 } = {}) {
  const params = new URLSearchParams();
  params.append('page', page);
  params.append('page_size', pageSize);
  if (ticker && ticker.trim()) {
    params.append('ticker', ticker.trim());
  }
  return request(`/predictions/?${params.toString()}`, {
    method: 'GET',
  });
}

/**
 * Fetch detail of a single past prediction by MongoDB ObjectId.
 */
export async function getPredictionDetail(predictionId) {
  return request(`/predictions/${encodeURIComponent(predictionId)}/`, {
    method: 'GET',
  });
}

/**
 * Compare predictions for multiple stock tickers (1-5 tickers).
 */
export async function compareStocks(tickers) {
  const tickerList = Array.isArray(tickers) ? tickers : [tickers];
  const query = tickerList.map((t) => t.trim()).filter(Boolean).join(',');
  return request(`/compare/?tickers=${encodeURIComponent(query)}`, {
    method: 'GET',
  });
}

/**
 * Fetch market OHLCV history from Yahoo Finance for reference.
 */
export async function getMarketHistory(ticker, days = 30) {
  return request(`/history/?ticker=${encodeURIComponent(ticker.trim())}&days=${days}`, {
    method: 'GET',
  });
}

/**
 * Check backend service health status.
 */
export async function checkHealth() {
  return request('/health/', {
    method: 'GET',
  });
}

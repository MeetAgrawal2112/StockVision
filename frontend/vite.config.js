import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Backend API proxy handler
// IMPORTANT: SPA page navigation sends 'Accept: text/html'.
// We must bypass proxying for HTML requests so Vite serves index.html (React Router).
// We only proxy API requests (JSON / XHR / fetch).
const apiProxyConfig = {
  target: 'http://localhost:8000',
  changeOrigin: true,
  secure: false,
  bypass: (req) => {
    const accept = req.headers.accept || '';
    if (accept.includes('text/html')) {
      return '/index.html';
    }
  },
};

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/predict': apiProxyConfig,
      '/history': apiProxyConfig,
      '/predictions': apiProxyConfig,
      '/compare': apiProxyConfig,
      '/metrics': apiProxyConfig,
      '/health': apiProxyConfig,
    },
  },
});

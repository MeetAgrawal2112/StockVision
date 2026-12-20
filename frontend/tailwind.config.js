/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        finance: {
          slate: '#0f172a',
          muted: '#64748b',
          border: '#e2e8f0',
          bg: '#f8fafc',
          accent: '#2563eb',
          accentHover: '#1d4ed8',
          positive: '#16a34a',
          positiveBg: '#f0fdf4',
          positiveBorder: '#bbf7d0',
          negative: '#dc2626',
          negativeBg: '#fef2f2',
          negativeBorder: '#fecaca',
          neutral: '#6b7280',
          neutralBg: '#f9fafb',
          neutralBorder: '#e5e7eb',
        }
      },
      fontFamily: {
        sans: [
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          'sans-serif'
        ],
        mono: [
          'ui-monospace',
          'SFMono-Regular',
          'Menlo',
          'Monaco',
          'Consolas',
          'monospace'
        ]
      }
    },
  },
  plugins: [],
}

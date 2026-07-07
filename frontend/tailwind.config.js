/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        accent: '#00B4D8',
        'accent-deep': '#0096C7',
        success: '#22c55e',
        danger: '#ef4444',
        warning: '#f59e0b',
        ink: '#0E1117',
        'ink-soft': '#161B22',
      },
      boxShadow: {
        soft: '0 2px 8px rgba(0,0,0,0.12), 0 0 1px rgba(0,0,0,0.08)',
        lift: '0 10px 30px rgba(0,0,0,0.15), 0 1px 3px rgba(0,0,0,0.1)',
      },
      borderRadius: { premium: '12px' },
    },
  },
  plugins: [],
}

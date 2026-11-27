/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['DM Sans', 'system-ui', 'sans-serif'],
        mono: ['DM Mono', 'monospace'],
      },
      colors: {
        // Light theme
        oat: '#F9F7F4',
        navy: '#0B2026',
        lava: '#FF3621',
        // Chart palette
        green: '#00A972',
        amber: '#FFAB00',
        'light-blue': '#8BCAE7',
        'chart-1': '#FF3621',
        'chart-2': '#00A972',
        'chart-3': '#FFAB00',
        'chart-4': '#8BCAE7',
        'chart-5': '#AB4057',
        'chart-6': '#919191',
      },
      backgroundColor: {
        light: 'var(--bg-light)',
        dark: 'var(--bg-dark)',
        'light-surface': 'var(--surface-light)',
        'dark-surface': 'var(--surface-dark)',
      },
      textColor: {
        'light-text': 'var(--text-light)',
        'dark-text': 'var(--text-dark)',
      },
      borderColor: {
        'light-border': 'var(--border-light)',
        'dark-border': 'var(--border-dark)',
      },
    },
  },
  plugins: [],
};

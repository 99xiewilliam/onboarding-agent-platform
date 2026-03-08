import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}', './lib/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: 'var(--ink)',
        shell: 'var(--shell)',
        panel: 'var(--panel)',
        accent: 'var(--accent)',
        soft: 'var(--soft)'
      }
    }
  },
  plugins: []
};

export default config;

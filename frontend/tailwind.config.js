/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Base colors
        background: '#09090b',
        foreground: '#fafafa',
        card: '#18181b',
        'card-hover': '#27272a',
        border: '#27272a',
        input: '#27272a',
        ring: '#fafafa',
        
        // Semantic colors
        primary: '#fafafa',
        'primary-foreground': '#09090b',
        secondary: '#27272a',
        'secondary-foreground': '#fafafa',
        accent: '#3f3f46',
        'accent-foreground': '#fafafa',
        
        // Status colors
        success: '#22c55e',
        warning: '#eab308',
        error: '#ef4444',
        info: '#3b82f6',
        
        // Agent colors
        planner: '#8b5cf6',
        research: '#3b82f6',
        coding: '#22c55e',
        explainer: '#f59e0b',
      },
      borderRadius: {
        'xl': '1rem',
        '2xl': '1.5rem',
      },
      animation: {
        'pulse-slow': 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'shimmer': 'shimmer 2s infinite',
      },
      keyframes: {
        shimmer: {
          '0%': { backgroundPosition: '-1000px 0' },
          '100%': { backgroundPosition: '1000px 0' },
        }
      }
    },
  },
  plugins: [],
}
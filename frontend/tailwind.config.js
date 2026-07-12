/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ["'Space Grotesk'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
        sans: ["'Inter'", "system-ui", "sans-serif"],
      },
      colors: {
        ink: {
          950: "#0b0f14",
          900: "#10151c",
          800: "#161d27",
          700: "#1f2733",
          600: "#2b3542",
          500: "#414e5e",
          400: "#5c6b7d",
          300: "#8794a3",
          200: "#b7c0cb",
          100: "#dde2e8",
        },
        signal: {
          pending: "#5c6b7d",
          queued: "#7c9cf0",
          running: "#f0b429",
          success: "#3fb984",
          failed: "#f0555f",
          paused: "#8794a3",
          cancelled: "#5c6b7d",
        },
        amber: {
          400: "#f0b429",
          500: "#d99b1a",
        },
        pulse: "#3fb984",
      },
      boxShadow: {
        panel: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.5)",
      },
      animation: {
        "pulse-dot": "pulse-dot 2s ease-in-out infinite",
      },
      keyframes: {
        "pulse-dot": {
          "0%, 100%": { opacity: 1, transform: "scale(1)" },
          "50%": { opacity: 0.4, transform: "scale(0.85)" },
        },
      },
    },
  },
  plugins: [],
};

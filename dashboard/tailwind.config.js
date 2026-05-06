/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        cbre: {
          green:        "#003F2D",
          accent:       "#17E88F",
          "green-light": "#1A5C45",
          "green-muted": "#0D1F17",
        },
        risk: {
          critical: "#FF5252",
          high:     "#FF9800",
          medium:   "#FFC107",
          low:      "#4CAF50",
        },
        // Dark surface tokens
        surface:          "#0A1410",
        "surface-card":   "#112019",
        "surface-elevated":"#162B1E",
        "border-subtle":  "#1E3028",
        "border-active":  "#17E88F",
        "text-primary":   "#E8F0EB",
        "text-secondary": "#7B9E88",
        "text-dim":       "#3D6B52",
      },
      fontFamily: {
        display: ["Financier Display", "Georgia", "serif"],
        sans:    ["Calibre", "Inter", "Helvetica Neue", "sans-serif"],
      },
      keyframes: {
        "ai-scan": {
          "0%":   { backgroundPosition: "200% center" },
          "100%": { backgroundPosition: "-200% center" },
        },
        "pulse-ring": {
          "0%, 100%": { boxShadow: "0 0 0 0 rgba(23,232,143,0.4)" },
          "50%":      { boxShadow: "0 0 0 8px rgba(23,232,143,0)" },
        },
      },
      animation: {
        "ai-scan":    "ai-scan 2s linear infinite",
        "pulse-ring": "pulse-ring 2s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

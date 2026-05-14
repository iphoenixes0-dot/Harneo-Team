import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        green: {
          DEFAULT: "#00ff41",
          dim: "#00cc34",
          glow: "rgba(0,255,65,0.18)",
        },
        cyan: {
          DEFAULT: "#00d4ff",
          dim: "#00a8cc",
          glow: "rgba(0,212,255,0.18)",
        },
        panel: "#060e08",
        "panel-2": "#091208",
        surface: "#020804",
        border: "rgba(0,255,65,0.15)",
        "border-bright": "rgba(0,255,65,0.4)",
        muted: "#4a7a52",
        danger: "#ff3a3a",
        warning: "#ffaa00",
      },
      fontFamily: {
        mono: ["var(--font-mono)", "monospace"],
        display: ["var(--font-display)", "sans-serif"],
      },
      boxShadow: {
        green: "0 0 15px rgba(0,255,65,0.4)",
        cyan: "0 0 15px rgba(0,212,255,0.4)",
        panel: "0 0 20px rgba(0,255,65,0.07)",
      },
      animation: {
        "pulse-dot": "pulse-dot 1.5s ease-in-out infinite",
        "status-pulse": "status-pulse 2s ease infinite",
        "scan-move": "scan-move 4s linear infinite",
        "feed-slide": "feed-slide 0.4s ease forwards",
        glitch: "glitch 8s ease infinite",
      },
      keyframes: {
        "pulse-dot": {
          "0%,100%": { opacity: "1", transform: "scale(1)" },
          "50%": { opacity: "0.5", transform: "scale(0.7)" },
        },
        "status-pulse": {
          "0%,100%": { boxShadow: "0 0 0 rgba(0,255,65,0.3)" },
          "50%": { boxShadow: "0 0 8px rgba(0,255,65,0.3)" },
        },
        "scan-move": {
          "0%": { top: "0", opacity: "0" },
          "5%": { opacity: "1" },
          "95%": { opacity: "1" },
          "100%": { top: "100%", opacity: "0" },
        },
        "feed-slide": {
          from: { opacity: "0", transform: "translateX(-8px)" },
          to: { opacity: "1", transform: "translateX(0)" },
        },
        glitch: {
          "0%,100%": { textShadow: "0 0 20px #00ff41, 0 0 40px rgba(0,255,65,0.3)" },
          "3%": { textShadow: "-2px 0 #00d4ff, 2px 0 #ff3a3a, 0 0 20px #00ff41" },
          "6%": { textShadow: "0 0 20px #00ff41, 0 0 40px rgba(0,255,65,0.3)" },
          "96%": { textShadow: "2px 0 #00d4ff, -2px 0 #ff3a3a, 0 0 20px #00ff41" },
        },
      },
    },
  },
  plugins: [],
};

export default config;

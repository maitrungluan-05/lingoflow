import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./index.html",
    "./src/**/*.{ts,tsx,js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        // LingoFlow Design System Colors
        // Primary — vibrant indigo-violet gradient range
        primary: {
          50:  "hsl(250, 100%, 97%)",
          100: "hsl(250, 100%, 93%)",
          200: "hsl(252, 96%, 87%)",
          300: "hsl(254, 93%, 79%)",
          400: "hsl(255, 91%, 70%)",
          500: "hsl(256, 85%, 60%)",   // Main brand color
          600: "hsl(257, 82%, 51%)",
          700: "hsl(258, 79%, 43%)",
          800: "hsl(259, 76%, 36%)",
          900: "hsl(260, 73%, 29%)",
          950: "hsl(261, 70%, 18%)",
        },
        // Accent — warm amber for XP, achievements
        accent: {
          50:  "hsl(48, 100%, 96%)",
          400: "hsl(45, 93%, 58%)",
          500: "hsl(43, 96%, 52%)",
          600: "hsl(40, 96%, 45%)",
        },
        // Surface colors for dark mode
        surface: {
          900: "hsl(222, 47%, 8%)",    // Darkest background
          800: "hsl(222, 40%, 12%)",   // Card background
          700: "hsl(222, 35%, 16%)",   // Elevated elements
          600: "hsl(222, 30%, 22%)",   // Borders
        },
        // Success, warning, error (semantic)
        success: "hsl(142, 76%, 36%)",
        warning: "hsl(43, 96%, 52%)",
        error:   "hsl(0, 72%, 51%)",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      borderRadius: {
        "xl": "0.75rem",
        "2xl": "1rem",
        "3xl": "1.5rem",
      },
      boxShadow: {
        "glow-primary": "0 0 24px hsl(256, 85%, 60%, 0.35)",
        "glow-accent":  "0 0 24px hsl(43, 96%, 52%, 0.35)",
        "card":         "0 4px 24px rgba(0, 0, 0, 0.3)",
        "card-hover":   "0 8px 40px rgba(0, 0, 0, 0.4)",
      },
      animation: {
        "fade-in":      "fadeIn 0.3s ease-out",
        "slide-up":     "slideUp 0.3s ease-out",
        "pulse-slow":   "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "waveform":     "waveform 1.2s ease-in-out infinite",
        "typing":       "typing 1.5s steps(3, end) infinite",
      },
      keyframes: {
        fadeIn: {
          "0%":   { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%":   { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        waveform: {
          "0%, 100%": { transform: "scaleY(0.3)" },
          "50%":      { transform: "scaleY(1.0)" },
        },
        typing: {
          "0%":   { content: "''" },
          "33%":  { content: "'.'" },
          "66%":  { content: "'..'" },
          "100%": { content: "'...'" },
        },
      },
    },
  },
  plugins: [],
};

export default config;

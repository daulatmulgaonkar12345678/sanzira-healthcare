/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "var(--ink)",
        "ink-soft": "var(--ink-soft)",
        line: "var(--line)",
        paper: "var(--paper)",
        "paper-2": "var(--paper-2)",
        accent: "var(--accent)",
        "accent-deep": "var(--accent-deep)",
        "accent-tint": "var(--accent-tint)",
        danger: "var(--danger)",
        warn: "var(--warn)",
      },
      fontFamily: {
        display: ["var(--font-display)", "Archivo Narrow", "Arial Narrow", "system-ui", "sans-serif"],
        sans: ["var(--font-body)", "Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
      },
      maxWidth: {
        container: "1200px",
        prose: "68ch",
      },
      borderRadius: {
        none: "0px",
        sm: "2px",
        DEFAULT: "2px",
        md: "2px",
        lg: "2px",
      },
      boxShadow: {
        sticky: "0 1px 0 0 var(--line)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "fade-up": "fade-up .4s ease-out both",
      },
    },
  },
  plugins: [],
};

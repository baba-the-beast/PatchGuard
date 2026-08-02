export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#07090d",
        surface: "#0b1017",
        surface2: "#0f151f",
        surface3: "#141b26",
        border: "#1c2734",
        borderStrong: "#2a3a4d",
        ink: "#e6edf3",
        inkDim: "#8ea0b8",
        inkFaint: "#54637a",
        accent: "#7dd3fc",
        accentDim: "#2a4a5c",
        highlight: "#f97316",
        success: "#34d399",
        critical: "#f5455c",
        high: "#f97316",
        medium: "#f0c349",
        low: "#5b8ac9",
        unknownSev: "#6b7280"
      },
      fontFamily: {
        display: ["\"Space Grotesk\"", "sans-serif"],
        sans: ["\"IBM Plex Sans\"", "sans-serif"],
        mono: ["\"IBM Plex Mono\"", "monospace"]
      },
      boxShadow: {
        panel: "0 1px 0 rgba(255,255,255,0.02) inset"
      }
    }
  },
  plugins: []
};

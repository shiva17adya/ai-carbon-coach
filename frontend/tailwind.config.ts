import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        carbon: {
          ink: "#17201b",
          muted: "#607069",
          line: "#d8e1dc",
          canvas: "#f6f8f5",
          panel: "#ffffff",
          green: "#168a5b",
          moss: "#6c8f3f",
          cyan: "#0f8fa3",
          amber: "#c87a1e",
          rose: "#b34a52"
        }
      },
      boxShadow: {
        panel: "0 10px 30px rgba(39, 56, 47, 0.08)"
      }
    }
  },
  plugins: []
} satisfies Config;

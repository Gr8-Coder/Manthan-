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
        ink: "#0f172a",
        sand: "#f6efe6",
        terracotta: "#d97757",
        sage: "#7b8f6a",
        teal: "#155e75",
        cream: "#fffaf4",
      },
      boxShadow: {
        float: "0 30px 80px -35px rgba(15, 23, 42, 0.35)",
      },
      backgroundImage: {
        "paper-grid":
          "linear-gradient(rgba(15, 23, 42, 0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(15, 23, 42, 0.05) 1px, transparent 1px)",
      },
    },
  },
  plugins: [],
};

export default config;


/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["-apple-system", "BlinkMacSystemFont", "SF Pro Text", "Inter", "Segoe UI",
               "Roboto", "Helvetica Neue", "Arial", "sans-serif"],
      },
      colors: {
        ember: { 50: "#FFF7ED", 100: "#FFEDD5", 400: "#FB923C", 500: "#F97316", 600: "#EA580C",
                 700: "#C2410C" },
        warn: { 50: "#F5F3FF", 100: "#EDE9FE", 500: "#8B5CF6", 600: "#7C3AED", 700: "#6D28D9" },
      },
      boxShadow: {
        card: "0 1px 2px rgba(28,25,23,0.06), 0 8px 24px -6px rgba(28,25,23,0.12)",
      },
    },
  },
  plugins: [],
};

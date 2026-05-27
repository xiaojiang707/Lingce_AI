/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
      },
      colors: {
        surface: {
          950: "#050608",
          900: "#0B0D12",
          850: "#11141B",
          800: "#171B24",
        },
      },
      boxShadow: {
        glow: "0 0 40px rgba(96,165,250,0.18)",
        glass: "0 20px 70px rgba(0,0,0,0.35)",
      },
    },
  },
  plugins: [],
};


/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#ecfdf3",
          500: "#16a34a",
          600: "#15803d",
          700: "#166534",
        },
      },
      boxShadow: {
        soft: "0 10px 30px rgba(15, 23, 42, 0.07)",
      },
    },
  },
  plugins: [],
};

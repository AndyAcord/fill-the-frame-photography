/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        clay: {
          bg: '#f5efe8', // warm clay-linen background
          surface: '#ede3d8', // soft sand/adobe surfaces
          card: '#fbf8f5', // clean light card surface
          border: '#e2d5c7', // subtle sand border
          text: '#2c211b', // deep soil/umber text
          muted: '#6b584c', // muted sienna-gray secondary text
          accent: '#9e5638', // terracotta/clay accent
          accentHover: '#82442a', // terracotta hover
        },
        espresso: {
          bg: '#191310', // deep espresso-soil background
          surface: '#241b17', // warm dark clay surfaces
          card: '#2c221d', // dark card surface
          border: '#3d2e27', // dark clay border
          text: '#f3ece4', // soft bone/parchment text
          muted: '#a69488', // dark muted secondary text
          accent: '#c77b58', // warm clay/ochre accent
          accentHover: '#df9573', // warm clay hover
        },
      },
      fontFamily: {
        serif: ['Cormorant Garamond', 'Cinzel', 'Playfair Display', 'Georgia', 'serif'],
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
};

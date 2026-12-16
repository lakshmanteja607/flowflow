/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#13211B',
        moss: '#244637',
        fern: '#6B8F71',
        lime: '#C8F169',
        cream: '#F7F5EF',
        sand: '#E8E2D6',
        ember: '#E76F51',
        amber: '#E2B95C',
        sky: '#DCEEE8',
      },
      boxShadow: {
        soft: '0 16px 50px rgba(19, 33, 27, 0.08)',
        card: '0 8px 24px rgba(19, 33, 27, 0.06)',
      },
      fontFamily: {
        display: ['"DM Sans"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        body: ['"Inter"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}

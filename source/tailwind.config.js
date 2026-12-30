/** Colours come from the game's world: desert sky, sand, engine red, brass, plum ink. */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#2d1033', cream: '#fff3da', brass: '#ffc129', engine: '#d3302c', ember: '#f07a1e',
        teal: '#0f9c98', wood: '#6b2f1c', plank: '#8f4a26',
        swamp: '#17452f', ice: '#0f3f7d', mine: '#1a1b45', sunset: '#4c1f6b', dusk: '#7d1f4e',
      },
      fontFamily: { sign: ['Gorditas', 'Rockwell', 'Georgia', 'serif'], body: ['"Zilla Slab"', 'Rockwell', 'Georgia', 'serif'] },
    },
  },
}

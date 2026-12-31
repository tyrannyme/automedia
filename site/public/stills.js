// The pictures steps.js shows, drawn by site/stills.cjs
const STEPS = 18;
const pictures = (format) => {
  const of = (side) => [1, 2, 3, 4].map((chord) => `/art/v1/${side}-${chord}-${format}.webp`);
  return {
    front: of("front"),
    turn: Array.from({ length: STEPS - 1 }, (_, i) => `/art/v1/turn-${i + 1}-${format}.webp`),
    back: of("back"),
  };
};
export const wide = pictures("wide");
export const tall = pictures("tall");

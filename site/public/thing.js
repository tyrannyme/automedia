// The panel that shows the film, and how it stands in the room.
import { about, mul, phone, RIGHT } from "./hold.js";
import { stand } from "./film.js";

const Y = [0, 1, 0];
const linear = (hex) => [1, 3, 5].map((i) => (parseInt(hex.slice(i, i + 2), 16) / 255) ** 2.2);
export const FLOOR = -0.6413;
export const LIGHT = { tint: linear("#ff2a24"), strength: 1 };
export const PLATE = "#e8302c";
const pose = (front, back) => ({
  front: mul(about(RIGHT, 0.02), about(Y, front)),
  back: mul(about(RIGHT, -0.03), about(Y, back)),
  face: [0, 0, -1],
  half: [1.14, 0.642, 0.05],
  at: (q) => stand(q, FLOOR),
});
const large = pose(0.3, Math.PI - 0.12),
  small = pose(0.16, Math.PI - 0.05);
export const look = () => (phone.matches ? small : large);
export const lower = { ...large, front: about(Y, -0.24) };

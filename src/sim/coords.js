// The view readout (pure): where the eye is and where it looks, as text for a screenshot. Its second
// line is a ?view= value (three.js axes, as the page takes it), so a reported view can be opened
// again as it is: eye x,y,z, then a point TARGET metres ahead along the view direction.
const TARGET = 10;
const n = (v) => {
  const s = v.toFixed(2);
  return s === "-0.00" ? "0.00" : s;
};

// eye, dir: [x, y, z] (dir a unit vector). period, light ("day" | "night"): what is shown.
export function coordsText({ period, light, eye, dir }) {
  const target = eye.map((v, i) => v + dir[i] * TARGET);
  return `${period} ${light}\nview=${[...eye, ...target].map(n).join(",")}`;
}

// Aim boxes of label-only targets: things the models hold but do not tag, so the manifest has no box
// for them. Texts are TEXT.labels["<church>.<id>"] (no quiz question). Church-local, in the
// manifest's axes: x east, y up, z south. The numbers follow tools/blender/churches/romanesque.py;
// give the meshes tags at the next bake and drop the boxes here.
// A box in the plane of a wall must not cover an opening: the ray would hit it in mid-air.

const both = (b) => [b, { ...b, min: [b.min[0], b.min[1], -b.max[2]], max: [b.max[0], b.max[1], -b.min[2]] }];

function romanesque() {
  const X0 = 0.9;
  const BAY = 5;
  const out = [];
  for (let k = 0; k < 8; k += 2) {
    // a double bay of the nave wall, between the pilasters
    const x0 = X0 + k * BAY + (k ? 0.4 : 0);
    const x1 = X0 + (k + 2) * BAY - (k < 6 ? 0.4 : 0);
    const mid = X0 + (k + 1) * BAY;
    out.push(...both({ id: "painted-stones", min: [x0, 6.35, 4.95], max: [x1, 6.75, 5] })); // above the arches
    out.push(...both({ id: "painted-frieze", min: [x0, 6.75, 4.95], max: [x1, 7.5, 5] }));
    out.push(...both({ id: "painted-stones", min: [mid - 0.75, 5.6, 4.95], max: [mid + 0.75, 6.35, 5] })); // between two arches
    out.push(...both({ id: "blind-arcade", min: [x0, 7.55, 4.95], max: [x1, 9.6, 5.3] }));
  }
  out.push(...both({ id: "painted-drapery", min: [X0, 0.95, 11.76], max: [40.9, 2.65, 11.8] }));
  out.push(...both({ id: "painted-drapery", min: [42.7, 0.95, 17.95], max: [52.7, 2.65, 18] })); // the transept's end walls
  out.push(...both({ id: "painted-frieze", min: [42.7, 8.3, 17.95], max: [52.7, 9, 18] }));
  out.push(...both({ id: "choir-hangings", min: [41.75, 1.75, 7.4], max: [41.85, 4.2, 11.2] }));
  out.push({ id: "holy-cross-altar", min: [38.3, 0, -0.8], max: [39.3, 1.05, 0.8] });
  out.push({ id: "rood-beam", min: [41.6, 6.65, -5], max: [42, 7.05, 5] });
  out.push({ id: "rood-beam", min: [41.6, 7.05, -1.2], max: [42, 9.8, 1.2] });
  out.push(...both({ id: "transept", min: [42.7, 3, 17.95], max: [52.7, 4.4, 18] })); // the end walls, under the windows
  out.push({ id: "crossing-tower", min: [40.9, 22, -6.8], max: [54.5, 27.5, 6.8] });
  for (let k = 0; k < 15; k++) out.push({ id: "raised-choir", min: [48.2 + 0.3 * k, 0, -2.8], max: [48.5 + 0.3 * k, 0.22 * (k + 1), 2.8] }); // step by step
  for (let k = 1; k <= 3; k++) out.push(...both({ id: "crypt", min: [54.14 + 3 * k, 0, 1.31], max: [54.86 + 3 * k, 1.45, 2.03] })); // its columns
  return out;
}

// Cimabue's cross on its post on the screen loft (gothic.py CROSS), and the parts of the long plan
function gothic() {
  const out = [{ id: "painted-cross", min: [68.9, 7.4, -1.33], max: [69.1, 10.76, 1.33] }];
  for (const [x0, x1] of [[54.3, 58], [65, 68.7]]) out.push(...both({ id: "transept", min: [x0, 0.3, 22.85], max: [x1, 14, 22.95] })); // the end walls beside the portal
  const X1 = 91.5; // centre of the apse
  const RAD = Math.PI / 180;
  for (const a of [18, 54]) { // the round piers between apse and walkway
    const [x, z] = [X1 + 7.4 * Math.cos(a * RAD), 7.4 * Math.sin(a * RAD)];
    out.push(...both({ id: "ambulatory", min: [x - 0.7, 0, z - 0.7], max: [x + 0.7, 7.6, z + 0.7] }));
  }
  const R = 14.9 * Math.cos(18 * RAD) + 0.95; // the walkway's outer face, where the chapels begin
  for (const [a, deep] of [[-72, 0.6], [-36, 0.6], [0, 3.6], [36, 0.6], [72, 0.6]]) { // the chapels' altars
    const r = R + deep + 1.45;
    const [c, s] = [Math.cos(a * RAD), Math.sin(a * RAD)];
    const [hx, hz] = [0.45 * c + Math.abs(s), 0.45 * Math.abs(s) + c];
    out.push({ id: "radiating-chapel", min: [X1 + r * c - hx, 0, r * s - hz], max: [X1 + r * c + hx, 1.05, r * s + hz] });
  }
  return out;
}

export const LABEL_BOXES = { romanesque: romanesque(), gothic: gothic() };

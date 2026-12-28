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
  return out;
}

// Cimabue's cross on its post on the screen loft (gothic.py CROSS)
const gothic = () => [{ id: "painted-cross", min: [68.9, 7.4, -1.33], max: [69.1, 10.76, 1.33] }];

export const LABEL_BOXES = { romanesque: romanesque(), gothic: gothic() };

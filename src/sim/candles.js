// Candles that stand close together share one capture of the baked light around them (fx/sunlight.js
// lights their wax with it). groupPoints puts each point in the first group whose first point lies
// within `radius` (metres, 3D), else starts a new group; returns arrays of indices, in input order.
export function groupPoints(points, radius) {
  const groups = [];
  points.forEach((p, i) => {
    const g = groups.find((g) => Math.hypot(...points[g[0]].map((v, k) => v - p[k])) <= radius);
    if (g) g.push(i);
    else groups.push([i]);
  });
  return groups;
}

// Mean of the points of one group: where its capture is taken (before the height offset).
export function centroid(points, group) {
  const s = [0, 0, 0];
  for (const i of group) for (let k = 0; k < 3; k++) s[k] += points[i][k] / group.length;
  return s;
}

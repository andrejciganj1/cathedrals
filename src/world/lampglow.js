// Electric lamps at night (manifest `electric`, the modern period): on screen their glass glows softly
// (TUNING.night.electric.glass), but it throws far more light than that. The lightmaps hold that light;
// what is lit by a capture of the baked church (clergy, lectern) must see the lamps at their real
// brightness, so a capture is drawn inside withLampGlow, with sharper cube faces for the small lamps.

// Marks a lamp's glass material: `ratio` is its real radiance over the shown one.
export function markLamp(material, ratio) {
  material.userData.lampGlow = ratio;
}

// Calls draw(cube face size) with every visible lamp of the scene at its real brightness.
export function withLampGlow(sceneRoot, size, lampSize, draw) {
  const lamps = new Set();
  sceneRoot.traverseVisible((o) => {
    if (o.isMesh && o.material?.userData?.lampGlow) lamps.add(o.material);
  });
  for (const m of lamps) m.emissiveIntensity = m.userData.lampGlow;
  try {
    return draw(lamps.size ? lampSize : size);
  } finally {
    for (const m of lamps) m.emissiveIntensity = 1;
  }
}

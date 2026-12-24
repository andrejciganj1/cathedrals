// The live sun (one DirectionalLight with a shadow map fitted to the churches sim/shadow.js picks), the Sky
// addon's sun position, altar candles and flame-only lamps.
// Physical lights (the three.js default, no legacy light scaling): the church lightmaps are irradiance relative
// to the bake sun (manifest bakeSun: colour (1, 0.97, 0.92) linear, strength 1). The live sun uses
// the same colour and strength, so baked and live light keep their balance; brightness is set by
// tone-mapping exposure only. sunStrength() fades the sun near the horizon and is 1 at the bake
// elevation.
import * as THREE from "three";
import { groupPoints, centroid } from "../sim/candles.js";
import { TUNING } from "../tuning.js";
import { sunAngles, sunDirection, sunStrength, directionFromAngles } from "../sim/sun.js";
import { toWorld } from "../sim/place.js";
import { distanceToBounds, shadowTargets, unionBounds } from "../sim/shadow.js";
import { applyAmbient } from "../world/ground.js";
import { isFullLight, bakedSunMismatch } from "../sim/fulllight.js";
import { nightMismatch } from "../sim/light.js";
import { bakedSunMaterial, setBakedSun, updateBakedSun } from "../world/bakedsun.js";

const luma = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
const BAKE_SUN_COLOR = [1.0, 0.97, 0.92]; // manifest bakeSun.color (linear), the same for every church

// The live sun stands for the bake sun: warn once per church if its manifest says otherwise. A
// full-light church baked the sun itself: its bake sun must stand where the page's sun stands.
function checkBakeSun(c) {
  const b = c.manifest.bakeSun;
  if (isFullLight(c.manifest)) {
    const bad = bakedSunMismatch(b, TUNING.sun.hour);
    if (bad.length) console.warn(`church ${c.id}: its baked sun does not stand where the page's sun stands at ${TUNING.sun.hour} h: ${bad.join(", ")}`);
    return !bad.length;
  }
  const S = TUNING.sun;
  const near = (x, y) => Math.abs(x - y) < 1e-6;
  const ok = b && b.colorSpace === "linear" && Array.isArray(b.color) && b.color.every((v, i) => near(v, BAKE_SUN_COLOR[i]))
    && near(b.strength, S.strength) && near(b.elevationDeg, S.bakeElevationDeg) && near(b.azimuthDeg, S.bakeAzimuthDeg);
  if (!ok) {
    console.warn(`church ${c.id}: manifest bakeSun ${JSON.stringify(b && { color: b.color, strength: b.strength, elevationDeg: b.elevationDeg, azimuthDeg: b.azimuthDeg })} does not match the live sun (colour ${BAKE_SUN_COLOR}, strength ${S.strength}, ${S.bakeElevationDeg}/${S.bakeAzimuthDeg}); baked and live light will not balance`);
  }
  return ok;
}

export function nearestChurch(eye, churches) {
  let best = null;
  let bestD = Infinity;
  for (const c of churches) {
    if (!c.bounds) continue;
    const d = distanceToBounds(eye.x, eye.z, c.bounds);
    if (d < bestD) (bestD = d), (best = c);
  }
  return best;
}

function glowTexture() {
  const size = 64;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const g = canvas.getContext("2d");
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, "rgba(255,255,255,1)");
  grad.addColorStop(0.25, "rgba(255,255,255,0.35)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// night: the night's light (sim/light.js nightState) when the visit is by night. The one directional
// light is then the moon (its direction, colour and strength, fixed), for everything that is not
// baked; a church's candles are in its night lightmaps, so their live lights add only the flicker;
// flames glow less (the eye is far more open); and the lanterns of manifest.lanterns burn.
export function createSunlight(scene, renderer, { night = null } = {}) {
  const S = TUNING.sun;
  const C = TUNING.candles;
  const NL = night ? TUNING.night.looks[night.look] : null;
  const glowScale = NL ? NL.flame : 1; // what flames, halos and the wax's glow emit, of the day's
  const sun = new THREE.DirectionalLight(new THREE.Color().setRGB(...(night ? night.color : BAKE_SUN_COLOR)), night ? night.moon : 1);
  sun.name = "sun";
  sun.castShadow = true;
  sun.shadow.mapSize.set(S.shadowMapSize, S.shadowMapSize);
  sun.shadow.bias = S.shadowBias;
  sun.shadow.normalBias = S.shadowNormalBias;
  // The far shadow map: a light that lights nothing (not in the scene), from the sun's direction,
  // whose map covers the whole ground; drawn when the casters change (the sun stands still).
  const F = S.farShadow;
  const far = new THREE.DirectionalLight();
  far.name = "sun far shadow";
  far.castShadow = true;
  far.shadow.mapSize.set(F.mapSize, F.mapSize);
  far.shadow.bias = S.shadowBias;
  far.shadow.normalBias = F.normalBias;
  far.shadow.autoUpdate = false;
  setBakedSun(sun, far, F.blend); // the baked ground apron reads its shadow and its specular (world/bakedsun.js)
  scene.add(sun);
  scene.add(sun.target);

  const sky = scene.getObjectByName("sky");

  // Shadow camera fit: the 8 corners of the church bounds, plus where the rays through them reach
  // the ground (the shadow's far end), in the light's view space.
  const centre = new THREE.Vector3();
  const dir = new THREE.Vector3();
  const v = new THREE.Vector3();
  const hit = new THREE.Vector3();
  const inv = new THREE.Matrix4();
  const lo = [0, 0, 0];
  const hi = [0, 0, 0];
  const view = new THREE.OrthographicCamera(); // same -z-forward convention as the shadow camera
  const addPoint = (p) => {
    p.applyMatrix4(inv);
    for (let k = 0; k < 3; k++) (lo[k] = Math.min(lo[k], p.getComponent(k))), (hi[k] = Math.max(hi[k], p.getComponent(k)));
  };
  function fitShadow(bounds, eye, half) {
    const h = S.openShadow.height;
    const b = bounds || { min: [eye.x - half, 0, eye.z - half], max: [eye.x + half, h, eye.z + half] };
    fitLight(sun, b);
  }
  function fitLight(light, b) {
    const cam = light.shadow.camera;
    centre.set((b.min[0] + b.max[0]) / 2, (b.min[1] + b.max[1]) / 2, (b.min[2] + b.max[2]) / 2);
    const radius = Math.hypot(b.max[0] - b.min[0], b.max[1] - b.min[1], b.max[2] - b.min[2]) / 2;
    light.position.copy(centre).addScaledVector(dir, radius + S.shadowMargin);
    light.target.position.copy(centre);
    light.updateMatrixWorld();
    light.target.updateMatrixWorld();
    view.position.copy(light.position);
    view.lookAt(centre);
    view.updateMatrixWorld();
    inv.copy(view.matrixWorld).invert();
    lo.fill(Infinity);
    hi.fill(-Infinity);
    const reach = 1 / Math.max(dir.y, 0.05);
    for (let i = 0; i < 8; i++) {
      v.set(i & 1 ? b.max[0] : b.min[0], i & 2 ? b.max[1] : b.min[1], i & 4 ? b.max[2] : b.min[2]);
      hit.copy(v).addScaledVector(dir, -Math.max(0, v.y) * reach);
      addPoint(v);
      addPoint(hit);
    }
    const m = S.shadowMargin;
    cam.left = lo[0] - m;
    cam.right = hi[0] + m;
    cam.bottom = lo[1] - m;
    cam.top = hi[1] + m;
    cam.near = Math.max(0.1, -hi[2] - m);
    cam.far = -lo[2] + m;
    cam.updateProjectionMatrix();
  }
  // The shadow map is re-rendered only when the fit changes: the sun moved by more than
  // TUNING.sun.shadowRefitHours, or the covered churches or their status changed (a model loaded).
  // Nothing else in the scene casts shadows.
  sun.shadow.autoUpdate = false;
  let fitKey = null;
  let fitHour = -Infinity;
  let farKey = null;
  let casters = 0; // bumped when something that casts into the far map appears (castersChanged)

  // Candles: created per church when its manifest arrives; lit only while its model is shown.
  // Intensity 0 rather than visible = false keeps the light count (and so the shaders) unchanged.
  const glow = glowTexture();
  const flameMat = new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(...C.flameColor.map((v) => v * glowScale)) });
  const flameGeo = new THREE.ConeGeometry(C.flameRadius, C.flameHeight, 10);
  const waxGeo = new THREE.CylinderGeometry(C.waxRadius, C.waxRadius, C.waxHeight, 14);
  // The wax's uv v is its height (0 at the foot, 1 at the top, the caps included), so a 1 x N
  // emissive map is the glow of the flame through the top of the candle (TUNING.candles.waxGlow).
  {
    const pos = waxGeo.attributes.position, uv = waxGeo.attributes.uv;
    for (let i = 0; i < pos.count; i++) uv.setXY(i, 0.5, pos.getY(i) / C.waxHeight + 0.5);
  }
  const waxGlowMap = (() => {
    const n = 64;
    const px = new Uint8Array(n * 4);
    for (let j = 0; j < n; j++) {
      const v = Math.round(255 * Math.exp(-((1 - j / (n - 1)) * C.waxHeight) / C.waxGlowDepth));
      px.set([v, v, v, 255], j * 4);
    }
    const t = new THREE.DataTexture(px, 1, n);
    t.magFilter = t.minFilter = THREE.LinearFilter;
    t.needsUpdate = true;
    return t;
  })();
  // Lanterns (night): unlit iron as the moon and night sky show it on open ground, and a larger flame.
  const ironMat = night ? new THREE.MeshBasicMaterial({
    color: new THREE.Color().setRGB(...night.open.map((v) => (v * TUNING.night.lanterns.iron) / Math.PI)), side: THREE.DoubleSide,
  }) : null;
  // a fire seen from outside: what the screen shows at the outside exposure (flame, and glow for its halo)
  const lanternFlameMat = night ? new THREE.MeshBasicMaterial({
    color: new THREE.Color().setRGB(...night.fire.color.map((v) => (v * TUNING.night.lanterns.flame) / NL.outside)),
  }) : null;
  const lanternFlameGeo = night ? new THREE.ConeGeometry(TUNING.night.lanterns.flameRadius, TUNING.night.lanterns.flameHeight, 10) : null;
  const candleSets = new Map(); // church id -> { group, lights }
  // A halo is a depth-tested sprite as wide as TUNING.candles.glowSize, so a surface closer to the
  // flame than its radius (a drip pan, the beam a lamp stands on) would cut it with a hard line.
  // Before each draw it moves toward the camera by its radius and shrinks to keep its size on screen:
  // walls still hide it, nearby surfaces no longer slice it.
  const toCam = new THREE.Vector3();
  function halo(at, size = C.glowSize, gain = 1) {
    const h = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glow, color: new THREE.Color().setRGB(...C.glowColor.map((v) => v * glowScale * gain)), blending: THREE.AdditiveBlending,
      depthWrite: false, transparent: true,
    }));
    const base = at.clone();
    h.position.copy(base);
    h.scale.setScalar(size);
    h.onBeforeRender = (_r, _s, camera) => {
      toCam.setFromMatrixPosition(camera.matrixWorld).sub(base);
      const d = toCam.length();
      const k = Math.min(size / 2, d / 2);
      if (d > 0) h.position.copy(base).addScaledVector(toCam, k / d);
      h.scale.setScalar(size * (d > 0 ? (d - k) / d : 1));
      h.updateMatrixWorld();
    };
    return h;
  }
  function candlesFor(c) {
    if (candleSets.has(c.id)) return candleSets.get(c.id);
    const group = new THREE.Group();
    group.name = `candles_${c.id}`;
    const lights = [];
    const meshes = [];
    if (!night) checkBakeSun(c);
    else if (c.manifest.lightSet) {
      const bad = nightMismatch(c.manifest.night, night);
      if (bad.length) console.warn(`church ${c.id}: its baked night is not the page's: ${bad.join(", ")}`);
    }
    // Wax has no lightmap. Each group of nearby candles has its own wax material, lit at first by the
    // church's interior ambient (a median over every interior surface, so dull where candles stand)
    // and, once the model has loaded, by the prefiltered capture of the baked light around the group
    // (captureWax), as the clergy are. In a full-light church it takes no live sun (the church is not
    // in the shadow map, so the sun would reach it through the walls; the candles' own PointLights
    // still light it).
    const points = (c.manifest.candles || []).map((local) => toWorld(c.placement, local));
    const groups = groupPoints(points, C.envGroup).map((g) => {
      let mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color().setRGB(...C.waxColor), roughness: 0.6,
        emissive: new THREE.Color().setRGB(...C.waxGlow.map((v) => v * glowScale)), emissiveMap: waxGlowMap,
      });
      if (isFullLight(c.manifest)) mat = bakedSunMaterial(mat);
      const [x, y, z] = centroid(points, g);
      return { mat, at: new THREE.Vector3(x, y + C.envHeight, z), env: null, members: g };
    });
    const matOf = new Map(groups.flatMap((g) => g.members.map((i) => [i, g.mat])));
    points.forEach(([x, y, z], i) => {
      const wax = new THREE.Mesh(waxGeo, matOf.get(i));
      wax.position.set(x, y + C.waxHeight / 2, z);
      const flameY = y + C.waxHeight + C.flameHeight / 2 + 0.005;
      const flame = new THREE.Mesh(flameGeo, flameMat);
      flame.position.set(x, flameY, z);
      const glowAt = halo(flame.position);
      const light = new THREE.PointLight(new THREE.Color().setRGB(...(night ? night.fire.color : C.lightColor)), 0, C.distance, 2);
      light.position.set(x, flameY + C.flameHeight / 2, z);
      light.castShadow = false;
      light.userData.phase = i * 2.39996;
      group.add(wax, flame, glowAt, light);
      lights.push(light);
      meshes.push(wax, flame, glowAt);
    });
    // Lamps (manifest `lamps`: the lights on a rood beam or loft, a hanging lamp): a flame and halo at
    // the point, which is the flame's base, with no wax and no PointLight (the bake carries no light
    // from them, and fewer real-time lights keep the frame cheap).
    (c.manifest.lamps || []).forEach((local) => {
      const [x, y, z] = toWorld(c.placement, local);
      const flame = new THREE.Mesh(flameGeo, flameMat);
      flame.position.set(x, y + C.flameHeight / 2 + 0.005, z);
      const glowAt = halo(flame.position);
      group.add(flame, glowAt);
      meshes.push(flame, glowAt);
    });
    // Portal lanterns (manifest `lanterns`, at night only): an iron cresset on a bracket from the wall,
    // its fire and halo. Their light on the church and the ground is in the night lightmaps.
    const fires = [];
    if (night && c.manifest.lightSet) {
      const L = TUNING.night.lanterns;
      const electric = c.manifest.electric;
      for (const { at, wall } of c.manifest.lanterns || []) {
        const [x, y, z] = toWorld(c.placement, at);
        const w = new THREE.Vector3(...wall).normalize();
        const reach = L.reach;
        const bar = new THREE.Mesh(new THREE.BoxGeometry(reach, L.bar, L.bar), ironMat);
        bar.position.set(x, y - L.cupHeight, z).addScaledVector(w, reach / 2);
        bar.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), w);
        if (electric) { // a round glass lamp, steady, in place of the cresset and its fire
          const E = TUNING.night.electric;
          const globe = new THREE.Mesh(new THREE.SphereGeometry(E.globe, 24, 16), new THREE.MeshBasicMaterial({
            color: new THREE.Color().setRGB(...electric.color.map((v) => (v * E.globeGlow) / NL.outside)),
          }));
          globe.position.set(x, y + 0.03, z);
          const shine = halo(globe.position, L.glowSize, L.glow / (NL.outside * glowScale * luma(C.glowColor)));
          group.add(bar, globe, shine);
          meshes.push(bar, globe, shine);
          continue;
        }
        const cup = new THREE.Mesh(new THREE.CylinderGeometry(L.cup, L.cup * 0.6, L.cupHeight, 10, 1, true), ironMat);
        cup.position.set(x, y - L.cupHeight / 2, z);
        const fire = new THREE.Mesh(lanternFlameGeo, lanternFlameMat);
        fire.position.set(x, y + L.flameHeight / 2, z);
        fire.userData.phase = fires.length * 1.7;
        const glowAt = halo(fire.position, L.glowSize, L.glow / (NL.outside * glowScale * luma(C.glowColor)));
        group.add(bar, cup, fire, glowAt);
        meshes.push(bar, cup, fire, glowAt);
        fires.push(fire);
      }
    }
    scene.add(group);
    const set = { group, lights, meshes, groups, fires, ambient: null };
    candleSets.set(c.id, set);
    return set;
  }

  // One group's capture per frame at most (six small renders and a prefilter each), so a church with
  // many altars does not stall the frame it loads in. The candles, clergy, glass shafts and highlight
  // are left out of the capture. The capture replaces the ambient (both would light the wax twice).
  let captured = false;
  let warming = false; // a shown church still has wax waiting for its capture (main.js holds the veil)
  function captureWax(set) {
    const g = set.groups.find((q) => !q.env);
    if (!g) return false;
    const rt = new THREE.CubeRenderTarget(C.envSize, { type: THREE.HalfFloatType });
    const cam = new THREE.CubeCamera(0.05, 500, rt);
    cam.position.copy(g.at);
    const hidden = scene.children.filter((o) => o.visible && (o.name.startsWith("candles_") || o.name.startsWith("cleric_") || o.name === "glasslight" || o.name === "highlight"));
    for (const o of hidden) o.visible = false;
    cam.update(renderer, scene);
    for (const o of hidden) o.visible = true;
    const pmrem = new THREE.PMREMGenerator(renderer);
    g.env = pmrem.fromCubemap(rt.texture);
    pmrem.dispose();
    rt.dispose();
    g.mat.envMap = g.env.texture;
    g.mat.lightMap = null;
    g.mat.needsUpdate = true;
    return true;
  }

  let time = 0;
  const state = { hour: null, elevationDeg: 0, azimuthDeg: 0, direction: [0, 1, 0], intensity: 1, fitted: null };

  return {
    light: sun,
    farLight: far,
    warming: () => warming,
    state,
    // Something new casts into the far shadow map (the card trees of a species loaded): draw it again.
    castersChanged() {
      casters++;
    },
    // hour: sun hour; eye: {x, y, z}; churches: every ChurchState (sim/shadow.js picks the ones
    // the shadow map covers).
    update(hour, eye, churches, dt = 0) {
      captured = false;
      warming = false;
      time += dt;
      const d = night ? night.direction : sunDirection(hour);
      const a = night ? TUNING.night.moon : sunAngles(hour);
      dir.set(d[0], d[1], d[2]);
      // Daytime only: near 18:00 the sun reaches the horizon, so the sky and the sun's strength use
      // an elevation of at least skyMinElevationDeg (no sunset sky, no fade to dark). The light's
      // direction, and so the shadows, follow the true sun.
      const lightEl = Math.max(a.elevationDeg, S.skyMinElevationDeg);
      sun.intensity = night ? night.moon : S.strength * sunStrength(lightEl);
      if (sky?.sunPosition) {
        sky.sunPosition.value.fromArray(directionFromAngles(a.azimuthDeg, lightEl));
      }
      const covered = shadowTargets(eye, churches, S.shadowRange);
      // With no church covered (a full-light church is never covered), the map still re-renders when
      // a church's status changes (kept from when its lectern stood outside and cast into the map).
      const O = S.openShadow;
      const inside = churches.some((c) => c.bounds && distanceToBounds(eye.x, eye.z, c.bounds) === 0);
      const key = covered.length ? covered.map((c) => `${c.id}:${c.status}`).join(",")
        : `none:${inside ? "in" : "out"}:${Math.round(eye.x / O.step)},${Math.round(eye.z / O.step)}:${churches.map((c) => `${c.id}:${c.status}`).join(",")}`;
      if (key !== fitKey || Math.abs(hour - fitHour) > S.shadowRefitHours) {
        fitShadow(unionBounds(covered), eye, inside ? O.inside : O.half);
        sun.shadow.needsUpdate = true;
        fitKey = key;
        fitHour = hour;
      }
      const fk = `${churches.map((c) => `${c.id}:${c.status}`).join(",")}:${casters}:${hour}`;
      if (fk !== farKey) {
        fitLight(far, { min: [-F.half, 0, -F.half], max: [F.half, O.height, F.half] });
        far.shadow.needsUpdate = true;
        farKey = fk;
      }
      updateBakedSun();
      Object.assign(state, { hour, elevationDeg: a.elevationDeg, azimuthDeg: a.azimuthDeg, direction: d, intensity: sun.intensity, fitted: covered.map((c) => c.id) });

      for (const c of churches) {
        if (!c.manifest) continue;
        const set = candlesFor(c);
        const on = c.status === "loaded";
        if (on && c.ambient !== null && set.ambient !== c.ambient) {
          for (const g of set.groups) if (!g.env) applyAmbient(g.mat, c.ambient);
          set.ambient = c.ambient;
        }
        if (on && !captured) captured = captureWax(set);
        if (on && set.groups.some((g) => !g.env)) warming = true;
        for (const m of set.meshes) m.visible = on;
        let sum = 0;
        for (const l of set.lights) {
          const p = l.userData.phase;
          const flicker = 1 + C.flicker * (0.6 * Math.sin(time * 7.3 + p) + 0.4 * Math.sin(time * 13.1 + 2 * p));
          // by night the candle itself is baked: the live light is only what the flicker adds
          l.intensity = !on ? 0 : night ? C.intensity * (flicker - 1 + C.flicker) : C.intensity * flicker;
          sum += flicker;
        }
        // one wax material per church: its glow follows the candles' mean flicker
        if (set.lights.length) for (const g of set.groups) g.mat.emissiveIntensity = sum / set.lights.length;
        // a lantern's fire leans and stretches a little
        for (const f of set.fires) {
          const p = f.userData.phase, k = TUNING.night.lanterns.sway;
          f.scale.set(1, 1 + k * Math.sin(time * 9.1 + p), 1);
          f.rotation.z = k * 0.6 * Math.sin(time * 5.3 + 2 * p);
        }
      }
    },
  };
}

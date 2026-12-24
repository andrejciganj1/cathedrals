// Exact mesh-edge & translucent surface highlight of the aimed E target (a quiz element or a
// lectern). Extracts the real triangles of the target object (all triangles of a lectern group, or
// the triangles of the loaded church model that lie inside the quiz target's boxes), caches a
// BufferGeometry + EdgesGeometry (feature creases > 20 deg) per target key, and renders them
// without tone mapping so interior exposure does not blow them out.
import * as THREE from "three";
import { TUNING } from "../tuning.js";

const EDGE_THRESHOLD_DEG = 20;
const SOFT_EDGE_THRESHOLD_DEG = 75; // draped cloth: hems and outlines only, not every fold
const CENTROID_PAD = 0.08;
const VERTEX_PAD = 0.45;

function inBox(x, y, z, b, pad) {
  return (
    x >= b.min[0] - pad && x <= b.max[0] + pad &&
    y >= b.min[1] - pad && y <= b.max[1] + pad &&
    z >= b.min[2] - pad && z <= b.max[2] + pad
  );
}

// Extracts world-space triangles from `root` (either every triangle if `boxes` is null, e.g. a
// lectern, or only triangles whose centroid and vertices lie within any of `boxes`).
function extractTriangles(root, boxes) {
  root.updateWorldMatrix(true, true);
  const out = [];
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const meshBox = new THREE.Box3();

  root.traverse((o) => {
    if (!o.isMesh || !o.geometry?.attributes?.position) return;
    if ([].concat(o.material).some((m) => m?.name?.endsWith("_cutout"))) return; // hair cards: all edges
    if (boxes) {
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      meshBox.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      const hitsAny = boxes.some((bx) => (
        meshBox.min.x <= bx.max[0] + CENTROID_PAD && meshBox.max.x >= bx.min[0] - CENTROID_PAD &&
        meshBox.min.y <= bx.max[1] + CENTROID_PAD && meshBox.max.y >= bx.min[1] - CENTROID_PAD &&
        meshBox.min.z <= bx.max[2] + CENTROID_PAD && meshBox.max.z >= bx.min[2] - CENTROID_PAD
      ));
      if (!hitsAny) return;
    }
    const g = o.geometry;
    const pos = g.attributes.position;
    const idx = g.index;
    const triCount = (idx ? idx.count : pos.count) / 3;
    for (let t = 0; t < triCount; t++) {
      const i0 = idx ? idx.getX(t * 3) : t * 3;
      const i1 = idx ? idx.getX(t * 3 + 1) : t * 3 + 1;
      const i2 = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
      a.fromBufferAttribute(pos, i0).applyMatrix4(o.matrixWorld);
      b.fromBufferAttribute(pos, i1).applyMatrix4(o.matrixWorld);
      c.fromBufferAttribute(pos, i2).applyMatrix4(o.matrixWorld);
      if (boxes) {
        const cx = (a.x + b.x + c.x) / 3;
        const cy = (a.y + b.y + c.y) / 3;
        const cz = (a.z + b.z + c.z) / 3;
        let match = false;
        for (let k = 0; k < boxes.length; k++) {
          const bx = boxes[k];
          if (
            inBox(cx, cy, cz, bx, CENTROID_PAD) &&
            inBox(a.x, a.y, a.z, bx, VERTEX_PAD) &&
            inBox(b.x, b.y, b.z, bx, VERTEX_PAD) &&
            inBox(c.x, c.y, c.z, bx, VERTEX_PAD)
          ) {
            match = true;
            break;
          }
        }
        if (!match) continue;
      }
      out.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
    }
  });
  if (!out.length) return null;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(out, 3));
  return geo;
}

export function createHighlight(scene) {
  const H = TUNING.highlight;
  const color = new THREE.Color().setRGB(...H.color);
  // Subtle golden tint hugging the real object's faces (pushed slightly forward in depth to avoid z-fighting)
  const fillMat = new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity: Math.max(0.14, H.fillOpacity),
    depthWrite: false,
    toneMapped: false,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -2,
  });
  // Crisp architectural crease edges of the real object
  const edgeMat = new THREE.LineBasicMaterial({
    color,
    transparent: true,
    opacity: H.edgeOpacity,
    depthWrite: false,
    toneMapped: false,
  });

  const rootGroup = new THREE.Group();
  rootGroup.name = "highlight";
  scene.add(rootGroup);

  // Cached highlight groups by target key (built lazily once per aimed object)
  const cache = new Map();
  let activeKey = null;

  function buildFor(target) {
    const subGeo = target.root ? extractTriangles(target.root, target.boxes || null) : null;
    const g = new THREE.Group();
    if (subGeo) {
      const fill = new THREE.Mesh(subGeo, fillMat);
      fill.renderOrder = 10;
      const edgeGeo = new THREE.EdgesGeometry(subGeo, target.soft ? SOFT_EDGE_THRESHOLD_DEG : EDGE_THRESHOLD_DEG);
      const edges = new THREE.LineSegments(edgeGeo, edgeMat);
      edges.renderOrder = 11;
      g.add(fill, edges);
    } else if (target.boxes?.length) {
      // Fallback if no triangles matched: outline the boxes' edges
      for (const bx of target.boxes) {
        const sx = bx.max[0] - bx.min[0] + 2 * H.pad;
        const sy = bx.max[1] - bx.min[1] + 2 * H.pad;
        const sz = bx.max[2] - bx.min[2] + 2 * H.pad;
        const boxGeo = new THREE.BoxGeometry(sx, sy, sz);
        const edges = new THREE.LineSegments(new THREE.EdgesGeometry(boxGeo), edgeMat);
        edges.position.set((bx.min[0] + bx.max[0]) / 2, (bx.min[1] + bx.max[1]) / 2, (bx.min[2] + bx.max[2]) / 2);
        edges.renderOrder = 11;
        boxGeo.dispose();
        g.add(edges);
      }
    }
    rootGroup.add(g);
    return g;
  }

  return {
    // target: null to hide, or { key: string, root: THREE.Object3D, boxes?: [{min, max}], soft?: boolean }.
    show(target) {
      const nextKey = target?.key || null;
      if (nextKey === activeKey) return;
      if (activeKey && cache.has(activeKey)) cache.get(activeKey).visible = false;
      activeKey = nextKey;
      if (!nextKey) return;
      if (!cache.has(nextKey)) cache.set(nextKey, buildFor(target));
      cache.get(nextKey).visible = true;
    },
  };
}

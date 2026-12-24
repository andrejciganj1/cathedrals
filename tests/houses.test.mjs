import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { surroundingsFor } from "../src/sim/surroundings.js";
import { HOUSE_STYLES, housePlan, openingTop } from "../src/sim/houses.js";

const PERIODS = JSON.parse(readFileSync(new URL("../src/world/periods.json", import.meta.url), "utf8")).periods.filter((p) => !p.planned);
function plans() {
  const out = [];
  for (const p of PERIODS) {
    const layout = JSON.parse(readFileSync(new URL(`../src/world/${p.layout}`, import.meta.url), "utf8"));
    const count = {};
    for (const b of surroundingsFor(p.id, layout).buildings) {
      const i = (count[b.style] = (count[b.style] ?? -1) + 1);
      out.push({ id: p.id, b, i, plan: housePlan(b, i) });
    }
  }
  return out;
}

test("every house style has a recipe and gives the same house each time", () => {
  for (const { id, b, i, plan } of plans()) {
    assert.ok(HOUSE_STYLES.includes(b.style), `${id} ${b.style}`);
    assert.equal(JSON.stringify(housePlan(b, i)), JSON.stringify(plan));
  }
});

test("the cells of a face cover it exactly, and each opening stays inside its cell", () => {
  for (const { id, b, plan } of plans()) {
    for (const f of plan.faces) {
      const area = f.cells.reduce((n, c) => n + (c.u1 - c.u0) * (c.y1 - c.y0), 0);
      // an end wall is wider in the storeys that step out over the street
      let out = 0;
      const want = plan.storeys.reduce((n, t) => { out += t.jetty ?? 0; return n + t.h * (f.w + (f.side === "end" ? out : 0)); }, 0);
      assert.ok(Math.abs(area - want) < 1e-6, `${id} ${b.style} face ${f.w} x ${b.h}: ${area}`);
      for (const { u0, u1, y0, y1, opening: o } of f.cells) {
        if (!o) continue;
        const frame = o.frame?.w ?? 0;
        assert.ok(o.w + 2 * frame < u1 - u0 && o.sill >= 0 && openingTop(o) + frame < y1 - y0, `${id} ${b.style} opening ${JSON.stringify(o)}`);
      }
    }
  }
});

test("every house has a door, and neighbours of one style differ", () => {
  const looks = {};
  for (const { id, b, plan } of plans()) {
    assert.ok(plan.faces.some((f) => f.cells.some((c) => c.opening?.sill === 0)), `${id} ${b.style} at ${b.x}, ${b.z} has no door`);
    (looks[`${id} ${b.style}`] ??= new Set()).add(`${plan.finish} ${plan.tint} ${plan.roof.kind} ${plan.roof.finish} ${plan.storeys.length} ${plan.posts?.bay} ${plan.faces[plan.front].cells.map((c) => c.opening?.hood || c.opening?.fill)}`);
  }
  for (const [k, set] of Object.entries(looks)) assert.ok(set.size >= 2, `${k}: ${set.size} looks`);
});

test("the Gothic street has shops behind counters, stepped-out storeys and plain houses", () => {
  const town = plans().filter((h) => h.id === "gothic"), street = town.filter(({ b }) => b.x < -28 && Math.abs(b.z) < 30);
  const shops = street.filter(({ plan }) => plan.faces[plan.front].cells.some((c) => c.opening?.fill === "shop"));
  assert.ok(shops.length >= street.length / 2 && shops.length < street.length, `${shops.length} of ${street.length}`);
  for (const { plan } of town) assert.ok(plan.jetty <= 1, `jetty ${plan.jetty}`);
  assert.ok(town.some(({ plan }) => plan.jetty > 0.5) && town.some(({ plan }) => plan.jetty === 0));
});

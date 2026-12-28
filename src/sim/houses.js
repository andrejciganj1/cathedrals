// What each house of the surroundings looks like (pure: no three.js, no DOM): its walls cut into
// cells of one bay by one storey, the opening in each cell, and its roof, trim and finishes. The
// geometry is made in world/houses.js. Everything is in metres and in world axes; a building's faces
// are 0: south (+z), 1: east (+x), 2: north (-z), 3: west (-x), and u runs along a face, 0 in its
// middle.
//
// These are idealised, era-representative houses, not copies of real ones; what is attested and what
// is a guess stands in research/topics/houses-and-surroundings.md (fact ids below as H#F...). Colours
// are sRGB hex.

import { TUNING } from "../tuning.js";

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const STONE = 0xb9b0a0, PIETRA = 0x98958c, BRICK = 0xa9614a, TRAVERTINE = 0xd8cfbd, OAK = 0x5d4631;
// Roof colours of the Gothic town, over a pale tile texture: fired clay from fresh to old, oak shingles
// gone grey, and slate.
const TOWN_ROOFS = [0xb98570, 0xa08069, 0x8f867a, 0xae7e66, 0x7d838b, 0xa19078, 0xb08a78];
const pick = (list, t) => list[Math.floor(t * list.length) % list.length];

// The rise of an opening's head above its springing.
export function headRise(o) {
  return o.head === "arch" ? o.w / 2 : o.head === "segment" ? o.w * (o.bow ?? 0.14) : 0;
}
// Top of the opening above its storey's floor.
export const openingTop = (o) => o.sill + o.h + headRise(o);

// An opening: w, h (sill to springing), sill (above the storey's floor), head (flat, arch, segment),
// fill (open: dark; shut: boards; door: boards; glazed: dark with bars; bifora: twin arches on a
// colonnette; lights: posts between `lights` openings side by side; shop: a dark room behind a low
// counter wall with goods), frame ({w, color}) round it, leaves (colour of open shutters), hood
// (triangle, segment, flat) over it; bow: a segment head's rise per metre of width; depth: how far
// back the room behind it goes; back: that room's wall colour; canopy: a lean-to roof over it.
const win = (w, h, sill, more = {}) => ({ w, h, sill, head: "flat", fill: "open", ...more });
const door = (w, h, more = {}) => ({ w, h, sill: 0, head: "flat", fill: "door", ...more });

// Each recipe gets the building, a random source, its number among its style and its face widths, and
// returns { storeys: [{h, finish, tint, bay, opening(face)}], roof, ... }; opening(face) is called
// for every bay with {side: "front" | "back" | "end", k, n, mid, near} (near: an end's bay next to the
// front) and returns an opening or null. bay may be a function of the side. A storey's jetty: how far
// its front stands out over the storey below. timber: {color, panel...} draws a frame on the storeys
// that ask for it (framed).
const RECIPES = {
  // Late Roman town: painted plaster over a dark dado, or bare brick; shops under the portico, small
  // shuttered windows above.
  roman(b, r, i) {
    const shops = !!b.columns, brick = i % 3 === 1;
    const tint = brick ? pick([0xffffff, 0xf0dccb], r()) : pick([0xf3e6cd, 0xeccfa0, 0xe2b48c, 0xf4ecdd], r());
    const frame = brick ? { w: 0.14, color: BRICK } : i % 2 ? { w: 0.1, color: 0xcdbb9c } : null;
    const head = brick ? "segment" : i % 4 === 2 ? "arch" : "flat";
    const wood = pick([0x75634e, 0x66705c, 0x7a5646], r());
    const gh = shops ? 4 : b.h * 0.52;
    const small = (s) => win(0.8, Math.min(1.05, s - 1.3), Math.min(0.9, s - 1.9), { head, frame, ...(r() < 0.35 ? { fill: "shut", color: wood } : { leaves: r() < 0.5 && !brick ? wood : 0 }) });
    const ground = (c) => {
      if (c.side === "front" && shops) return c.k === 0 ? door(1.1, 2.3, { color: wood }) : door(1.9, 2.4, r() < 0.55 ? { fill: "open" } : { color: wood });
      if (c.side === "front" && c.mid) return door(1.5, 2.4, { color: wood, frame: { w: 0.18, color: STONE } });
      return r() < (c.side === "front" ? 0.7 : 0.35) ? win(0.6, 0.55, 2.05, { frame }) : null;
    };
    const storeys = [{ h: gh, bay: 2.9, opening: ground }];
    storeys.push({ h: b.h - gh, bay: 2.9, opening: (c) => (c.side === "front" || r() < 0.6 ? small(b.h - gh) : null) });
    return {
      // some walls patched and reused from older houses (H#F1, at Ostia)
      finish: brick ? "brick" : i % 3 === 2 ? "patched" : "plaster", tint, storeys,
      dado: brick ? null : { h: 1.15, tint: pick([0x9c4a36, 0x8a5a3c, 0xb98a55], r()) },
      strings: !brick && i % 2 ? [gh] : [], stringColor: 0xd5c6aa,
      roof: { kind: i % 3 === 2 ? "gable" : "hip", finish: "tile", over: 0.45 },
      cornice: { h: 0.16, out: 0.18, color: brick ? BRICK : 0xcdbb9c },
    };
  },
  // The bishop's house of about 500 to 550 (H#F74, F75): brick like the church. kind "hall": three wide
  // arches side by side upstairs and a row of small windows close under the roof; "wing": two plain storeys.
  episcopium(b) {
    const f = { w: 0.16, color: BRICK }, wood = 0x75634e, hall = b.kind === "hall", gh = 3.7;
    const arch = (w, h, sill) => win(w, h, sill, { head: "arch", frame: f });
    const ground = (c) => (c.side === "front" && c.mid ? door(hall ? 1.7 : 1.2, hall ? 2.05 : 2, { head: "arch", color: wood, frame: { w: 0.24, color: STONE } }) : c.side === "back" || (hall && c.side !== "front") ? null : win(0.55, 0.6, 1.9, { fill: "barred", frame: f }));
    const storeys = [{ h: gh, bay: hall ? 4.2 : 3, opening: ground }];
    if (hall) {
      storeys.push({ h: 4.3, bay: 2.55, opening: (c) => (c.side === "front" ? (Math.abs(c.k - (c.n - 1) / 2) < 1.6 ? arch(1.75, 2, 0.75) : null) : null) });
      storeys.push({ h: b.h - gh - 4.3, bay: 2.55, opening: (c) => (c.side === "front" ? arch(0.7, 0.65, 0.4) : null) });
    } else storeys.push({ h: b.h - gh, bay: 3, opening: (c) => (c.side === "back" ? null : arch(0.95, 1.2, 0.9)) });
    return {
      finish: "brick", tint: 0xfff0e2, plinth: { h: 0.35, out: 0.08, color: STONE }, storeys, strings: [gh], stringColor: BRICK,
      roof: { kind: "gable", finish: "tile", over: 0.4, along: hall ? "z" : "x" }, cornice: { h: 0.22, out: 0.16, color: BRICK },
    };
  },
  // Byzantine: brick bands between rubble stone, plain rubble or plaster; brick arches, twin windows.
  byzantine(b, r, i) {
    if (b.kind === "refectory") {
      // one tall hall with two rows of round-headed windows, four courses of brick to four of stone
      // (H#F12, F13)
      const f = { w: 0.14, color: BRICK };
      return {
        finish: "bands", tint: 0xfff6ea, plinth: { h: 0.4, out: 0.1, color: 0xa79b88 },
        storeys: [
          { h: b.h * 0.55, bay: 2.9, opening: (c) => (c.side === "front" && c.k === 1 ? door(1.5, 1.9, { head: "arch", frame: f }) : win(0.8, 1.3, 1.5, { head: "arch", frame: f })) },
          { h: b.h * 0.45, bay: 2.9, opening: () => win(0.7, 0.9, 0.7, { head: "arch", frame: f }) },
        ],
        roof: { kind: "gable", finish: "tile", over: 0.35 }, cornice: { h: 0.22, out: 0.14, color: BRICK },
      };
    }
    if (b.kind === "cells") {
      // a row of cells against the enclosure: a door and a small window each (H#F11, the present state
      // of Hosios Loukas; the front is a guess)
      const f = { w: 0.12, color: BRICK }, wood = 0x6a5139;
      return {
        finish: i % 2 ? "rubble" : "mixtum", tint: 0xf6ead8,
        storeys: [
          { h: b.h * 0.5, bay: 2.3, opening: (c) => (c.side !== "front" ? null : c.k % 2 ? win(0.5, 0.55, 1.35, { head: "arch", frame: f }) : door(0.95, 1.6, { head: "arch", color: wood, frame: f })) },
          { h: b.h * 0.5, bay: 2.3, opening: (c) => (c.side === "back" || (c.side === "end" && !c.mid) ? null : win(0.5, 0.65, 0.95, { head: "arch", frame: f, fill: r() < 0.3 ? "shut" : "open", color: wood })) },
        ],
        strings: [b.h * 0.5], stringColor: BRICK, chimneys: 2,
        roof: { kind: "gable", finish: "tile", over: 0.35 }, cornice: { h: 0.2, out: 0.12, color: BRICK },
      };
    }
    const finish = ["mixtum", "rubble", "plaster", "mixtum"][i % 4];
    const frame = { w: 0.16, color: BRICK };
    const tint = finish === "plaster" ? pick([0xeedfc4, 0xe8c9ab, 0xf1e8d8], r()) : pick([0xffffff, 0xf3e6d6], r());
    const gh = b.h * 0.5, twin = i % 3 !== 1;
    return {
      finish, tint, plinth: { h: 0.5, out: 0.1, color: 0xa79b88 },
      storeys: [
        { h: gh, bay: 3.4, opening: (c) => (c.side === "front" && c.mid ? door(1.3, 1.75, { head: "arch", frame }) : r() < 0.45 ? win(0.32, 0.75, 1.4, { head: "arch", frame: { w: 0.12, color: BRICK } }) : null) },
        { h: b.h - gh, bay: 3.4, opening: (c) => (c.side !== "end" || c.mid || r() < 0.5 ? (twin ? win(1.3, 0.8, 0.75, { head: "arch", fill: "bifora", frame }) : win(0.75, 0.95, 0.75, { head: "arch", frame })) : null) },
      ],
      strings: finish === "plaster" ? [gh] : [], stringColor: BRICK,
      roof: { kind: b.w > 20 || i % 2 ? "hip" : "gable", finish: "tile", over: 0.35 },
      cornice: { h: 0.22, out: 0.14, color: BRICK },
    };
  },
  // Abbey and palace buildings in stone: ashlar, rubble or limewashed, with flat buttresses. kind:
  // "hall" (one tall room), "gate" (a tower), "barn" (few openings, a cart door), "farm" (timber
  // posts and daub under thatch).
  abbey(b, r, i) {
    if (b.kind === "farm") {
      const wood = pick([0x6a5139, 0x77664f, 0x584430], r());
      return {
        finish: i % 2 ? "daub" : "boards", tint: i % 2 ? pick([0xf0e2c6, 0xe3d0ae], r()) : 0x9a8468,
        storeys: [{ h: b.h, bay: 3.2, opening: (c) => (c.side === "front" && c.mid ? door(1.5, 2.1, { color: wood, frame: { w: 0.16, color: OAK } }) : r() < 0.45 ? win(0.6, 0.5, 1.5, { fill: r() < 0.5 ? "shut" : "open", color: wood, frame: { w: 0.1, color: OAK } }) : null) }],
        posts: { w: 0.26, out: 0.07, color: OAK, bay: 3.2 },
        roof: { kind: "gable", finish: "thatch", over: 0.6, thick: 0.35 }, roofH: Math.max(b.roofH, Math.min(b.w, b.d) * 0.55),
      };
    }
    if (b.kind === "service") {
      // most houses of a Carolingian estate were wooden (H#F19); the framing is a guess
      const wood = 0x5a4632;
      return {
        finish: "daub", tint: pick([0xf3e7cf, 0xe8d8b8, 0xefe0c4], r()), plinth: { h: 0.4, out: 0.11, color: 0xa1978a },
        storeys: [
          { h: b.h * 0.52, framed: true, bay: 3.1, opening: (c) => (c.side === "front" && c.mid ? door(1.5, 2.1, { color: wood, frame: { w: 0.16, color: wood } }) : r() < 0.4 ? win(0.7, 0.6, 1.4, { fill: r() < 0.5 ? "shut" : "open", color: 0x77664f, frame: { w: 0.1, color: wood } }) : null) },
          { h: b.h * 0.48, framed: true, bay: 3.1, opening: (c) => (r() < 0.55 && c.side !== "back" ? win(0.75, 0.7, 0.95, { fill: r() < 0.4 ? "shut" : "open", color: 0x77664f, frame: { w: 0.1, color: wood } }) : null) },
        ],
        timber: { color: wood }, roof: { kind: "gable", finish: i % 2 ? "shingle" : "thatch", over: 0.6, thick: i % 2 ? 0 : 0.3 },
        roofH: Math.max(b.roofH, Math.min(b.w, b.d) * 0.5),
      };
    }
    if (b.kind === "porch") {
      // the gallery's porch, its main way in (H#F16)
      const f = { w: 0.35, color: 0xc9bea5 };
      return {
        finish: "ashlar", tint: 0xf3e8d3, plinth: { h: 0.55, out: 0.12, color: 0xb3a88f },
        storeys: [
          { h: b.h * 0.58, bay: 9, opening: (c) => (c.side === "front" ? door(2.8, 2.4, { head: "arch", fill: "open", depth: 3.4, back: 0x6f6350, frame: f }) : null) },
          { h: b.h * 0.42, bay: 3, opening: (c) => (c.side === "back" ? null : win(1.2, 1.1, 0.9, { head: "arch", fill: "bifora", frame: { w: 0.18, color: f.color } })) },
        ],
        strings: [b.h * 0.58], stringColor: 0xc4b99f, roof: { kind: "gable", finish: "tile_flat", over: 0.35, along: "x" },
        roofH: b.roofH, cornice: { h: 0.2, out: 0.12, color: 0xc4b99f },
      };
    }
    if (b.kind === "gallery") {
      // the two-storey covered passage between hall and chapel (H#F16)
      const f = { w: 0.18, color: 0xc9bea5 };
      return {
        finish: "ashlar", tint: 0xf3e8d3, plinth: { h: 0.55, out: 0.12, color: 0xb3a88f },
        storeys: [
          { h: b.h * 0.5, bay: 3.2, opening: (c) => (c.side !== "end" ? null : c.mid ? door(1.7, 1.7, { head: "arch", frame: f }) : win(1.5, 1.3, 0.9, { head: "arch", frame: f })) },
          { h: b.h * 0.5, bay: 3.2, opening: (c) => (c.side !== "end" ? null : win(1.3, 1, 0.8, { head: "arch", fill: "bifora", frame: f })) },
        ],
        strings: [b.h * 0.5], stringColor: 0xc4b99f, roof: { kind: "gable", finish: "tile_flat", over: 0.35 },
        roofH: b.roofH, cornice: { h: 0.2, out: 0.12, color: 0xc4b99f },
      };
    }
    const finish = b.kind === "hall" ? "ashlar" : b.kind === "barn" ? "rubble" : ["ashlar", "rubble", "limewash"][i % 3];
    const tint = pick(finish === "limewash" ? [0xf5efe0, 0xefe4cc] : [0xf6ecd8, 0xe9ddc3, 0xf0e2ca], r());
    const dressed = { w: 0.2, color: finish === "ashlar" ? 0xc9bea5 : 0xd0c4aa };
    const portal = (c) => (c.side === "front" && c.mid ? door(1.5, 1.9, { head: "arch", frame: { w: 0.3, color: 0xc9bea5 } }) : null);
    const slit = (sill) => win(0.28, 0.85, sill, { head: "arch", frame: { w: 0.14, color: dressed.color } });
    let storeys;
    if (b.kind === "hall") {
      storeys = [
        { h: b.h * 0.42, bay: 4.6, opening: (c) => portal(c) ?? win(0.6, 1.3, 2.6, { head: "arch", frame: dressed }) },
        { h: b.h * 0.58, bay: 4.6, opening: () => win(1.5, 3.4, 1.5, { head: "arch", frame: dressed }) },
      ];
    } else if (b.kind === "barn") {
      storeys = [{ h: b.h, bay: 4, opening: (c) => (c.side === "front" && c.mid ? door(2.7, 2.5, { head: "segment", frame: dressed }) : slit(b.h * 0.45)) }];
    } else if (b.kind === "gate") {
      storeys = [{ h: b.h * 0.5, bay: 6, opening: (c) => (c.side === "front" ? door(1.1, 1.8, { head: "arch", frame: dressed }) : slit(1.6)) }, { h: b.h * 0.5, bay: 6, opening: () => win(1.3, 0.95, 0.9, { head: "arch", fill: "bifora", frame: dressed }) }];
    } else {
      const twin = i % 2 === 0;
      storeys = [
        { h: b.h * 0.5, bay: 3.6, opening: (c) => portal(c) ?? (r() < 0.6 ? slit(1.5) : null) },
        { h: b.h * 0.5, bay: 3.6, opening: (c) => (c.side === "back" && r() < 0.4 ? slit(1) : twin ? win(1.25, 0.85, 0.85, { head: "arch", fill: "bifora", frame: dressed }) : win(0.7, 1.15, 0.8, { head: "arch", frame: dressed })) },
      ];
    }
    return {
      finish, tint, storeys, plinth: { h: 0.55, out: 0.12, color: 0xb3a88f },
      strings: b.kind === "hall" ? [b.h * 0.42] : finish === "ashlar" && storeys.length > 1 ? [b.h * 0.5] : [], stringColor: 0xc4b99f,
      posts: finish === "limewash" ? null : { w: 0.6, out: 0.16, color: 0xc2b698, bay: storeys[0].bay },
      quoins: finish === "limewash" ? { color: 0xc9bea5 } : null,
      roof: { kind: b.kind === "gate" ? "hip" : "gable", finish: b.kind === "hall" ? "shingle" : pick(["tile_flat", "shingle", "tile_flat"], (i % 3) / 3), over: 0.35 },
      roofH: b.kind === "gate" ? b.roofH : Math.max(b.roofH, Math.min(b.w, b.d) * 0.36),
      cornice: { h: 0.2, out: 0.12, color: 0xc4b99f },
    };
  },
  // Florentine palazzi of brown stone, rough below and smoother with each storey (H#F45, F47), a few
  // fronts in black and grey-white sgraffito (F48) and plain plastered houses between them; shops on
  // the street and, on one, an open corner loggia (F50). kind "grand": the piazza's own palaces.
  palazzo(b, r, i) {
    const grand = b.kind === "grand", v = b.look ?? i % 3; // 0: stone, 1: plaster, 2: sgraffito
    const gh = Math.min(4.4, b.h * 0.38), up = (b.h - gh) / 2;
    const tint = v === 0 ? pick([0xdabf92, 0xcfb084, 0xe0c9a0], r()) : v === 1 ? pick([0xefdfc0, 0xe6cfa6, 0xf1e7d2], r()) : 0xe2dbcc;
    const frame = { w: 0.2, color: v === 0 ? 0xb89d74 : PIETRA };
    const wood = pick([0x6a5a48, 0x73604c], r());
    const piano = grand ? win(1.45, 1.35, 0.9, { head: "arch", fill: "bifora", frame }) : win(1.05, 1.35, 0.85, { head: "arch", frame });
    const attic = grand ? win(1.3, 1.2, 0.8, { head: "arch", fill: "bifora", frame }) : win(0.95, 1.1, 0.8, { frame: { w: 0.14, color: frame.color } });
    const shut = (o, share) => (o.fill === "open" && r() < share ? { ...o, fill: "shut", color: wood } : o);
    const stoneGround = v !== 1 || grand, big = { w: 0.3, color: frame.color };
    const loggia = win(2.5, gh - 2.1, 0, { head: "arch", frame: big, fill: "open", depth: 3, back: 0x75634a });
    const ground = (c) => {
      const corner = c.side === "front" ? (b.corner === "last" ? c.k >= c.n - 2 : c.k <= 1) : c.side === "end" && c.near && c.toward === b.corner;
      if (b.corner && corner) return loggia;
      if (c.side === "front" && c.mid) return door(1.9, gh * 0.54, { head: "arch", color: wood, frame: { w: 0.32, color: frame.color } });
      if (c.side === "front" && grand) return win(2.1, gh - 2.0, 0, { head: "arch", frame: big, fill: "shop", depth: 1.4, back: 0x5a4a38, canopy: r() < 0.4 ? "cloth" : 0 });
      return win(0.75, 0.7, gh * 0.45, { fill: "barred", frame: { w: 0.16, color: frame.color } });
    };
    return {
      finish: v === 0 ? "ashlar" : v === 1 ? "plaster" : "sgraffito", tint,
      storeys: [
        { h: gh, finish: stoneGround ? "rustic" : null, tint: stoneGround ? (v === 0 ? tint : 0xcdb48c) : tint, bay: 3.6, opening: ground },
        { h: up, bay: 3.6, opening: (c) => (c.side === "back" && r() < 0.3 ? null : shut(piano, 0.25)) },
        { h: up, finish: v === 0 ? "smooth" : null, bay: 3.6, opening: (c) => (c.side === "back" && r() < 0.3 ? null : shut(attic, 0.35)) },
      ],
      plinth: { h: 0.4, out: 0.2, color: v === 0 ? 0xa99273 : STONE }, strings: [gh, gh + up], stringColor: frame.color,
      quoins: v === 1 ? { color: PIETRA } : null,
      cornice: { h: 0.5, out: grand ? 0.6 : 0.35, color: v === 0 ? 0xb89d74 : PIETRA, steps: 2 },
      roof: { kind: "hip", finish: "tile", over: grand ? 0.95 : 0.6 }, chimneys: 1 + (i % 2),
    };
  },
  // Roman Baroque: stucco in ivory and travertine tones, some in brick red, light blue-grey or ochre
  // (H#F56 for the ivory, in one courtyard; the others are debated) with travertine trim, pedimented windows on the main floor, small
  // square ones under the cornice.
  palazzo_roman(b, r, i) {
    const v = i % 3, gh = 4.6, top = Math.min(2.3, b.h * 0.16), up = b.h - gh - top;
    const two = up > 7.6, tint = pick([0xf0e6d2, 0xe6d8bd, 0xc98a72, 0xf2ead9, 0xc9cfd2, 0xe6c892], ((i * 5) % 6) / 6 + r() * 0.1);
    const frame = { w: 0.2, color: TRAVERTINE }, wood = pick([0x5d4a38, 0x6d7466, 0x59646a], r());
    const main = (hood) => (c) => {
      if (c.side === "back" && r() < 0.25) return null;
      const h = v === 1 ? "flat" : v === 2 ? "triangle" : c.k % 2 ? "segment" : "triangle";
      return win(1.2, 2, 0.95, { frame, hood: hood && c.side !== "back" ? h : 0, ...(r() < 0.25 ? { fill: "shut", color: wood } : { fill: "glazed", leaves: v === 1 && r() < 0.7 ? wood : 0 }) });
    };
    const storeys = [
      { h: gh, finish: v === 1 ? null : "rustic", tint: v === 1 ? tint : 0xe6dccb, bay: 3.7, opening: (c) => (c.side === "front" && c.mid ? door(2.2, 2.5, { head: "arch", color: wood, frame: { w: 0.42, color: TRAVERTINE } }) : win(1, 1.1, 1.75, { fill: "barred", frame })) },
      ...(two ? [{ h: up / 2, bay: 3.7, opening: main(true) }, { h: up / 2, bay: 3.7, opening: main(false) }] : [{ h: up, bay: 3.7, opening: main(true) }]),
      { h: top, bay: 3.7, opening: () => win(0.95, 0.8, 0.45, { frame: { w: 0.14, color: TRAVERTINE }, fill: "glazed" }) },
    ];
    return {
      finish: "plaster", tint, storeys, plinth: { h: 0.7, out: 0.16, color: TRAVERTINE },
      strings: two ? [gh, gh + up / 2] : [gh], stringColor: TRAVERTINE, quoins: { color: TRAVERTINE },
      cornice: { h: 0.6, out: 0.55, color: TRAVERTINE, steps: 2 },
      roof: { kind: "hip", finish: "tile", over: 0.75 }, chimneys: 2,
    };
  },
  // The order's house beside the Baroque church (H#F76 to F78): plain brick with rough stone corners and one
  // string course, large windows below, a low storey of small square ones, one tall storey above. kind
  // "arches": its court side opens in a row of arches.
  order_house(b) {
    const gh = 5, mezz = 2.7, bay = 3.7, wood = 0x5d4a38, frame = { w: 0.2, color: TRAVERTINE };
    const ground = (c) => {
      if (c.side === "back" && b.kind === "arches") return win(2.5, 2.35, 0, { head: "arch", frame: { w: 0.26, color: TRAVERTINE }, fill: "open", depth: 2.8, back: 0x9c8e78 });
      if (c.mid && (c.side === "back" || (c.side === "front" && c.n > 5))) return door(1.9, 2.7, { head: "arch", color: wood, frame: { w: 0.4, color: TRAVERTINE } });
      return win(1.15, 1.6, 1.7, { fill: "barred", frame });
    };
    return {
      finish: "brick", tint: 0xe9cdb8, plinth: { h: 0.7, out: 0.14, color: TRAVERTINE },
      storeys: [
        { h: gh, bay, opening: ground },
        { h: mezz, bay, opening: () => win(0.9, 0.9, 0.9, { fill: "glazed", frame: { w: 0.14, color: TRAVERTINE } }) },
        { h: b.h - gh - mezz, bay, opening: () => win(1.2, 2.1, 1.3, { fill: "glazed", frame }) },
      ],
      strings: [gh], stringColor: TRAVERTINE, quoins: { color: TRAVERTINE }, cornice: { h: 0.5, out: 0.45, color: TRAVERTINE, steps: 2 },
      roof: { kind: b.x1 - b.x0 > 20 ? "hip" : "gable", finish: "tile", over: 0.65, along: b.x1 - b.x0 > 20 ? "x" : "z", lift: 0.25 }, ends: b.ends, chimneys: b.x1 - b.x0 > 20 ? 2 : 0,
    };
  },
  // One side of a planned square about 1800 to 1830: every house behind the same pale stone front, an
  // arcade at street level, three storeys of regular windows with an iron-railed balcony line at the
  // first (research/periods/neoclassical.md F44, the rue de Rivoli's prescribed facade), a slate roof.
  // Nothing varies from house to house: the uniform front is the point.
  uniform_square(b) {
    const stone = 0xe9dfc8, frame = { w: 0.16, color: 0xdcd1b8 }, gh = 5.0, up = (b.h - gh) / 3, bay = 3.3;
    const w = (h, sill, hood) => (c) => win(1.2, h, sill, { fill: "glazed", frame, hood: hood && c.side === "front" ? "flat" : 0 });
    return {
      finish: "smooth", tint: stone,
      storeys: [
        { h: gh, finish: "rustic", tint: 0xe2d7be, bay, opening: (c) => (c.side === "back" ? win(1.1, 1.6, 1.2, { fill: "glazed", frame }) : win(2.1, 2.9, 0, { head: "arch", fill: "open", depth: 2.6, back: 0x9c9078, frame: { w: 0.18, color: 0xdcd1b8 } })) },
        { h: up, bay, opening: w(2.15, 0.45, true) },
        { h: up, bay, opening: w(1.8, 0.75, false) },
        { h: up, bay, opening: w(1.45, 0.85, false) },
      ],
      plinth: { h: 0.35, out: 0.08, color: 0xc4b99f }, strings: [gh, gh + up, gh + 2 * up], stringColor: 0xdcd1b8,
      cornice: { h: 0.6, out: 0.55, color: 0xdcd1b8, steps: 2 },
      roof: { kind: "hip", finish: "tile_town", tint: 0x7d838b, over: 0.5 }, chimneys: 3,
    };
  },
  // Monastery ranges in limewashed brick: massive plain walls and small windows without frames
  // (H#F61). kind "cells": two storeys of cells against the wall (F59).
  rus_stone(b, r, i) {
    const cells = b.kind === "cells", gh = b.h * 0.5, bay = cells ? 2.7 : 3.4;
    return {
      finish: "limewash", tint: 0xf7f3ea,
      storeys: [
        { h: gh, bay, opening: (c) => (c.side === "front" && (cells ? c.k % 3 === 1 : c.mid) ? door(1.15, 1.5, { head: "arch" }) : c.side !== "back" && r() < 0.75 ? win(0.45, 0.5, 1.35, { head: "arch" }) : null) },
        { h: b.h - gh, bay, opening: (c) => (cells && c.side === "back" ? null : win(0.55, 0.75, 1, { head: "arch" })) },
      ],
      strings: i % 2 ? [] : [gh], stringColor: 0xf0ebe0, chimneys: cells ? 2 : 1,
      cornice: { h: 0.24, out: 0.14, color: 0xf0ebe0, steps: 2 }, roof: { kind: b.w > 20 ? "gable" : "hip", finish: "boards", over: 0.6 },
    };
  },
  // Log houses on a raised floor, the door up a covered side stair, few small windows, carved boards
  // on some, board or thatch roofs, some without a chimney (H#F64, F65; 19th-century observation).
  log(b, r, i) {
    const trim = pick([0xcdbf9f, 0x8d7657, 0xb7b9ae], (i % 3) / 3), wood = pick([0x75634e, 0x5b6a66, 0x7d5a4a], r());
    const v = i % 3, raise = b.raise, frame = { w: 0.12, color: trim };
    return {
      finish: "log", tint: pick([0xffffff, 0xd8d2ca, 0xbfbab4, 0xe9d8bf], r()), logEnds: true,
      storeys: [
        { h: raise, bay: 20, opening: () => null },
        { h: b.h - raise, bay: 2.6, opening: (c) => {
          if (c.side === "back") return null;
          if (c.side === "end" && c.near && c.toward === "first") return door(0.95, 1.75, { color: wood, frame });
          if (c.side === "end") return null;
          return win(0.55, 0.6, 1.15, { frame, fill: r() < 0.3 ? "shut" : "open", color: wood });
        } },
      ],
      chimneys: v === 0 ? 1 : 0, carved: v !== 2 ? trim : 0,
      roof: { kind: "gable", finish: i % 3 === 2 ? "thatch" : "boards", over: 0.55, thick: i % 3 === 2 ? 0.3 : 0 }, hatch: { color: trim },
    };
  },
  // A Dutch canal house of about 1600 to 1670: a narrow front of dark brick, tall windows with pale frames and
  // shutters, a door up a step, and a gable toward the street that hides the roof's end: stepped, spouted,
  // necked or bell-shaped (protestant.md F44), with a hoisting beam at its top (F45). b.gable: which.
  canal(b, r, i) {
    const front = b.front % 2 ? b.z1 - b.z0 : b.x1 - b.x0, gh = 3.4, n = 3, up = (b.h - gh) / (n - 1 || 1);
    const pale = pick([0xd9d2c0, 0xcfc6b0, 0xe2dccd], r()), wood = pick([0x3f5a48, 0x7a3b30, 0x4a5a63, 0x5a4632], r());
    const frame = { w: 0.11, color: pale }, bay = front / (front > 6.4 ? 3 : 2);
    const pane = (h, sill) => win(Math.min(1.15, bay - 0.75), h, sill, { fill: "glazed", frame });
    const at = i % 2 ? 0 : -1; // the door stands at one end of the front
    const storeys = [{ h: gh, bay: (side) => (side === "front" ? bay : 3), opening: (c) => (c.side === "end" ? null : c.side === "front" && c.k === (at < 0 ? c.n - 1 : 0) ? door(1.1, 2.35, { color: wood, frame: { w: 0.16, color: pale } }) : pane(1.75, 0.95)) }];
    for (let k = 1; k < n; k++) storeys.push({ h: up, bay: (side) => (side === "front" ? bay : 3), opening: (c) => (c.side === "end" ? null : r() < 0.2 ? { ...pane(Math.min(2, up - 1.35), 0.7), fill: "shut", color: wood } : pane(Math.min(2, up - 1.35), 0.7)) });
    return {
      finish: "brick", tint: pick([0x9c8478, 0x7d6c64, 0xb09a88, 0x8d7466, 0x6f625c, 0xc0ac98, 0xa87f6c], r()), storeys,
      plinth: { h: 0.45, out: 0.05, color: 0x8b8a86 }, strings: i % 3 === 0 ? [gh, gh + up] : [gh], stringColor: pale,
      roof: { kind: "gable", finish: i % 3 === 1 ? "tile_town" : "tile_flat", tint: i % 3 === 1 ? 0x7d848e : 0xc98a70, over: 0.02, along: b.front % 2 ? "x" : "z" },
      frontGable: { kind: ["step", "spout", "neck", "bell"][b.gable ?? i % 4], trim: pale, wood }, chimneys: 1, hatch: { color: pale },
    };
  },
  // Gothic town house about 1250: a stone ground floor of 3 to 4 m (H#F34) with a shop behind one wide
  // arch, a low counter wall and a lean-to canopy (F31 to F33), or a door and barred windows; timber
  // storeys above, some stepping out over the street (F39, F40; how far is a guess), with wide windows
  // in groups on the first floor (F43), and some frames painted (F38, described for the 12th century).
  // stone: built of stone throughout, with chimneys on the side walls (F42).
  timber(b, r, i) {
    const gh = Math.min(3.4, b.h * 0.42), rest = b.h - gh, n = Math.max(1, Math.round(rest / 2.9)), up = rest / n;
    const [wood, panel] = pick([[0x4a3828, 0xf2e8d5], [0x57432f, 0xead9b8], [0x2e2723, 0xcdb072], [0x4a3828, 0xe9decb], [0x6e4030, 0xece3d3], [0x52402f, 0xf0dfc8], [0x2e2723, 0xa4685a], [0x4d3b2a, 0xf1e6d0]], (i % 8) / 8);
    const boards = pick([0x75634e, 0x6a5139, 0x7f6a50], r()), dressed = { w: 0.2, color: 0xc9bea5 };
    const jut = b.stone || i % 4 === 3 ? 0 : 0.32 + r() * 0.16;
    const frame = { w: 0.12, color: wood };
    const front = b.front % 2 ? b.z1 - b.z0 : b.x1 - b.x0, shopBay = front > 8.6 ? front / 2 : front;
    const ground = (c) => {
      if (c.side === "front") {
        if (!b.shop) return c.mid ? door(1.35, 1.75, { head: "arch", color: boards, frame: dressed }) : win(0.8, 0.8, 1.35, { fill: "barred", frame: { w: 0.14, color: dressed.color } });
        if (c.n === 1 || c.k !== i % 2) return win(Math.min(3.6, front - 1.6), 1.75, 0, { head: "segment", bow: 0.26, fill: "shop", frame: dressed, depth: 1.5, back: 0x4a3c2c, canopy: "lean", color: boards });
        return door(1.15, 1.75, { head: "arch", color: boards, frame: dressed });
      }
      if (c.side === "back" && c.mid) return door(1.1, 1.8, { color: boards, frame: { w: 0.16, color: dressed.color } });
      return r() < 0.35 ? win(0.5, 0.6, 1.7, { fill: "barred", frame: { w: 0.12, color: dressed.color } }) : null;
    };
    const small = (s) => win(0.62, Math.min(0.95, s - 1.5), 1.05, { frame, ...(r() < 0.35 ? { fill: "shut", color: boards } : { leaves: boards }) });
    const upper = (k) => (c) => {
      if (b.stone) return c.side === "back" && r() < 0.5 ? null : win(1.5, Math.min(1.15, up - 1.95), 0.85, { head: "arch", fill: "bifora", frame: dressed });
      if (c.side === "front") return k === 0 ? win(c.w - 1.0, Math.min(1.25, up - 1.35), 0.95, { fill: "lights", lights: c.w > 2.8 ? 4 : 3, frame }) : r() < 0.8 ? small(up) : null;
      return r() < (c.side === "back" ? 0.4 : 0.2) ? small(up) : null;
    };
    const storeys = [{ h: gh, finish: i % 3 === 1 ? "ashlar" : "rubble", tint: 0xefe5d2, bay: (side) => (side === "front" ? (b.shop ? shopBay : 3.2) : 3.4), opening: ground }];
    for (let k = 0; k < n; k++) storeys.push({ h: up, framed: !b.stone, jetty: k < 2 ? jut : 0, bay: (side) => (side === "front" ? (k === 0 ? 3.4 : 2.5) : 2.6), opening: upper(k) });
    return {
      finish: b.stone ? "ashlar" : "plaster", tint: b.stone ? pick([0xf4ead6, 0xe9dcc2], r()) : panel, storeys,
      timber: b.stone ? null : { color: wood }, sideChimneys: b.stone,
      strings: b.stone ? [gh, ...(n > 1 ? [gh + up] : [])] : [], stringColor: dressed.color,
      cornice: b.stone ? { h: 0.2, out: 0.14, color: dressed.color } : null,
      roof: { kind: "gable", finish: "tile_town", tint: TOWN_ROOFS[(i * 5 + (i >> 1)) % TOWN_ROOFS.length], over: 0.4, along: b.rot ? "z" : "x" }, hatch: { color: wood },
    };
  },
  // The canons' houses beside a Gothic cathedral, two storeys of dressed stone (H#F66, F67; stone as at F35 and
  // F42). kind "hall": the great house, tall twin windows lighting its hall upstairs; "house"; "stable": a
  // lower rubble range with cart doors and a hay door.
  canon(b, r, i) {
    const dressed = { w: 0.2, color: 0xcdc2a8 }, wood = 0x6a5139, stable = b.kind === "stable", hall = b.kind === "hall";
    const gh = stable ? b.h * 0.6 : b.h * 0.45, up = b.h - gh;
    const ground = (c) => {
      if (stable) return c.side === "front" ? (c.k % 2 ? door(1.1, 1.7, { head: "arch", color: wood, frame: dressed }) : door(2.2, 1.8, { head: "segment", color: wood, frame: dressed })) : null;
      if (c.side === "front" && c.mid) return door(1.5, 1.75, { head: "arch", color: wood, frame: { w: 0.3, color: dressed.color } });
      return c.side === "front" ? win(0.9, 0.95, 1.35, { fill: "barred", frame: dressed }) : r() < 0.4 ? win(0.4, 0.8, 1.6, { fill: "barred", frame: { w: 0.14, color: dressed.color } }) : null;
    };
    const upper = (c) => {
      if (stable) return c.side === "front" && c.k % 2 === 0 ? win(0.8, 0.8, 0.6, { fill: "shut", color: wood, frame: { w: 0.14, color: dressed.color } }) : null;
      if (c.side === "back" && c.k % 2) return null;
      return win(hall ? 1.75 : 1.4, up - (hall ? 2.5 : 2.4), 0.8, { head: "arch", fill: "bifora", frame: dressed });
    };
    return {
      finish: stable ? "rubble" : "ashlar", tint: hall ? 0xf4ead6 : 0xeadfc8, plinth: { h: 0.5, out: 0.1, color: 0xb3a88f },
      storeys: [{ h: gh, bay: 3.2, opening: ground }, { h: up, bay: hall ? 3.8 : 3.4, opening: upper }],
      strings: stable ? [] : [gh], stringColor: dressed.color, cornice: { h: 0.2, out: 0.14, color: dressed.color },
      chimneys: stable ? 0 : 2, sideChimneys: false, hatch: { color: dressed.color },
      roof: { kind: "gable", finish: "tile_town", tint: [0xb08a78, 0xa08069, 0x8f867a][i % 3], over: 0.35 },
    };
  },
  // The canons' house round the Renaissance cloister: plain pale plaster, doors and small windows in grey
  // stone frames to each room below and above (the frames after H#F70; the rest is a guess).
  canonica(b, r) {
    const frame = { w: 0.18, color: PIETRA }, wood = 0x6a5a48, C = TUNING.surroundings.canonsCloister, gh = C.floor;
    const small = (sill) => win(0.8, 1.15, sill, { frame, ...(r() < 0.3 ? { fill: "shut", color: wood } : {}) });
    return {
      finish: "plaster", tint: 0xf3ead6, plinth: { h: 0.35, out: 0.06, color: PIETRA },
      storeys: [
        { h: gh, bay: 3.2, opening: (c) => (c.side === "front" ? (c.k % 2 ? door(1.1, 2.3, { color: wood, frame }) : small(1.6)) : r() < 0.6 ? win(0.7, 0.8, 2.2, { fill: "barred", frame }) : null) },
        { h: b.h - gh, bay: 3.2, opening: (c) => (c.side === "front" && c.k % 2 ? door(1, 2.05, { color: wood, frame }) : small(1.15)) },
      ],
      cornice: { h: 0.3, out: 0.3, color: PIETRA, steps: 2 }, chimneys: 2, roof: { kind: "hip", finish: "tile", over: 0.6 },
    };
  },
  // Post-war housing: plain blocks of flats, storeys of equal height with wide windows and rows of
  // balconies toward the road, blank end walls, flat roofs (H#F37, F38). kind "hall": the parish hall,
  // one low storey (F32); "house": a small house of one or two storeys; "priest": the priest's house in the
  // hall's brick, the parish office by the door and a balcony over the garden (H#F79, F80; its look is ours).
  flats(b, r, i) {
    const white = 0xe9e7e0, panel = pick([0xc9a13a, 0x5d7f96, 0xb4553a, 0x7f927a], (i % 4) / 4 + 0.1);
    const roof = { kind: "flat", over: 0.25 };
    const pane = () => pick([0x3a474f, 0x2f3a42, 0x46525a, 0x9a978c], r() ** 1.3); // glass by day, here and there a drawn curtain
    if (b.kind === "hall") {
      return {
        finish: "brick", tint: 0xe2c6b4, storeys: [{ h: b.h, bay: 3.4, opening: (c) => (c.side === "end" ? null : c.side === "front" && c.mid ? door(1.8, 2.3, { fill: "glazed", pane: pane(), frame: { w: 0.08, color: white } }) : win(2.6, 1.6, 0.8, { fill: "glazed", pane: pane(), frame: { w: 0.08, color: white } })) }],
        roof,
      };
    }
    if (b.kind === "priest") {
      const f = { w: 0.07, color: white }, glass = (w, h, sill) => win(w, h, sill, { fill: "glazed", pane: 0x3a474f, frame: f });
      const ground = (c) => {
        if (c.side === "front") return c.k === 0 ? door(1.1, 2.15, { color: 0x5b5f60, frame: f }) : c.k === 1 ? glass(2.4, 1.45, 0.85) : glass(1.2, 0.7, 1.6);
        return c.side === "back" ? glass(2.5, 2.15, 0.12) : c.mid ? glass(1.1, 1.2, 1) : null;
      };
      const upper = (c) => (c.side === "back" ? (c.k === 1 ? win(2.4, 2.15, 0.12, { fill: "balcony", pane: 0x3a474f, panel: 0xc4c1b8 }) : glass(1.9, 1.3, 0.95)) : c.side === "front" ? glass(c.k === 0 ? 0.9 : 1.9, 1.25, 0.95) : null);
      return { finish: "brick", tint: 0xe2c6b4, plinth: { h: 0.3, out: 0.03, color: 0x8d8c88 }, storeys: [{ h: b.h / 2, bay: 3.6, opening: ground }, { h: b.h / 2, bay: 3.6, opening: upper }], roof };
    }
    if (b.kind === "house") {
      const n = b.h > 4 ? 2 : 1, h = b.h / n;
      return {
        finish: i % 2 ? "brick" : "plaster", tint: i % 2 ? 0xe8cdbb : 0xf4f1e9, storeys: Array.from({ length: n }, (_, s) => ({ h, bay: 3.4, opening: (c) => (s === 0 && c.side === "front" && c.mid ? door(1, 2.05, { color: panel }) : c.side === "end" ? (c.mid ? win(0.9, 1.1, 1, { fill: "glazed", pane: pane() }) : null) : win(1.9, 1.25, 0.95, { fill: "glazed", pane: pane(), frame: { w: 0.06, color: white } })) })),
        roof,
      };
    }
    const n = Math.round(b.h / 2.85), h = b.h / n, brick = i % 3 === 1;
    const flat = (s) => (c) => {
      if (c.side === "end") return c.mid && b.kind !== "tower" ? null : b.kind === "tower" ? win(1.9, 1.35, 0.95, { fill: "glazed", pane: pane(), frame: { w: 0.06, color: white } }) : null;
      if (s === 0 && c.k % 5 === 2 && c.side === "front") return door(1.6, 2.2, { fill: "glazed", pane: pane(), frame: { w: 0.1, color: 0x5b5f60 }, canopy: 0 });
      if (c.side === "front" ? c.k % 5 === 2 : c.k % 4 === 1) return win(0.9, 1.1, 1.1, { fill: "glazed", pane: pane() }); // stair or kitchen
      if (s > 0 && c.side === "back" && c.k % 2 === 0) return win(2.2, 2.15, 0.12, { fill: "balcony", pane: pane(), panel });
      return win(2, 1.35, 0.95, { fill: "glazed", pane: pane(), frame: { w: 0.06, color: white } });
    };
    return {
      finish: brick ? "brick" : "plaster", tint: brick ? 0xe6cbb8 : pick([0xf2efe7, 0xe6e2d6, 0xdfe3e2], r()),
      plinth: { h: 0.5, out: 0.03, color: 0x8d8c88 }, storeys: Array.from({ length: n }, (_, s) => ({ h, bay: 3.3, opening: flat(s) })), roof,
    };
  },
};

export const HOUSE_STYLES = Object.keys(RECIPES);

// The whole look of one building; i: its number among the buildings of its style. b.front: the face
// toward the street, when it is not the one toward the road along z = 0. A face: { w, cells, out }; an
// upper storey of a jettied house stands `out` in front of its ground floor, and its end walls reach
// as far forward (plan.jetty: the most, at the roof).
export function housePlan(b, i) {
  const r = mulberry32(i * 7919 + b.style.length * 101 + 13);
  const plan = { dado: null, plinth: null, strings: [], quoins: null, posts: null, cornice: null, chimneys: 0, sideChimneys: false, hatch: null, logEnds: false, timber: null, carved: 0, roofH: b.roofH, ...RECIPES[b.style](b, r, i) };
  const sizeX = b.x1 - b.x0, sizeZ = b.z1 - b.z0;
  const front = b.front ?? (b.z > 0 ? 2 : 0); // the road runs along z = 0
  plan.front = front;
  plan.jetty = plan.storeys.reduce((n, s) => n + (s.jetty ?? 0), 0);
  plan.faces = [0, 1, 2, 3].map((face) => {
    const w = face % 2 ? sizeZ : sizeX;
    const side = face === front ? "front" : face === (front + 2) % 4 ? "back" : "end";
    const low = face === (front + 1) % 4; // an end whose u runs away from the front
    const cells = [];
    let y0 = 0, out = 0;
    plan.storeys.forEach((s) => {
      out += s.jetty ?? 0;
      const uA = -w / 2 - (side === "end" && low ? out : 0), uB = w / 2 + (side === "end" && !low ? out : 0), len = uB - uA;
      const bay = typeof s.bay === "function" ? s.bay(side) : s.bay;
      const n = Math.max(1, Math.round(len / bay)), step = len / n;
      for (let k = 0; k < n; k++) {
        // toward: which end of the front this end wall stands at, in the front's own u
        let o = s.opening({ side, k, n, w: step, mid: k === n >> 1, near: side === "end" && k === (low ? 0 : n - 1), toward: low ? "last" : "first" });
        // an opening keeps clear of its cell's edges, whatever the storey's height
        if (o) {
          const room = step - 0.5 - 2 * (o.frame?.w ?? 0);
          const w1 = Math.min(o.w, room), h1 = Math.min(o.h, s.h - 0.25 - (o.frame?.w ?? 0) - o.sill - headRise({ ...o, w: w1 }));
          o = w1 > 0.2 && h1 > 0.25 ? { ...o, w: w1, h: h1 } : null;
          if (o?.leaves && step < 2 * o.w + 0.5 + 2 * (o.frame?.w ?? 0)) o.leaves = 0;
        }
        cells.push({
          u0: uA + k * step, u1: uA + (k + 1) * step, y0, y1: y0 + s.h, out: side === "front" ? out : 0, last: k === n - 1,
          framed: !!s.framed, brace: k === 0 ? 1 : k === n - 1 ? -1 : 0, finish: s.finish ?? plan.finish, tint: s.tint ?? plan.tint, opening: o,
        });
      }
      y0 += s.h;
    });
    return { w, cells, side };
  });
  return plan;
}

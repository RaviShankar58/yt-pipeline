// Overlap avoidance for the screen-space items of a map scene (labels, marker icons and captions, travellers,
// the title). Pure functions: MapScene gathers the items' boxes at keyframes, resolves them in priority
// order and interpolates the resulting offsets, so placements are stable while the camera moves.

/** Box relative to an item's position (anchor + offset). */
export type Rect = { x0: number; y0: number; x1: number; y1: number };

export type LayoutItem = {
  key: string;
  /** Lower = more important; placed first and never moved by less important items. */
  prio: number;
  /** Anchor on screen (the place on the map). */
  ax: number;
  ay: number;
  /** The item's boxes, relative to its position. */
  rects: Rect[];
  /** Preferred offset of the position from the anchor. */
  pref: [number, number];
  /** Other good offsets (e.g. the other sides of a city dot), with a small extra cost each. */
  alts?: [number, number][];
  /** Obstacle only: always at pref. */
  fixed?: boolean;
};

export type Offsets = Record<string, [number, number]>;

const area = (r: Rect) => Math.max(0, r.x1 - r.x0) * Math.max(0, r.y1 - r.y0);
const shift = (r: Rect, x: number, y: number): Rect => ({ x0: r.x0 + x, y0: r.y0 + y, x1: r.x1 + x, y1: r.y1 + y });
const inter = (a: Rect, b: Rect) =>
  Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
const bbox = (rs: Rect[]): Rect => ({
  x0: Math.min(...rs.map((r) => r.x0)), y0: Math.min(...rs.map((r) => r.y0)),
  x1: Math.max(...rs.map((r) => r.x1)), y1: Math.max(...rs.map((r) => r.y1)),
});

/**
 * Greedy placement. Items are placed in priority order; each movable item takes the candidate offset with the
 * least overlap with already placed boxes (and with the frame edges / caption band), then the least movement:
 * the preferred spot, then below / above / right / left at increasing distances (up to 1.5x its height), plus
 * spots that exactly clear each box it would hit. `prev` (the previous keyframe) adds hysteresis.
 */
export function resolve(items: LayoutItem[], frame: Rect, gap: number, prev?: Offsets): Offsets {
  const out: Offsets = {};
  const placed: Rect[] = [];
  const order = items.map((it, i) => ({ it, i })).sort((a, b) => a.it.prio - b.it.prio || a.i - b.i);
  for (const { it } of order) {
    const abs = (o: [number, number]) => it.rects.map((r) => shift(r, it.ax + o[0], it.ay + o[1]));
    if (it.fixed || !it.rects.length) {
      out[it.key] = it.pref;
      placed.push(...abs(it.pref));
      continue;
    }
    const bb = bbox(it.rects);
    const h = bb.y1 - bb.y0;
    const w = bb.x1 - bb.x0;
    const cands: { o: [number, number]; extra: number }[] = [{ o: it.pref, extra: 0 }];
    (it.alts ?? []).forEach((o, j) => cands.push({ o, extra: 6 + j * 2 }));
    const p = prev?.[it.key];
    if (p) cands.push({ o: p, extra: 0 });
    for (const f of [0.35, 0.7, 1.05, 1.5]) {
      const d = f * h;
      const dx = f * Math.max(h, w * 0.5);
      cands.push(
        { o: [it.pref[0], it.pref[1] + d], extra: 0 },
        { o: [it.pref[0], it.pref[1] - d], extra: 2 },
        { o: [it.pref[0] + dx, it.pref[1]], extra: 4 },
        { o: [it.pref[0] - dx, it.pref[1]], extra: 6 },
      );
    }
    // Spots that just clear each box the item would hit at its preferred place.
    const pa = abs(it.pref).map((r) => ({ x0: r.x0 - gap, y0: r.y0 - gap, x1: r.x1 + gap, y1: r.y1 + gap }));
    for (const P of placed) {
      if (!pa.some((r) => inter(r, P) > 0)) continue;
      const cur = shift(bb, it.ax + it.pref[0], it.ay + it.pref[1]);
      cands.push(
        { o: [it.pref[0], it.pref[1] + (P.y1 + gap - cur.y0)], extra: 0 },
        { o: [it.pref[0], it.pref[1] + (P.y0 - gap - cur.y1)], extra: 2 },
        { o: [it.pref[0] + (P.x1 + gap - cur.x0), it.pref[1]], extra: 4 },
        { o: [it.pref[0] + (P.x0 - gap - cur.x1), it.pref[1]], extra: 6 },
      );
    }
    let best = cands[0];
    let bestScore = Infinity;
    for (const c of cands) {
      const move = Math.hypot(c.o[0] - it.pref[0], c.o[1] - it.pref[1]);
      if (move > 3 * Math.max(h, 1) + gap) continue;
      const rs = abs(c.o);
      let overlap = 0;
      for (const r of rs) {
        const g = { x0: r.x0 - gap, y0: r.y0 - gap, x1: r.x1 + gap, y1: r.y1 + gap };
        for (const P of placed) overlap += inter(g, P);
        overlap += area(r) - inter(r, frame); // outside the frame or in the caption band
      }
      const hyst = p ? 0.35 * Math.hypot(c.o[0] - p[0], c.o[1] - p[1]) : 0;
      const far = move > 1.5 * h ? (move - 1.5 * h) * 3 : 0;
      const score = overlap * 4 + move + hyst + far + c.extra;
      if (score < bestScore) {
        bestScore = score;
        best = c;
      }
    }
    out[it.key] = best.o;
    placed.push(...abs(best.o));
  }
  return out;
}

// ---------------------------------------------------------------------------------------------- text size

const cache = new Map<string, number>();
let ctx: CanvasRenderingContext2D | null | undefined;

/**
 * Width in px of one line of text (Poppins via the brand font family). Uses canvas metrics once the fonts
 * are loaded (`ready`), else a Poppins-like estimate. letterSpacing in em, added per character as CSS does.
 */
export function textWidth(text: string, family: string, weight: number, px: number, opts: {
  italic?: boolean; letterSpacing?: number; upper?: boolean; ready: boolean;
}): number {
  const s = opts.upper ? text.toUpperCase() : text;
  const ls = (opts.letterSpacing ?? 0) * px * s.length;
  const key = `${opts.italic ? "i" : "n"}|${weight}|${family}|${s}`;
  if (opts.ready) {
    const hit = cache.get(key);
    if (hit !== undefined) return hit * px + ls;
    if (ctx === undefined) ctx = typeof document !== "undefined" ? document.createElement("canvas").getContext("2d") : null;
    if (ctx) {
      ctx.font = `${opts.italic ? "italic " : ""}${weight} 100px ${family}`;
      const em = ctx.measureText(s).width / 100;
      cache.set(key, em);
      return em * px + ls;
    }
  }
  const avg = opts.upper ? 0.72 : 0.6;
  return s.length * avg * px * (weight >= 700 ? 1.04 : 1) + ls;
}

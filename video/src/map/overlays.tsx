// Map-attached vector layers, drawn in world units inside one screen-sized SVG whose <g> carries the camera
// transform. Path data is memoised; per frame only transforms, opacities, dash offsets and the route's
// partial polyline change. Widths and blurs that should look the same at any zoom are divided by cam.k.
import React, { useMemo } from "react";
import { spring } from "remotion";
import { Cam, clamp01, kmToWorld, LonLat, project, visibleCopies, worldPath } from "./geo";
import { mix, rng, sid } from "./util";
import type { MapGlow, MapRoute, MapStreak } from "./MapScene";

export type Pt = [number, number];
type Bounds = [Pt, Pt];

const easeOut3 = (p: number) => 1 - Math.pow(1 - clamp01(p), 3);
const easeInOut = (p: number) => {
  const x = clamp01(p);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};

// ---------------------------------------------------------------------------------------------- regions

export type RegionGeom = { d: string; b: Bounds; c: Pt; r: number };

/** World-space path, bounds, label point (Natural Earth LABEL_X/Y when one feature) and size of a GeoJSON. */
export function regionGeom(data: any): RegionGeom | null {
  if (!data) return null;
  const d = worldPath(data) ?? "";
  if (!d) return null;
  const b = worldPath.bounds(data) as Bounds;
  const feats = data.type === "FeatureCollection" ? data.features : [data];
  const pr = feats.length === 1 ? feats[0]?.properties : null;
  const c: Pt =
    pr && pr.LABEL_X != null && pr.LABEL_Y != null
      ? project([pr.LABEL_X, pr.LABEL_Y])
      : (worldPath.centroid(data) as Pt);
  return { d, b, c, r: Math.hypot(b[1][0] - b[0][0], b[1][1] - b[0][1]) / 2 };
}

export const RegionShape: React.FC<{
  uid: string; id: string; geom: RegionGeom; color: string; at: number; outline: boolean; cam: Cam; t: number;
  night?: boolean;
}> = ({ uid, id, geom, color, at, outline, cam, t, night }) => {
  if (t < at) return null;
  const p = clamp01((t - at) / 1.0);
  const e = easeOut3(p);
  const k = cam.k;
  const key = `${uid}-rg-${sid(id)}`;
  const sigma = 16 / k;
  const m = sigma * 4;
  const [[x0, y0], [x1, y1]] = geom.b;
  const fr = { x: x0 - m, y: y0 - m, width: x1 - x0 + 2 * m, height: y1 - y0 + 2 * m };
  const copies = visibleCopies(cam, x0 - m, x1 + m);
  if (!copies.length) return null;
  const breathe = 0.86 + 0.14 * Math.sin((t - at) * 2.4);
  const light = mix(color, "#ffffff", 0.55);
  const revealing = p < 1;
  const R = geom.r * (0.1 + 1.25 * e) + m;
  return (
    <g opacity={Math.min(1, p * 2.5)}>
      <defs>
        <filter id={`${key}-b`} filterUnits="userSpaceOnUse" {...fr}>
          <feGaussianBlur stdDeviation={sigma} />
        </filter>
        <filter id={`${key}-s`} filterUnits="userSpaceOnUse" {...fr}>
          <feGaussianBlur stdDeviation={sigma * 0.35} />
        </filter>
        {revealing && (
          <mask id={`${key}-m`} maskUnits="userSpaceOnUse" {...fr}>
            <circle cx={geom.c[0]} cy={geom.c[1]} r={R} fill={`url(#${uid}-reveal)`} />
          </mask>
        )}
      </defs>
      {copies.map((o) => (
        <g key={o} transform={`translate(${o} 0)`} mask={revealing ? `url(#${key}-m)` : undefined}>
          {/* soft glow (blurred fill), then a light fill; at night they are screened so city lights show */}
          <path d={geom.d} fill={color} opacity={(night ? 0.5 : 0.75) * breathe} filter={`url(#${key}-b)`}
            style={night ? { mixBlendMode: "screen" } : undefined} />
          <path d={geom.d} fill={color} fillOpacity={night ? 0.2 : 0.32} style={night ? { mixBlendMode: "screen" } : undefined} />
          {outline && (
            <>
              <path d={geom.d} fill="none" stroke={light} strokeWidth={7 / k} opacity={0.75}
                strokeLinejoin="round" filter={`url(#${key}-s)`} />
              <path d={geom.d} fill="none" stroke={light} strokeWidth={2.4 / k} strokeLinejoin="round" />
            </>
          )}
        </g>
      ))}
    </g>
  );
};

// ---------------------------------------------------------------------------------------------- glows

export const GlowBlob: React.FC<{ uid: string; i: number; glow: MapGlow; cam: Cam; t: number; frame: number; fps: number }> = ({
  uid, i, glow, cam, t, frame, fps,
}) => {
  const blobs = useMemo(() => {
    const r = rng(9173 + i * 31);
    return Array.from({ length: 7 }, () => ({
      dx: (r() - 0.5) * 0.9, dy: (r() - 0.5) * 0.5, sx: 0.4 + r() * 0.35, sy: 0.45 + r() * 0.35,
      o: 0.22 + r() * 0.25, ph: r() * 6.28, sp: 0.25 + r() * 0.35,
    }));
  }, [i]);
  const at = glow.at ?? 0;
  if (t < at) return null;
  const [x, y] = project(glow.center);
  const ry = kmToWorld(glow.radiusKm, glow.center[1]);
  const rx = ry * (glow.stretch ?? 1);
  const copies = visibleCopies(cam, x - rx * 1.4, x + rx * 1.4);
  if (!copies.length) return null;
  const s = spring({ frame: frame - at * fps, fps, config: { damping: 200 }, durationInFrames: Math.round(fps * 1.2) });
  const tt = t - at;
  const pulse = glow.pulse ? 1 + 0.035 * Math.sin((tt * 2 * Math.PI) / 2.6) : 1;
  const sc = (0.55 + 0.45 * s) * pulse;
  const gid = `${uid}-glow-${i}`;
  const core = mix(glow.color, "#fff4c2", 0.5);
  return (
    <g opacity={s * (glow.pulse ? 0.9 + 0.1 * Math.sin((tt * 2 * Math.PI) / 2.6) : 1)}>
      <defs>
        <radialGradient id={gid}>
          <stop offset="0" stopColor={glow.color} stopOpacity={0.5} />
          <stop offset="0.5" stopColor={glow.color} stopOpacity={0.4} />
          <stop offset="0.8" stopColor={glow.color} stopOpacity={0.16} />
          <stop offset="1" stopColor={glow.color} stopOpacity={0} />
        </radialGradient>
        <radialGradient id={`${gid}-c`}>
          <stop offset="0" stopColor={core} stopOpacity={0.42} />
          <stop offset="0.55" stopColor={core} stopOpacity={0.16} />
          <stop offset="1" stopColor={core} stopOpacity={0} />
        </radialGradient>
      </defs>
      {copies.map((o) => (
        <g key={o} transform={`translate(${x + o} ${y}) rotate(${-(glow.angle ?? 0)}) scale(${sc})`}>
          <ellipse rx={rx} ry={ry} fill={`url(#${gid})`} />
          {blobs.map((b, j) => (
            <ellipse key={j} fill={`url(#${gid})`} opacity={b.o}
              cx={(b.dx + 0.04 * Math.sin(tt * b.sp + b.ph)) * rx} cy={(b.dy + 0.05 * Math.cos(tt * b.sp + b.ph)) * ry}
              rx={b.sx * rx} ry={b.sy * ry} />
          ))}
          <ellipse rx={rx * 0.55} ry={ry * 0.5} fill={`url(#${gid}-c)`} />
        </g>
      ))}
    </g>
  );
};

// ---------------------------------------------------------------------------------------------- streaks

type StreakLine = {
  pts: Pt[]; cum: number[]; len: number; d: string; tail: number; period: number; speed: number; phase: number;
  comets: number; w: number; o: number;
};
export type StreakGeom = {
  x0: number; y0: number; x1: number; y1: number; L: number; band: number; angle: number; lines: StreakLine[];
  box: [number, number, number, number];
};

/** Wavy flow lines across a band from -> to; each carries 2 "comets" (bright head, fading tail). */
export function streakGeom(s: MapStreak, seed: number): StreakGeom {
  const [x0, y0] = project(s.from);
  const [x1, y1] = project(s.to);
  const dx = x1 - x0, dy = y1 - y0;
  const L = Math.hypot(dx, dy) || 1;
  const nx = -dy / L, ny = dx / L;
  const band = kmToWorld(s.widthKm ?? 1200, (s.from[1] + s.to[1]) / 2);
  const n = Math.max(1, s.count ?? 6);
  const r = rng(seed);
  let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
  const lines = Array.from({ length: n }, (_, i): StreakLine => {
    const off = (n === 1 ? 0 : i / (n - 1) - 0.5) * band + (r() - 0.5) * (band / n) * 1.4;
    const amp = band * (0.05 + r() * 0.07);
    const freq = 0.6 + r() * 1.0;
    const ph = r() * Math.PI * 2;
    const s0 = r() * 0.15, s1 = 1 - r() * 0.15;
    const pts: Pt[] = [];
    for (let j = 0; j <= 64; j++) {
      const u = s0 + ((s1 - s0) * j) / 64;
      const w = off + amp * Math.sin(Math.PI * 2 * u * freq + ph);
      const px = x0 + dx * u + nx * w, py = y0 + dy * u + ny * w;
      bx0 = Math.min(bx0, px); by0 = Math.min(by0, py); bx1 = Math.max(bx1, px); by1 = Math.max(by1, py);
      pts.push([px, py]);
    }
    const cum = [0];
    for (let j = 1; j < pts.length; j++) cum.push(cum[j - 1] + Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]));
    const len = cum[cum.length - 1];
    const tail = len * (0.28 + r() * 0.2);
    return {
      pts, cum, len, d: "M" + pts.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join("L"),
      tail, period: len * (0.55 + r() * 0.25) + tail, speed: len * (0.2 + r() * 0.1), phase: r(),
      comets: 2, w: 0.6 + r() * 0.7, o: 0.6 + r() * 0.4,
    };
  });
  return { x0, y0, x1, y1, L, band, angle: (Math.atan2(dy, dx) * 180) / Math.PI, lines, box: [bx0, by0, bx1, by1] };
}

/** Sub-polyline of a line between distances a..b (clamped). */
function slice(l: StreakLine, a: number, b: number): Pt[] {
  const A = Math.max(0, a), B = Math.min(l.len, b);
  if (B <= A) return [];
  const at = (d: number): Pt => {
    let j = 1;
    while (j < l.cum.length - 1 && l.cum[j] < d) j++;
    const u = (d - l.cum[j - 1]) / (l.cum[j] - l.cum[j - 1] || 1);
    return [l.pts[j - 1][0] + (l.pts[j][0] - l.pts[j - 1][0]) * u, l.pts[j - 1][1] + (l.pts[j][1] - l.pts[j - 1][1]) * u];
  };
  const out: Pt[] = [at(A)];
  for (let j = 0; j < l.cum.length; j++) if (l.cum[j] > A && l.cum[j] < B) out.push(l.pts[j]);
  out.push(at(B));
  return out;
}

export const Streaks: React.FC<{ uid: string; i: number; s: MapStreak; g: StreakGeom; cam: Cam; t: number }> = ({
  uid, i, s, g, cam, t,
}) => {
  const at = s.at ?? 0;
  if (t < at) return null;
  const k = cam.k;
  const tt = t - at;
  const fade = easeOut3(tt / 0.8);
  const [bx0, by0, bx1, by1] = g.box;
  const m = 30 / k;
  const copies = visibleCopies(cam, bx0 - m, bx1 + m);
  if (!copies.length) return null;
  const color = s.color ?? "#ffffff";
  const key = `${uid}-st-${i}`;
  const fr = { x: bx0 - m, y: by0 - m, width: bx1 - bx0 + 2 * m, height: by1 - by0 + 2 * m };
  // Comets: head distance moves along each line; tail fades to transparent (per-comet linear gradient).
  const comets: { d: string; t0: Pt; t1: Pt; w: number; o: number }[] = [];
  g.lines.forEach((l) => {
    for (let c = 0; c < l.comets; c++) {
      const headD = (((l.phase + c / l.comets) * l.period + l.speed * tt) % l.period) - l.tail * 0.2;
      const seg = slice(l, headD - l.tail, headD);
      if (seg.length < 2) continue;
      const u = Math.max(0, Math.min(1, headD / l.len));
      const edge = Math.min(1, u / 0.12) * Math.min(1, (1 - u) / 0.15 + 0.05); // fade at both band ends
      comets.push({
        d: "M" + seg.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join("L"),
        t0: seg[0], t1: seg[seg.length - 1], w: l.w, o: l.o * Math.max(0, edge),
      });
    }
  });
  return (
    <g opacity={fade}>
      <defs>
        <linearGradient id={`${key}-g`} gradientUnits="userSpaceOnUse" x1={g.x0} y1={g.y0} x2={g.x1} y2={g.y1}>
          <stop offset="0" stopColor={color} stopOpacity={0} />
          <stop offset="0.12" stopColor={color} stopOpacity={1} />
          <stop offset="0.85" stopColor={color} stopOpacity={1} />
          <stop offset="1" stopColor={color} stopOpacity={0} />
        </linearGradient>
        {comets.map((c, j) => (
          <linearGradient key={j} id={`${key}-c${j}`} gradientUnits="userSpaceOnUse" x1={c.t0[0]} y1={c.t0[1]} x2={c.t1[0]} y2={c.t1[1]}>
            <stop offset="0" stopColor={color} stopOpacity={0} />
            <stop offset="0.75" stopColor={color} stopOpacity={0.75} />
            <stop offset="1" stopColor={color} stopOpacity={1} />
          </linearGradient>
        ))}
        <filter id={`${key}-b`} filterUnits="userSpaceOnUse" {...fr}>
          <feGaussianBlur stdDeviation={5 / k} />
        </filter>
      </defs>
      {copies.map((o) => (
        <g key={o} transform={`translate(${o} 0)`}>
          {/* faint full flow lines, then a blurred glow of the comets, then the crisp comets */}
          {g.lines.map((l, j) => (
            <path key={`f${j}`} d={l.d} fill="none" stroke={`url(#${key}-g)`} strokeWidth={1.3 / k} opacity={0.2} />
          ))}
          <g filter={`url(#${key}-b)`}>
            {comets.map((c, j) => (
              <path key={j} d={c.d} fill="none" stroke={`url(#${key}-c${j})`} strokeWidth={(8 * c.w) / k}
                strokeLinecap="round" opacity={0.55 * c.o} />
            ))}
          </g>
          {comets.map((c, j) => (
            <path key={j} d={c.d} fill="none" stroke={`url(#${key}-c${j})`} strokeWidth={(3 * c.w) / k}
              strokeLinecap="round" strokeLinejoin="round" opacity={c.o} />
          ))}
        </g>
      ))}
    </g>
  );
};

// ---------------------------------------------------------------------------------------------- routes

export type RouteGeom = { pts: Pt[]; cum: number[]; L: number; box: [number, number, number, number] };

/** Sampled world-space polyline: 2 points -> an arc bulging north by `curve`; more -> a smooth spline. */
export function routeGeom(points: LonLat[], curve: number): RouteGeom {
  const P = points.map(project);
  const pts: Pt[] = [];
  if (P.length === 2) {
    const [a, b] = P;
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy) || 1;
    let nx = -dy / len, ny = dx / len;
    if (ny > 0) { nx = -nx; ny = -ny; } // bulge towards north (screen up)
    const c: Pt = [(a[0] + b[0]) / 2 + nx * curve * len, (a[1] + b[1]) / 2 + ny * curve * len];
    for (let i = 0; i <= 160; i++) {
      const u = i / 160;
      pts.push([
        (1 - u) * (1 - u) * a[0] + 2 * (1 - u) * u * c[0] + u * u * b[0],
        (1 - u) * (1 - u) * a[1] + 2 * (1 - u) * u * c[1] + u * u * b[1],
      ]);
    }
  } else if (P.length > 2) {
    // Catmull-Rom through the points.
    for (let s = 0; s < P.length - 1; s++) {
      const p0 = P[Math.max(0, s - 1)], p1 = P[s], p2 = P[s + 1], p3 = P[Math.min(P.length - 1, s + 2)];
      for (let j = 0; j < 40; j++) {
        const u = j / 40, u2 = u * u, u3 = u2 * u;
        const f = (q0: number, q1: number, q2: number, q3: number) =>
          0.5 * (2 * q1 + (-q0 + q2) * u + (2 * q0 - 5 * q1 + 4 * q2 - q3) * u2 + (-q0 + 3 * q1 - 3 * q2 + q3) * u3);
        pts.push([f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])]);
      }
    }
    pts.push(P[P.length - 1]);
  } else if (P.length === 1) {
    pts.push(P[0], P[0]);
  }
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return { pts, cum, L: cum[cum.length - 1], box: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] };
}

/** Point and direction (radians) at distance s along the route, plus the polyline up to it. */
export function routeAt(g: RouteGeom, s: number): { head: Pt; dir: number; upto: Pt[] } {
  const d = Math.max(0, Math.min(g.L, s));
  let i = 1;
  while (i < g.cum.length - 1 && g.cum[i] < d) i++;
  const a = g.pts[i - 1], b = g.pts[i];
  const seg = g.cum[i] - g.cum[i - 1] || 1;
  const u = (d - g.cum[i - 1]) / seg;
  const head: Pt = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
  return { head, dir: Math.atan2(b[1] - a[1], b[0] - a[0]), upto: [...g.pts.slice(0, i), head] };
}

/** Route progress 0..1 at time t (eased in-out). */
export const routeProgress = (r: MapRoute, t: number) => easeInOut((t - (r.at ?? 0)) / (r.duration ?? 2.5));

export const RouteLine: React.FC<{ uid: string; i: number; r: MapRoute; g: RouteGeom; cam: Cam; t: number }> = ({
  uid, i, r, g, cam, t,
}) => {
  const at = r.at ?? 0;
  if (t < at) return null;
  const k = cam.k;
  const color = r.color ?? "#FCA311";
  const p = routeProgress(r, t);
  const { head, dir, upto } = routeAt(g, p * g.L);
  const m = 40 / k;
  const [bx0, by0, bx1, by1] = g.box;
  const copies = visibleCopies(cam, bx0 - m, bx1 + m);
  if (!copies.length) return null;
  const key = `${uid}-rt-${i}`;
  const fr = { x: bx0 - m, y: by0 - m, width: bx1 - bx0 + 2 * m, height: by1 - by0 + 2 * m };
  const d = "M" + upto.map((q) => `${q[0].toFixed(2)},${q[1].toFixed(2)}`).join("L");
  const style = r.style ?? "solid";
  const w = 5.5 / k;
  const dash = style === "dashed" ? `${18 / k} ${13 / k}` : undefined;
  const tt = t - at;
  const done = p >= 0.999;
  const arrive = clamp01((t - at - (r.duration ?? 2.5)) / 0.8);
  const start = g.pts[0], end = g.pts[g.pts.length - 1];
  const ah = 26 / k;
  return (
    <g opacity={easeOut3(tt / 0.3)}>
      <defs>
        <filter id={`${key}-b`} filterUnits="userSpaceOnUse" {...fr}>
          <feGaussianBlur stdDeviation={7 / k} />
        </filter>
        <radialGradient id={`${key}-h`}>
          <stop offset="0" stopColor="#ffffff" stopOpacity={1} />
          <stop offset="0.35" stopColor={mix(color, "#ffffff", 0.4)} stopOpacity={0.9} />
          <stop offset="1" stopColor={color} stopOpacity={0} />
        </radialGradient>
      </defs>
      {copies.map((o) => (
        <g key={o} transform={`translate(${o} 0)`}>
          <path d={d} fill="none" stroke={color} strokeWidth={w * 2.6} opacity={0.55} strokeLinecap="round"
            strokeLinejoin="round" filter={`url(#${key}-b)`} />
          {/* dark under-stroke so the line reads on bright land */}
          <path d={d} fill="none" stroke="rgba(0,0,0,0.35)" strokeWidth={w * 1.7} strokeLinecap="round"
            strokeLinejoin="round" strokeDasharray={dash} />
          <path d={d} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round"
            strokeDasharray={dash} />
          <circle cx={start[0]} cy={start[1]} r={9 / k} fill={color} stroke="#fff" strokeWidth={3 / k} />
          {style === "arrow" && (
            <path transform={`translate(${head[0]} ${head[1]}) rotate(${(dir * 180) / Math.PI})`}
              d={`M${ah * 0.55},0 L${-ah * 0.6},${-ah * 0.62} L${-ah * 0.3},0 L${-ah * 0.6},${ah * 0.62} Z`}
              fill={color} stroke="#fff" strokeWidth={2 / k} strokeLinejoin="round" />
          )}
          {!done && style !== "arrow" && (
            <circle cx={head[0]} cy={head[1]} r={(26 + 4 * Math.sin(tt * 9)) / k} fill={`url(#${key}-h)`} />
          )}
          {done && style !== "arrow" && (
            <>
              <circle cx={end[0]} cy={end[1]} r={(12 + 40 * arrive) / k} fill="none" stroke={color}
                strokeWidth={4 / k} opacity={0.9 * (1 - arrive)} />
              <circle cx={end[0]} cy={end[1]} r={10 / k} fill={color} stroke="#fff" strokeWidth={3 / k} />
            </>
          )}
        </g>
      ))}
    </g>
  );
};

import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";

/** Public-dir path ("maps/base_day.jpg") -> URL; absolute URLs and data: URIs pass through. */
export const asset = (src: string) =>
  /^(https?:|data:|blob:)/.test(src) || src.startsWith("/") ? src : staticFile(src);

/** Fetch JSON files from the public dir once; the render waits until all are loaded. */
export function useJsonFiles(paths: string[]): Record<string, any> {
  const key = JSON.stringify([...new Set(paths)].sort());
  const [data, setData] = useState<Record<string, any>>({});
  const [handle] = useState(() => (paths.length ? delayRender(`map json ${key}`) : null));
  useEffect(() => {
    const list: string[] = JSON.parse(key);
    if (!list.length) return;
    let alive = true;
    Promise.all(
      list.map((p) =>
        fetch(asset(p)).then((r) => {
          if (!r.ok) throw new Error(`${p}: HTTP ${r.status}`);
          return r.json();
        }),
      ),
    )
      .then((arr) => {
        if (alive) setData(Object.fromEntries(list.map((p, i) => [p, arr[i]])));
        if (handle !== null) continueRender(handle);
      })
      .catch((e) => cancelRender(e));
    return () => {
      alive = false;
    };
  }, [key, handle]);
  return data;
}

/** Small deterministic RNG (mulberry32), so every render of a frame is identical. */
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const hashString = (s: string) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
};

function parseColor(c: string): [number, number, number] {
  const h = c.trim().replace("#", "");
  if (/^[0-9a-f]{3}$/i.test(h)) return [0, 1, 2].map((i) => parseInt(h[i] + h[i], 16)) as [number, number, number];
  if (/^[0-9a-f]{6}/i.test(h)) return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)) as [number, number, number];
  const m = c.match(/rgba?\(([^)]+)\)/);
  if (m) return m[1].split(",").slice(0, 3).map((v) => parseFloat(v)) as [number, number, number];
  return [255, 255, 255];
}

/** Mix a colour with another (t = 0 -> a, 1 -> b); returns rgb(). */
export function mix(a: string, b: string, t: number) {
  const A = parseColor(a);
  const B = parseColor(b);
  const v = A.map((x, i) => Math.round(x + (B[i] - x) * t));
  return `rgb(${v[0]}, ${v[1]}, ${v[2]})`;
}

export const rgba = (c: string, alpha: number) => {
  const [r, g, b] = parseColor(c);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

/** Safe id for SVG defs. */
export const sid = (s: string) => s.replace(/[^a-zA-Z0-9_-]/g, "_");

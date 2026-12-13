import React from "react";
import { Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";

export const W = 1080;
export const H = 1920;
/** Top of the captions band; scene content stays above it. */
export const SAFE_BOTTOM = 1470;

export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const easeInOut = Easing.bezier(0.45, 0, 0.55, 1);
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1); // expo-like
export const easeIn = Easing.bezier(0.5, 0, 0.75, 0);

/** Deterministic 0..1 hash of an integer (and an optional salt). */
export const hash = (n: number, salt = 0) => {
  const x = Math.sin(n * 127.1 + salt * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** Spring that starts `delay` frames in. */
export const useSpring = (delay = 0, damping = 13, stiffness = 120, mass = 1) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping, stiffness, mass } });
};

export const springAt = (frame: number, fps: number, delay: number, damping = 13, stiffness = 120, mass = 1) =>
  spring({ frame: frame - delay, fps, config: { damping, stiffness, mass } });

/** Eased 0..1 over [a, b] frames. */
export const ramp = (frame: number, a: number, b: number, easing = easeInOut) =>
  interpolate(frame, [a, b], [0, 1], { ...clamp, easing });

export const isFile = (s: string) => /\.(png|jpe?g|webp|gif|svg|avif)$/i.test(s);

/** A Fluent 3D icon (or any image) by public-dir path; plain text (an emoji) is drawn as text. */
export const Icon: React.FC<{ src: string; size: number; style?: React.CSSProperties; shadow?: boolean }> = ({
  src, size, style, shadow = true,
}) => {
  if (!src) return null;
  const filter = shadow ? "drop-shadow(0 18px 22px rgba(0,0,0,.35))" : undefined;
  if (isFile(src)) {
    return <Img src={staticFile(src)} style={{ width: size, height: size, objectFit: "contain", filter, ...style }} />;
  }
  return (
    <div style={{ width: size, height: size, fontSize: size * 0.82, lineHeight: `${size}px`, textAlign: "center", filter, ...style }}>
      {src}
    </div>
  );
};

export const formatNumber = (n: number, decimals = 0) =>
  n.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });

/** Font size that fits `text` into a box of width x height (Poppins ExtraBold, rough metrics). */
export const fitFont = (text: string, width: number, height: number, max: number, min = 40, lineHeight = 1.12) => {
  const words = text.split(/\s+/).filter(Boolean);
  const longest = Math.max(1, ...words.map((w) => w.length));
  const chars = Math.max(1, text.length);
  const byWord = width / (0.66 * longest);
  const byArea = Math.sqrt((width * height) / (0.62 * chars * lineHeight * 1.25));
  return Math.round(Math.max(min, Math.min(max, byWord, byArea)));
};

/** Text-stroke style that keeps white text readable on any picture. */
export const outlined = (px: number, color = "#0b1226"): React.CSSProperties => ({
  WebkitTextStroke: `${px}px ${color}`,
  paintOrder: "stroke fill",
});

export const heading: React.CSSProperties = { fontFamily: fonts.heading, fontWeight: 800, color: colors.white };

// Film grain: a tiny SVG noise tile, repeated and jittered every 2 frames (cheap: rasterised once).
const NOISE_SVG =
  "<svg xmlns='http://www.w3.org/2000/svg' width='256' height='256'><filter id='n'><feTurbulence type='fractalNoise' " +
  "baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter>" +
  "<rect width='100%' height='100%' filter='url(#n)'/></svg>";
export const NOISE_URL = `url("data:image/svg+xml;utf8,${encodeURIComponent(NOISE_SVG)}")`;

export const Grain: React.FC<{ opacity?: number }> = ({ opacity = 0.07 }) => {
  const frame = useCurrentFrame();
  const k = Math.floor(frame / 2);
  return (
    <div style={{ position: "absolute", inset: 0, backgroundImage: NOISE_URL, backgroundSize: "256px 256px",
                  backgroundPosition: `${Math.floor(hash(k, 1) * 256)}px ${Math.floor(hash(k, 2) * 256)}px`,
                  opacity, mixBlendMode: "overlay", pointerEvents: "none" }} />
  );
};

export const Vignette: React.FC<{ strength?: number; color?: string }> = ({ strength = 0.55, color = "0,0,0" }) => (
  <div style={{ position: "absolute", inset: 0, pointerEvents: "none",
                background: `radial-gradient(ellipse 75% 60% at 50% 45%, rgba(${color},0) 55%, rgba(${color},${strength}) 100%)` }} />
);

/** Soft drifting bokeh / dust. Positions are deterministic; they wrap around vertically. */
export const Particles: React.FC<{ color: string; count?: number; seed?: number; speed?: number; maxSize?: number; opacity?: number }> = ({
  color, count = 14, seed = 0, speed = 1, maxSize = 110, opacity = 1,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity }}>
      {Array.from({ length: count }, (_, i) => {
        const size = 14 + hash(i, seed + 3) * maxSize;
        const x0 = hash(i, seed + 1) * W;
        const y0 = hash(i, seed + 2) * (H + 200);
        const v = (12 + hash(i, seed + 4) * 34) * speed;
        const y = (((y0 - v * t) % (H + 200)) + H + 200) % (H + 200) - 100;
        const x = x0 + Math.sin(t * 0.6 + i) * 24;
        const tw = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(t * (1 + hash(i, seed + 5) * 2) + i * 2.1));
        const a = (0.18 + hash(i, seed + 6) * 0.35) * tw * (size > 70 ? 0.55 : 1);
        return (
          <div key={i} style={{ position: "absolute", left: x - size / 2, top: y - size / 2, width: size, height: size,
                                borderRadius: "50%", opacity: a,
                                background: `radial-gradient(circle, ${color} 0%, ${color}66 35%, transparent 70%)` }} />
        );
      })}
    </div>
  );
};

/** A small pill with text (labels under props and icons). */
export const Pill: React.FC<{ text: string; style?: React.CSSProperties; dark?: boolean; size?: number }> = ({ text, style, dark, size = 36 }) => (
  <div style={{ display: "inline-block", padding: `${size * 0.28}px ${size * 0.7}px`, borderRadius: 999,
                background: dark ? "rgba(11,18,38,.82)" : "rgba(255,255,255,.95)", color: dark ? colors.white : colors.ink,
                fontFamily: fonts.heading, fontWeight: 700, fontSize: size, lineHeight: 1.15, whiteSpace: "nowrap",
                boxShadow: "0 10px 24px rgba(0,0,0,.28)", ...style }}>
    {text}
  </div>
);

/** Split `text` into parts, marking the (case-insensitive) phrase `accent`. */
export const splitAccent = (text: string, accent?: string): { s: string; on: boolean }[] => {
  if (!accent) return [{ s: text, on: false }];
  const i = text.toLowerCase().indexOf(accent.toLowerCase());
  if (i < 0) return [{ s: text, on: false }];
  return [
    { s: text.slice(0, i), on: false },
    { s: text.slice(i, i + accent.length), on: true },
    { s: text.slice(i + accent.length), on: false },
  ].filter((p) => p.s);
};

/** Words of `text`, each flagged if it falls inside the accent phrase. */
export const accentWords = (text: string, accent?: string) => {
  const out: { w: string; on: boolean }[] = [];
  for (const part of splitAccent(text, accent)) {
    for (const w of part.s.split(/\s+/).filter(Boolean)) out.push({ w, on: part.on });
  }
  return out;
};

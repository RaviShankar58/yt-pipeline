import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { Mood, Set } from "../types";
import { clamp, easeInOut, H, hash, Particles, Vignette, W } from "./common";

type Pal = {
  sky: [string, string, string]; // top, middle, horizon
  floor: [string, string]; // horizon, bottom
  horizon: string; // glow line at the horizon
  light: string; // light spot behind the actors
  particle: string;
  vignette: number;
  vigColor: string; // "r,g,b"
  deco: "rings" | "rays" | "stars" | "nature";
  ringColor: string;
};

export const PALETTES: Record<Mood, Pal> = {
  neutral: { sky: ["#26397a", "#172661", "#0e1743"], floor: ["#1a2963", "#070d2a"], horizon: "rgba(150,185,255,.45)",
             light: "rgba(110,150,255,.46)", particle: "#b4c8ff", vignette: 0.6, vigColor: "4,8,24", deco: "rings",
             ringColor: "255,255,255" },
  calm: { sky: ["#56b0d3", "#2b7fa9", "#175a83"], floor: ["#1f6f93", "#0a3450"], horizon: "rgba(215,250,255,.55)",
          light: "rgba(200,245,255,.55)", particle: "#e6faff", vignette: 0.5, vigColor: "4,30,50", deco: "rays",
          ringColor: "255,255,255" },
  tense: { sky: ["#7a111c", "#4d0911", "#260307"], floor: ["#42080f", "#0e0103"], horizon: "rgba(255,95,70,.45)",
           light: "rgba(255,70,50,.50)", particle: "#ff9e80", vignette: 0.88, vigColor: "10,0,2", deco: "rings",
           ringColor: "255,120,100" },
  happy: { sky: ["#ffd56b", "#fcae32", "#f2841c"], floor: ["#f39a2c", "#c45a0c"], horizon: "rgba(255,252,225,.7)",
           light: "rgba(255,253,235,.80)", particle: "#fff7da", vignette: 0.38, vigColor: "90,30,0", deco: "rays",
           ringColor: "255,255,255" },
  night: { sky: ["#03061a", "#0a1238", "#1b2560"], floor: ["#161e4f", "#050820"], horizon: "rgba(140,160,255,.4)",
           light: "rgba(120,140,255,.40)", particle: "#e2e8ff", vignette: 0.6, vigColor: "0,0,10", deco: "stars",
           ringColor: "255,255,255" },
  money: { sky: ["#178a59", "#0c5c3b", "#063421"], floor: ["#0c5034", "#021a0f"], horizon: "rgba(255,220,120,.45)",
           light: "rgba(255,214,110,.50)", particle: "#ffd877", vignette: 0.62, vigColor: "0,14,6", deco: "rings",
           ringColor: "255,215,120" },
  nature: { sky: ["#4fb0e6", "#8fd0f2", "#d6f1fc"], floor: ["#74b552", "#3b7a2f"], horizon: "rgba(255,255,255,.5)",
            light: "rgba(255,255,225,.65)", particle: "#ffffff", vignette: 0.32, vigColor: "10,40,20", deco: "nature",
            ringColor: "255,255,255" },
};

export const HORIZON = 0.68; // floor line, fraction of the frame height

/** Text colours that read on a set: light moods (happy, nature) get ink text, everything else white + marigold. */
export const toneOf = (set: Set | undefined, fallback: Mood) => {
  const mood = set ? (set.kind === "stage" ? set.mood : null) : fallback;
  const light = mood === "happy" || mood === "nature";
  return light
    ? { light, text: "#14213D", accent: "#C1121F", glow: "0 0 34px rgba(255,255,255,.75), 0 6px 0 rgba(255,255,255,.35)",
        shadow: "0 4px 18px rgba(255,255,255,.6)" }
    : { light, text: "#FFFFFF", accent: "#FCA311", glow: "0 0 36px rgba(252,163,17,.55), 0 0 90px rgba(252,163,17,.3), 0 8px 0 rgba(0,0,0,.25)",
        shadow: "0 6px 22px rgba(0,0,0,.45)" };
};

const Rings: React.FC<{ cx: number; cy: number; color: string; t: number }> = ({ cx, cy, color, t }) => (
  <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
    {[260, 410, 600, 830].map((r, i) => (
      <circle key={r} cx={cx} cy={cy} r={r + Math.sin(t * 0.7 + i) * 6} fill="none"
              stroke={`rgba(${color},${0.11 - i * 0.02})`} strokeWidth={i === 1 ? 3 : 2}
              strokeDasharray={i === 1 ? "4 22" : i === 3 ? "60 30" : undefined}
              transform={`rotate(${(i % 2 ? -1 : 1) * t * (6 + i * 2)} ${cx} ${cy})`} />
    ))}
  </svg>
);

const Rays: React.FC<{ cx: number; cy: number; t: number; strength: number }> = ({ cx, cy, t, strength }) => (
  <div style={{ position: "absolute", inset: -200,
                background: `repeating-conic-gradient(from ${t * 4}deg at ${cx + 200}px ${cy + 200}px, rgba(255,255,255,${strength}) 0deg 5deg, rgba(255,255,255,0) 9deg 21deg)`,
                WebkitMaskImage: `radial-gradient(circle at ${cx + 200}px ${cy + 200}px, black 0%, rgba(0,0,0,.6) 30%, transparent 62%)`,
                maskImage: `radial-gradient(circle at ${cx + 200}px ${cy + 200}px, black 0%, rgba(0,0,0,.6) 30%, transparent 62%)` }} />
);

const Stars: React.FC<{ t: number }> = ({ t }) => (
  <>
    {Array.from({ length: 70 }, (_, i) => {
      const x = hash(i, 11) * W;
      const y = hash(i, 12) * H * HORIZON * 0.95;
      const s = 2 + hash(i, 13) * 4.5;
      const tw = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * (1.2 + hash(i, 14) * 2.5) + i));
      return <div key={i} style={{ position: "absolute", left: x, top: y, width: s, height: s, borderRadius: "50%",
                                   background: "#fff", opacity: tw * (0.4 + hash(i, 15) * 0.6),
                                   boxShadow: s > 5 ? "0 0 10px 2px rgba(200,215,255,.7)" : undefined }} />;
    })}
    <div style={{ position: "absolute", left: W * 0.8, top: H * 0.045, width: 120, height: 120, borderRadius: "50%",
                  background: "radial-gradient(circle at 40% 40%, #fffbe8 0%, #f1ecd4 55%, #d9d2b5 100%)",
                  boxShadow: "0 0 80px 30px rgba(230,235,255,.28), 0 0 200px 80px rgba(150,170,255,.15)" }} />
  </>
);

const Nature: React.FC<{ t: number }> = ({ t }) => {
  const hy = H * HORIZON;
  return (
    <>
      <div style={{ position: "absolute", left: W * 0.72, top: H * 0.08, width: 170, height: 170, borderRadius: "50%",
                    background: "radial-gradient(circle, #fffef0 0%, #fff6b8 60%, #ffe27a 100%)",
                    boxShadow: "0 0 120px 60px rgba(255,250,200,.55)" }} />
      {[0, 1, 2, 3].map((i) => {
        const w = 360 + hash(i, 21) * 260;
        const x = ((hash(i, 22) * (W + w) + t * (10 + i * 5)) % (W + w)) - w * 0.6;
        const y = H * (0.12 + hash(i, 23) * 0.32);
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: w, height: w * 0.34, borderRadius: "50%",
                                     background: "radial-gradient(ellipse, rgba(255,255,255,.95) 0%, rgba(255,255,255,.7) 40%, rgba(255,255,255,0) 70%)" }} />;
      })}
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <linearGradient id="hillFar" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#9fd27d" /><stop offset="1" stopColor="#6aa957" />
          </linearGradient>
          <linearGradient id="hillNear" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#7cbf55" /><stop offset="1" stopColor="#3c7b30" />
          </linearGradient>
        </defs>
        <path d={`M0 ${hy - 40} C 200 ${hy - 150}, 380 ${hy - 160}, 560 ${hy - 70} S 900 ${hy - 170}, ${W} ${hy - 90} L ${W} ${H} L 0 ${H} Z`}
              fill="url(#hillFar)" opacity={0.9} />
        <path d={`M0 ${hy + 20} C 260 ${hy - 50}, 520 ${hy - 10}, 700 ${hy + 10} S 960 ${hy - 40}, ${W} ${hy} L ${W} ${H} L 0 ${H} Z`}
              fill="url(#hillNear)" />
      </svg>
    </>
  );
};

/** Perspective lines on the floor: a stage that recedes. */
const FloorLines: React.FC<{ color: string; cx: number }> = ({ color, cx }) => {
  const hy = H * HORIZON;
  const vx = cx, vy = hy - 520;
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0,
                                       WebkitMaskImage: `linear-gradient(to bottom, transparent ${hy}px, black ${hy + 260}px)`,
                                       maskImage: `linear-gradient(to bottom, transparent ${hy}px, black ${hy + 260}px)` }}>
      {Array.from({ length: 15 }, (_, i) => {
        const bx = -900 + i * ((W + 1800) / 14);
        const k = (hy - vy) / (H - vy);
        return <line key={i} x1={vx + (bx - vx) * k} y1={hy} x2={bx} y2={H} stroke={`rgba(${color},.07)`} strokeWidth={2} />;
      })}
      {[0.08, 0.2, 0.38, 0.62].map((f, i) => (
        <line key={`h${i}`} x1={0} x2={W} y1={hy + (H - hy) * f} y2={hy + (H - hy) * f} stroke={`rgba(${color},.05)`} strokeWidth={2} />
      ))}
    </svg>
  );
};

export const StageBackdrop: React.FC<{ mood: Mood; focusX?: number; zoom?: number }> = ({ mood, focusX = 0.5, zoom = 1 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const p = PALETTES[mood] ?? PALETTES.neutral;
  const hy = H * HORIZON;
  const cx = W * (0.5 + (focusX - 0.5) * 0.6) + Math.sin(t * 0.35) * 20;
  const cy = H * 0.4;
  const pulse = 0.85 + 0.15 * Math.sin(t * (mood === "tense" ? 3.2 : 1.1));
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 45%" }}>
        {/* sky / back wall */}
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${p.sky[0]} 0%, ${p.sky[1]} 42%, ${p.sky[2]} ${HORIZON * 100}%, ${p.floor[0]} ${HORIZON * 100}%, ${p.floor[1]} 100%)` }} />
        {p.deco === "rays" ? <Rays cx={cx} cy={cy - 120} t={t} strength={mood === "happy" ? 0.12 : 0.07} /> : null}
        {p.deco === "stars" ? <Stars t={t} /> : null}
        {/* light spot behind the actors */}
        <div style={{ position: "absolute", left: cx - 700, top: cy - 650, width: 1400, height: 1300, borderRadius: "50%", opacity: pulse,
                      background: `radial-gradient(ellipse at center, ${p.light} 0%, ${p.light.replace(/[\d.]+\)$/, "0.18)")} 35%, rgba(0,0,0,0) 68%)` }} />
        {p.deco === "rings" ? <Rings cx={cx} cy={cy} color={p.ringColor} t={t} /> : null}
        {p.deco === "nature" ? <Nature t={t} /> : null}
        {/* floor */}
        {p.deco !== "nature" ? (
          <>
            <div style={{ position: "absolute", left: 0, right: 0, top: hy, bottom: 0,
                          background: `radial-gradient(ellipse 60% 40% at ${(cx / W) * 100}% 18%, ${p.light.replace(/[\d.]+\)$/, "0.35)")} 0%, rgba(0,0,0,0) 70%)` }} />
            <FloorLines color={p.ringColor} cx={cx} />
            <div style={{ position: "absolute", left: 0, right: 0, top: hy - 2, height: 4,
                          background: `linear-gradient(90deg, rgba(0,0,0,0) 0%, ${p.horizon} 30%, ${p.horizon} 70%, rgba(0,0,0,0) 100%)`,
                          boxShadow: `0 0 40px 10px ${p.horizon.replace(/[\d.]+\)$/, "0.18)")}` }} />
          </>
        ) : null}
        <Particles color={p.particle} count={mood === "night" ? 10 : 16} seed={mood.length} speed={mood === "tense" ? 1.6 : 1}
                   opacity={mood === "nature" ? 0.5 : 0.9} />
      </AbsoluteFill>
      <Vignette strength={p.vignette} color={p.vigColor} />
    </AbsoluteFill>
  );
};

export const ImageBackdrop: React.FC<{ src: string; blur?: number; darken?: number; dur: number; zoom?: number }> = ({
  src, blur = 0, darken = 0.35, dur, zoom = 1,
}) => {
  const frame = useCurrentFrame();
  const s = interpolate(frame, [0, Math.max(1, dur)], [1.05, 1.13], { ...clamp, easing: easeInOut }) * zoom + blur / 400;
  const dx = interpolate(frame, [0, Math.max(1, dur)], [-12, 12], { ...clamp, easing: easeInOut });
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#0b1226" }}>
      <Img src={staticFile(src)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover",
                                          transform: `translateX(${dx}px) scale(${s})`,
                                          filter: blur > 0 ? `blur(${blur}px)` : undefined }} />
      <AbsoluteFill style={{ background: `linear-gradient(180deg, rgba(8,12,30,${darken * 0.7}) 0%, rgba(8,12,30,${darken}) 60%, rgba(8,12,30,${Math.min(1, darken + 0.25)}) 100%)` }} />
      <Particles color="#ffffff" count={8} seed={7} opacity={0.5} />
      <Vignette strength={0.55} />
    </AbsoluteFill>
  );
};

/** Background of a shot: a stage (mood) or an image. */
export const SetView: React.FC<{ set?: Set; fallback?: Mood; dur: number; focusX?: number; zoom?: number }> = ({
  set, fallback = "neutral", dur, focusX, zoom,
}) => {
  const s: Set = set ?? { kind: "stage", mood: fallback };
  if (s.kind === "image") return <ImageBackdrop src={s.src} blur={s.blur} darken={s.darken} dur={dur} zoom={zoom} />;
  return <StageBackdrop mood={s.mood} focusX={focusX} zoom={zoom} />;
};

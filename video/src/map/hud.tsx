// Screen-space items over the map: labels, 3D icon markers, route travellers and the big title.
// They follow the camera (projected per frame) but keep a constant on-screen size, so text stays crisp.
import React from "react";
import { Img, spring } from "remotion";
import { fonts } from "../brand";
import { clamp01, smooth } from "./geo";
import { asset, mix, rgba } from "./util";

export type LabelKind = "country" | "city" | "sea" | "title";

const SHADOW = (u: number) => `0 ${2 * u}px ${5 * u}px rgba(0,0,0,0.75), 0 0 ${16 * u}px rgba(0,0,0,0.45)`;
const easeOut3 = (p: number) => 1 - Math.pow(1 - clamp01(p), 3);

/** 1 in the free area, fading to 0 as an item reaches the caption band at the bottom of the frame. */
export const safeFade = (y: number, W: number, H: number) => {
  const bottom = H > W ? 0.78 : 0.82;
  return 1 - smooth((bottom - 0.06) * H, bottom * H, y);
};

export type LabelPlace = "auto" | "left" | "right" | "above" | "below";

/** Text styles of the label kinds (sizes at 1080 wide); MapScene measures with the same values for layout. */
export const LABEL_STYLE: Record<LabelKind, { weight: number; size: number; ls: number; upper?: boolean; italic?: boolean }> = {
  country: { weight: 700, size: 38, ls: 0.14, upper: true },
  sea: { weight: 500, size: 32, ls: 0.2, italic: true },
  title: { weight: 800, size: 66, ls: 0.01 },
  city: { weight: 700, size: 40, ls: 0.01 },
};
export const CITY_DOT = 18; // px at 1080 wide
export const CITY_GAP = 18; // dot centre -> text edge

/** Fade for a place leaving the frame (a label must not cling to the edge for a place off screen). */
export const onScreen = (x: number, y: number, W: number, H: number) =>
  (1 - smooth(W * 0.99, W * 1.06, x)) * smooth(-W * 0.06, W * 0.01, x) * smooth(-H * 0.04, H * 0.02, y);

/**
 * A text label. (ax, ay) = the place; (ox, oy) = offset of the text's centre from it, chosen by the
 * overlap layout. City labels draw a dot at the place and the text beside it.
 */
export const MapLabel: React.FC<{
  ax: number; ay: number; ox: number; oy: number; text: string; kind: LabelKind; t: number; appear: number;
  u: number; W: number; H: number; glow?: string; angle?: number;
}> = ({ ax, ay, ox, oy, text, kind, t, appear, u, W, H, glow, angle = 0 }) => {
  if (t < appear) return null;
  const e = easeOut3((t - appear) / 0.45);
  const x = ax + ox, y = ay + oy;
  const op = e * safeFade(y, W, H) * onScreen(ax, ay, W, H);
  if (op <= 0.001) return null;
  const st = LABEL_STYLE[kind];
  const glowShadow = glow ? `, 0 0 ${14 * u}px ${rgba(glow, 0.9)}, 0 0 ${30 * u}px ${rgba(glow, 0.6)}` : "";
  const text_: React.CSSProperties = {
    position: "absolute", whiteSpace: "nowrap", fontFamily: fonts.heading, color: "#fff", pointerEvents: "none",
    fontWeight: st.weight, fontSize: st.size * u, letterSpacing: `${st.ls}em`, lineHeight: 1.2,
    textTransform: st.upper ? "uppercase" : undefined, fontStyle: st.italic ? "italic" : undefined,
  };
  if (kind === "city") {
    // The text slides out from the dot.
    const k = 1 - e;
    return (
      <div style={{ position: "absolute", left: 0, top: 0, opacity: op }}>
        <div style={{
          position: "absolute", width: CITY_DOT * u, height: CITY_DOT * u, left: ax - (CITY_DOT / 2) * u,
          top: ay - (CITY_DOT / 2) * u, borderRadius: "50%", background: "#fff",
          boxShadow: `0 0 0 ${5 * u}px ${rgba(glow ?? "#ffffff", 0.35)}, 0 0 ${16 * u}px ${rgba(glow ?? "#ffffff", 0.8)}`,
          transform: `scale(${0.4 + 0.6 * e})`,
        }} />
        <div style={{
          ...text_, left: x - ox * k * 0.25, top: y - oy * k * 0.25, transform: "translate(-50%, -50%)",
          textShadow: SHADOW(u) + glowShadow,
        }}>{text}</div>
      </div>
    );
  }
  const shadow = kind === "title"
    ? `0 0 ${12 * u}px ${rgba(glow ?? "#5ad1ff", 0.95)}, 0 0 ${34 * u}px ${rgba(glow ?? "#5ad1ff", 0.7)}, 0 ${3 * u}px ${8 * u}px rgba(0,0,0,0.6)`
    : kind === "sea" ? `0 ${2 * u}px ${6 * u}px rgba(0,20,40,0.8)` + glowShadow : SHADOW(u) + glowShadow;
  return (
    <div style={{
      ...text_, left: x, top: y, opacity: op, textShadow: shadow,
      color: kind === "sea" ? "rgba(225,244,255,0.9)" : "#fff",
      transform: `translate(-50%, -50%) rotate(${angle}deg) translateY(${(1 - e) * 16 * u}px)`,
    }}>{text}</div>
  );
};

/** Marker caption pill metrics (at 1080 wide). */
export const CAPTION = { size: 36, padX: 18, padY: 4, border: 2, top: 0.52 };

export const Marker: React.FC<{
  ax: number; ay: number; ox: number; oy: number; src: string; size: number; caption?: string; t: number;
  frame: number; fps: number; appear: number; u: number; W: number; H: number;
}> = ({ ax, ay, ox, oy, src, size, caption, t, frame, fps, appear, u, W, H }) => {
  if (t < appear) return null;
  const x = ax + ox, y = ay + oy;
  const lifted = Math.hypot(ox, oy) > size * 0.25;
  const s = spring({ frame: frame - appear * fps, fps, config: { damping: 9, stiffness: 170, mass: 0.7 } });
  const tt = t - appear;
  const bob = Math.sin(tt * 2.3) * 6 * u;
  const ring = clamp01(tt / 0.6);
  const capFade = easeOut3((tt - 0.25) / 0.4) * safeFade(y + size * 0.6, W, H);
  return (
    <>
    {lifted && (
      // the icon stands just above its place: a small pin marks the exact spot
      <div style={{
        position: "absolute", left: ax - 7 * u, top: ay - 7 * u, width: 14 * u, height: 14 * u, borderRadius: "50%",
        background: "#fff", boxShadow: `0 0 ${10 * u}px rgba(255,255,255,0.8), 0 ${2 * u}px ${4 * u}px rgba(0,0,0,0.5)`,
        transform: `scale(${s})`, pointerEvents: "none",
      }} />
    )}
    <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, pointerEvents: "none" }}>
      <div style={{
        position: "absolute", left: -size * 0.75, top: -size * 0.75, width: size * 1.5, height: size * 1.5,
        borderRadius: "50%", border: `${4 * u}px solid rgba(255,255,255,${0.7 * (1 - ring)})`,
        transform: `scale(${0.4 + 0.9 * easeOut3(ring)})`, opacity: ring < 1 ? 1 : 0,
      }} />
      <div style={{
        position: "absolute", left: -size * 0.8, top: -size * 0.8, width: size * 1.6, height: size * 1.6,
        borderRadius: "50%", background: "radial-gradient(circle, rgba(255,255,255,0.32) 0%, rgba(255,255,255,0) 62%)",
        transform: `scale(${s})`,
      }} />
      <Img src={asset(src)} style={{
        position: "absolute", left: -size / 2, top: -size / 2, width: size, height: size,
        transform: `translateY(${bob}px) scale(${s}) rotate(${(1 - s) * -30}deg)`,
        filter: `drop-shadow(0 ${10 * u}px ${12 * u}px rgba(0,0,0,0.45))`,
      }} />
      {caption && (
        <div style={{
          position: "absolute", left: 0, top: size * CAPTION.top, transform: `translate(-50%, 0) scale(${0.7 + 0.3 * capFade})`,
          opacity: capFade, whiteSpace: "nowrap", fontFamily: fonts.heading, fontWeight: 800, fontSize: CAPTION.size * u,
          lineHeight: 1.2, color: "#fff", padding: `${CAPTION.padY * u}px ${CAPTION.padX * u}px`, borderRadius: 999,
          background: "rgba(10,22,40,0.72)", border: `${CAPTION.border * u}px solid rgba(255,255,255,0.55)`,
          boxShadow: `0 ${6 * u}px ${16 * u}px rgba(0,0,0,0.35)`,
        }}>{caption}</div>
      )}
    </div>
    </>
  );
};

/** Badge box of a traveller relative to the route head (for the overlap layout). */
export const travellerBox = (height: number) => {
  const D = height * 0.64, imgH = height * 0.96, imgW = imgH * 0.75, Wb = Math.max(D, imgW), pointer = height * 0.09;
  return { x0: -Wb / 2, y0: -(imgH + pointer), x1: Wb / 2, y1: 0 };
};

/** Title font size and vertical position. */
export const titleMetrics = (text: string, W: number, H: number, u: number) => ({
  size: Math.min(170 * u, (W * 0.88) / (Math.max(4, text.length) * 0.6)),
  y: H > W ? H * 0.3 : H * 0.34,
});

/** A character travelling on a route: a pop-out avatar badge (head breaks out of the circle) with a pointer. */
export const Traveller: React.FC<{
  x: number; y: number; src: string; height: number; flip?: boolean; color: string; t: number; frame: number;
  fps: number; appear: number; moving: number; u: number;
}> = ({ x, y, src, height, flip, color, t, frame, fps, appear, moving, u }) => {
  if (t < appear) return null;
  const s = spring({ frame: frame - appear * fps, fps, config: { damping: 11, stiffness: 150 } });
  const D = height * 0.64;                 // circle diameter
  const imgH = height * 0.96, imgW = imgH * 0.75;
  const Wb = Math.max(D, imgW);
  const pointer = height * 0.09;
  const cx = Wb / 2, cy = imgH - D / 2, r = D / 2;
  const bob = Math.sin(t * Math.PI * 2 * 1.7) * 6 * u * moving;
  const tilt = Math.sin(t * Math.PI * 2 * 0.85) * 3.5 * moving;
  const clip = `path('M0,0 L${Wb},0 L${Wb},${cy} L${cx + r},${cy} A${r},${r} 0 0 1 ${cx - r},${cy} L0,${cy} Z')`;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, pointerEvents: "none" }}>
      {/* ground shadow on the map */}
      <div style={{
        position: "absolute", left: -D * 0.32, top: -D * 0.08, width: D * 0.64, height: D * 0.16, borderRadius: "50%",
        background: "radial-gradient(ellipse, rgba(0,0,0,0.5) 0%, rgba(0,0,0,0) 70%)", opacity: s,
      }} />
      <div style={{
        position: "absolute", left: -Wb / 2, top: -(imgH + pointer), width: Wb, height: imgH + pointer,
        transformOrigin: "50% 100%", transform: `translateY(${bob}px) rotate(${tilt}deg) scale(${s})`,
      }}>
        {/* pointer */}
        <div style={{
          position: "absolute", left: cx - pointer * 0.7, top: imgH - pointer * 0.4, width: 0, height: 0,
          borderLeft: `${pointer * 0.7}px solid transparent`, borderRight: `${pointer * 0.7}px solid transparent`,
          borderTop: `${pointer * 1.3}px solid #fff`, filter: `drop-shadow(0 ${3 * u}px ${4 * u}px rgba(0,0,0,0.4))`,
        }} />
        {/* badge circle */}
        <div style={{
          position: "absolute", left: cx - r, top: cy - r, width: D, height: D, borderRadius: "50%", boxSizing: "border-box",
          background: `radial-gradient(circle at 50% 35%, ${mix(color, "#ffffff", 0.45)} 0%, ${color} 55%, ${mix(color, "#000000", 0.35)} 100%)`,
          border: `${6 * u}px solid #fff`,
          boxShadow: `0 ${10 * u}px ${24 * u}px rgba(0,0,0,0.45), 0 0 ${26 * u}px ${rgba(color, 0.75)}`,
        }} />
        {/* character, clipped to the circle below its centre line (so the waist cut is hidden) */}
        <div style={{ position: "absolute", left: 0, top: 0, width: Wb, height: imgH, clipPath: clip }}>
          <Img src={asset(src)} style={{
            position: "absolute", left: (Wb - imgW) / 2, top: 0, width: imgW, height: imgH,
            transform: flip ? "scaleX(-1)" : undefined, filter: `drop-shadow(0 ${2 * u}px ${3 * u}px rgba(0,0,0,0.35))`,
          }} />
        </div>
        {/* white rim drawn again over the character's lower body for a clean edge */}
        <div style={{
          position: "absolute", left: cx - r, top: cy - r, width: D, height: D, borderRadius: "50%", boxSizing: "border-box",
          border: `${6 * u}px solid #fff`, clipPath: `inset(50% 0 0 0)`,
        }} />
      </div>
    </div>
  );
};

export const Title: React.FC<{ text: string; color: string; t: number; frame: number; fps: number; appear: number; W: number; H: number; u: number }> = ({
  text, color, t, frame, fps, appear, W, H, u,
}) => {
  if (t < appear) return null;
  const s = spring({ frame: frame - appear * fps, fps, config: { damping: 11, stiffness: 120, mass: 0.9 } });
  const tt = t - appear;
  const pulse = 0.85 + 0.15 * Math.sin(tt * 3);
  const { size, y } = titleMetrics(text, W, H, u);
  return (
    <div style={{ position: "absolute", left: 0, top: y, width: W, height: 0, pointerEvents: "none" }}>
      <div style={{
        position: "absolute", left: W * 0.1, width: W * 0.8, top: -size * 0.9, height: size * 1.8, borderRadius: "50%",
        background: "radial-gradient(ellipse, rgba(0,10,25,0.38) 0%, rgba(0,10,25,0) 70%)", opacity: clamp01(s),
      }} />
      <div style={{
        position: "absolute", left: 0, width: W, top: 0, textAlign: "center", transform: `translateY(-50%) scale(${0.55 + 0.45 * s})`,
        opacity: clamp01(s * 1.6), fontFamily: fonts.heading, fontWeight: 800, fontSize: size, lineHeight: 1.05,
        color: "#fff", letterSpacing: `${(1 - clamp01(s)) * 0.08 - 0.01}em`, whiteSpace: "nowrap",
        textShadow: [
          `0 0 ${8 * u}px ${rgba(color, 0.95)}`,
          `0 0 ${24 * u * pulse}px ${rgba(color, 0.95)}`,
          `0 0 ${56 * u * pulse}px ${rgba(color, 0.8)}`,
          `0 0 ${110 * u}px ${rgba(color, 0.6)}`,
          `0 0 ${170 * u}px ${rgba(color, 0.35)}`,
          `0 ${4 * u}px ${10 * u}px rgba(0,0,0,0.35)`,
        ].join(", "),
        WebkitTextStroke: `${1.5 * u}px ${rgba(mix(color, "#ffffff", 0.5), 0.6)}`,
      }}>{text}</div>
    </div>
  );
};

import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { VersusShot, VersusSide } from "../types";
import { clamp, easeInOut, fitFont, Icon } from "./common";
import { SetView, toneOf } from "./SetView";

/** Lighten (amt > 0) or darken (amt < 0) a #rrggbb colour. */
export const shade = (hex: string, amt: number) => {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return hex;
  const n = parseInt(m[1], 16);
  const ch = (v: number) => Math.round(amt >= 0 ? v + (255 - v) * amt : v * (1 + amt));
  const r = ch((n >> 16) & 255), g = ch((n >> 8) & 255), b = ch(n & 255);
  return `rgb(${r},${g},${b})`;
};

const CARD = { w: 470, h: 760, top: 450, gap: 40 };

const Card: React.FC<{ side: VersusSide; dir: -1 | 1; color: string; delay: number }> = ({ side, dir, color, delay }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const k = spring({ frame: frame - delay, fps, config: { damping: 14, stiffness: 95 } });
  const valueIn = spring({ frame: frame - delay - 14, fps, config: { damping: 9, stiffness: 150 } });
  const iconIn = spring({ frame: frame - delay - 8, fps, config: { damping: 9, stiffness: 140 } });
  const left = dir < 0 ? 540 - CARD.gap / 2 - CARD.w : 540 + CARD.gap / 2;
  const rot = dir * (2 + (1 - k) * 9);
  const bob = Math.sin(t * 1.9 + (dir > 0 ? Math.PI : 0)) * 7;
  const title = side.title.toUpperCase();
  const value = side.value ?? "";
  const valueSize = fitFont(value, CARD.w - 60, 200, 150, 54, 1);
  const titleSize = fitFont(title, CARD.w - 70, 130, 56, 34);
  return (
    <div style={{ position: "absolute", left, top: CARD.top, width: CARD.w, height: CARD.h,
                  transform: `translateX(${(1 - k) * dir * 700}px) translateY(${bob}px) rotate(${rot}deg)` }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 48, overflow: "hidden",
                    background: `linear-gradient(165deg, ${shade(color, 0.28)} 0%, ${color} 45%, ${shade(color, -0.45)} 100%)`,
                    boxShadow: `0 40px 70px rgba(0,0,0,.45), 0 0 0 4px rgba(255,255,255,.14) inset, 0 0 80px ${color}55` }}>
        <div style={{ position: "absolute", left: -120, top: -260, width: 520, height: 520, borderRadius: "50%",
                      background: "radial-gradient(circle, rgba(255,255,255,.28) 0%, rgba(255,255,255,0) 70%)" }} />
        <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 10, background: "rgba(255,255,255,.35)" }} />
      </div>
      <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", paddingTop: 70 }}>
        <div style={{ width: 270, height: 270, borderRadius: "50%", background: "rgba(255,255,255,.16)",
                      border: "3px solid rgba(255,255,255,.25)", display: "flex", alignItems: "center", justifyContent: "center",
                      transform: `scale(${iconIn}) rotate(${(1 - iconIn) * dir * 30}deg)` }}>
          {side.icon ? <Icon src={side.icon} size={210} style={{ transform: `translateY(${Math.sin(t * 2.4 + dir) * 6}px)` }} /> : null}
        </div>
        <div style={{ marginTop: 46, fontFamily: fonts.heading, fontWeight: 800, fontSize: titleSize, lineHeight: 1.1,
                      letterSpacing: 2, color: colors.white, textAlign: "center", padding: "0 30px",
                      textShadow: "0 4px 14px rgba(0,0,0,.35)" }}>{title}</div>
        {value ? (
          <div style={{ marginTop: 34, fontFamily: fonts.heading, fontWeight: 800, fontSize: valueSize, lineHeight: 1,
                        color: colors.white, textAlign: "center", whiteSpace: "nowrap", transform: `scale(${valueIn})`,
                        textShadow: "0 8px 0 rgba(0,0,0,.22), 0 0 40px rgba(255,255,255,.35)" }}>{value}</div>
        ) : null}
      </div>
    </div>
  );
};

export const VersusScene: React.FC<{ p: VersusShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const vs = spring({ frame: frame - 16, fps, config: { damping: 8, stiffness: 170 } });
  const labelIn = spring({ frame: frame - 2, fps, config: { damping: 14, stiffness: 120 } });
  const flash = interpolate(frame, [16, 18, 25], [0, 0.32, 0], clamp);
  const zoom = interpolate(frame, [0, dur], [1, 1.04], { ...clamp, easing: easeInOut });
  const cy = CARD.top + 70 + 135; // level with the icons, clear of the titles and values
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <SetView set={p.set} fallback="neutral" dur={dur} zoom={zoom} />
      <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 45%" }}>
        {p.label ? (
          <div style={{ position: "absolute", left: 60, right: 60, top: 250, textAlign: "center", opacity: labelIn,
                        transform: `translateY(${(1 - labelIn) * -40}px)` }}>
            <span style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: fitFont(p.label, 900, 150, 76, 44), lineHeight: 1.1,
                           color: toneOf(p.set, "neutral").text, textShadow: toneOf(p.set, "neutral").shadow }}>{p.label}</span>
            <div style={{ margin: "16px auto 0", height: 10, borderRadius: 5, width: 220 * labelIn, background: colors.marigold }} />
          </div>
        ) : null}
        <Card side={p.left} dir={-1} color={p.left.color ?? colors.ledgerRed} delay={0} />
        <Card side={p.right} dir={1} color={p.right.color ?? colors.profitGreen} delay={5} />
        {/* VS badge with a rotating burst */}
        <div style={{ position: "absolute", left: 540 - 140, top: cy - 140, width: 280, height: 280, transform: `scale(${vs})` }}>
          <svg width={280} height={280} style={{ position: "absolute", inset: 0, transform: `rotate(${t * 40}deg)` }}>
            <polygon fill="rgba(255,255,255,.95)" points={Array.from({ length: 24 }, (_, i) => {
              const a = (i / 24) * Math.PI * 2;
              const r = i % 2 ? 100 : 138;
              return `${140 + Math.cos(a) * r},${140 + Math.sin(a) * r}`;
            }).join(" ")} />
          </svg>
          <div style={{ position: "absolute", left: 50, top: 50, width: 180, height: 180, borderRadius: "50%",
                        background: `radial-gradient(circle at 35% 30%, #ffd166 0%, ${colors.marigold} 55%, #d97d00 100%)`,
                        border: `8px solid ${colors.ink}`, display: "flex", alignItems: "center", justifyContent: "center",
                        boxShadow: "0 16px 40px rgba(0,0,0,.45)" }}>
            <span style={{ fontFamily: fonts.heading, fontWeight: 800, fontStyle: "italic", fontSize: 86, color: colors.ink,
                           letterSpacing: -2, marginTop: 6 }}>VS</span>
          </div>
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "#fff", opacity: flash, pointerEvents: "none" }} />
    </AbsoluteFill>
  );
};

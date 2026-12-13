import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { Mood, TitleShot } from "../types";
import { accentWords, clamp, easeInOut, fitFont, hash, Icon, W } from "./common";
import { SetView, toneOf } from "./SetView";

const DEFAULT_MOOD: Record<TitleShot["style"], Mood> = { glow: "neutral", question: "calm", stamp: "tense", imagine: "night" };
const STAMP_RED = "#ff3b3f";

/** Words revealed one by one with a spring (blur → sharp, rise, slight overshoot). */
const KineticWords: React.FC<{
  text: string; accent?: string; fontSize: number; delay: number; stagger: number; color?: string; accentColor?: string;
  glow?: string; letterSpacing?: string; upper?: boolean; weight?: number;
}> = ({ text, accent, fontSize, delay, stagger, color = colors.white, accentColor = colors.marigold, glow, letterSpacing, upper, weight = 800 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  let words = accentWords(text, accent);
  if (!accent && text.trim().endsWith("?") && words.length > 1) words = words.map((w, i) => ({ ...w, on: i === words.length - 1 }));
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: fontSize * 0.28, rowGap: fontSize * 0.02 }}>
      {words.map((w, i) => {
        const k = spring({ frame: frame - delay - i * stagger, fps, config: { damping: 12, stiffness: 150 } });
        const blur = Math.max(0, (1 - k) * 10);
        return (
          <span key={i} style={{ display: "inline-block", fontFamily: fonts.heading, fontWeight: weight, fontSize, lineHeight: 1.12,
                                 color: w.on ? accentColor : color, letterSpacing,
                                 opacity: Math.min(1, k * 1.5), filter: blur > 0.3 ? `blur(${blur}px)` : undefined,
                                 transform: `translateY(${(1 - k) * 60}px) scale(${1.25 - 0.25 * k})`,
                                 textShadow: glow, textTransform: upper ? "uppercase" : undefined }}>
            {w.w}
          </span>
        );
      })}
    </div>
  );
};

const Sparkles: React.FC<{ t: number; count?: number; cy: number }> = ({ t, count = 22, cy }) => (
  <>
    {Array.from({ length: count }, (_, i) => {
      const x = 80 + hash(i, 41) * (W - 160);
      const y = cy - 420 + hash(i, 42) * 840 - ((t * (14 + hash(i, 43) * 20)) % 120);
      const s = 14 + hash(i, 44) * 26;
      const tw = Math.max(0, Math.sin(t * (2 + hash(i, 45) * 3) + i * 1.7));
      return (
        <svg key={i} width={s} height={s} viewBox="-10 -10 20 20"
             style={{ position: "absolute", left: x - s / 2, top: y - s / 2, opacity: tw * 0.9, transform: `rotate(${t * 30 + i * 20}deg)` }}>
          <path d="M0 -10 Q1.5 -1.5 10 0 Q1.5 1.5 0 10 Q-1.5 1.5 -10 0 Q-1.5 -1.5 0 -10Z" fill="#fff6d8" />
        </svg>
      );
    })}
  </>
);

export const TitleScene: React.FC<{ p: TitleShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const style = p.style ?? "glow";
  const nWords = p.text.split(/\s+/).filter(Boolean).length;
  const stagger = Math.max(2, Math.min(6, Math.round((dur * 0.35) / Math.max(1, nWords))));
  const zoom = interpolate(frame, [0, dur], [1, style === "imagine" ? 1.08 : 1.05], { ...clamp, easing: easeInOut });
  const iconIn = spring({ frame: frame - 2, fps, config: { damping: 9, stiffness: 140 } });
  const cy = p.icon ? 840 : 760;
  const textW = 940;

  const tone = toneOf(p.set, DEFAULT_MOOD[style]);
  const imagineHalo = interpolate(frame, [0, 20], [0, 1], clamp) * (0.85 + 0.15 * Math.sin(t * 2));
  let body: React.ReactNode = null;
  let shake = 0;
  if (style === "stamp") {
    const k = spring({ frame: frame - 4, fps, config: { damping: 13, stiffness: 210, mass: 0.9 } });
    const impact = frame - 10;
    shake = impact >= 0 && impact < 12 ? Math.sin(impact * 2.3) * 16 * (1 - impact / 12) : 0;
    const txt = p.text.toUpperCase();
    const fs = fitFont(txt, 760, 360, 170, 60, 1.05);
    body = (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 46 }}>
        <div style={{ position: "relative", opacity: Math.min(1, k * 3), transform: `rotate(-7deg) scale(${2.6 - 1.6 * k})` }}>
          <div style={{ padding: "22px 54px", border: `14px solid ${STAMP_RED}`, borderRadius: 26, color: STAMP_RED,
                        fontFamily: fonts.heading, fontWeight: 800, fontSize: fs, lineHeight: 1.05, letterSpacing: 4, textAlign: "center",
                        maxWidth: 900, background: "rgba(255,59,63,.08)",
                        boxShadow: `0 0 40px rgba(255,59,63,.35), inset 0 0 30px rgba(255,59,63,.25)`,
                        textShadow: "0 0 30px rgba(255,59,63,.55)" }}>{txt}</div>
        </div>
        {p.sub ? <KineticWords text={p.sub} fontSize={60} delay={16} stagger={3} weight={700} glow="0 4px 18px rgba(0,0,0,.6)" /> : null}
      </div>
    );
  } else if (style === "imagine") {
    const spacing = interpolate(frame, [0, dur], [0.04, 0.16], { ...clamp, easing: easeInOut });
    const fs = fitFont(p.text, textW / 1.3, 420, 160, 64); // room for the widening letter-spacing
    body = (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 40 }}>
        <KineticWords text={p.text} accent={p.accent} fontSize={fs} delay={2} stagger={stagger + 2} letterSpacing={`${spacing}em`}
                      color={tone.text} accentColor={tone.accent}
                      glow={tone.light ? tone.glow : "0 0 30px rgba(200,215,255,.9), 0 0 80px rgba(140,160,255,.6)"} />
        {p.sub ? <KineticWords text={p.sub} fontSize={fitFont(p.sub, 900, 200, 80, 48)} delay={10 + nWords * stagger} stagger={3}
                               color={colors.marigold} weight={700} glow="0 0 26px rgba(252,163,17,.55), 0 4px 14px rgba(0,0,0,.4)" /> : null}
      </div>
    );
  } else {
    const fs = fitFont(p.text, textW, p.sub ? 520 : 640, style === "question" ? 140 : 150, 60);
    body = (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 36 }}>
        <KineticWords text={p.text} accent={p.accent} fontSize={fs} delay={3} stagger={stagger} color={tone.text} accentColor={tone.accent}
                      glow={tone.light || style === "glow" ? tone.glow : "0 8px 0 rgba(0,0,0,.22), 0 10px 40px rgba(0,0,0,.4)"} />
        {p.sub ? <KineticWords text={p.sub} fontSize={fitFont(p.sub, 900, 220, 70, 44)} delay={6 + nWords * stagger} stagger={3}
                               weight={700} color={tone.light ? tone.text : "rgba(255,255,255,.9)"} glow={tone.shadow} /> : null}
      </div>
    );
  }

  return (
    <AbsoluteFill style={{ overflow: "hidden", transform: shake ? `translate(${shake}px, ${shake * 0.6}px)` : undefined }}>
      <SetView set={p.set} fallback={DEFAULT_MOOD[style]} dur={dur} zoom={zoom} />
      <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 42%" }}>
        {style === "question" ? (
          <div style={{ position: "absolute", left: 0, right: 0, top: cy - 700, textAlign: "center", fontFamily: fonts.heading, fontWeight: 800,
                        fontSize: 1150, lineHeight: 1, color: tone.light ? "rgba(20,33,61,.08)" : "rgba(255,255,255,.09)",
                        transform: `rotate(${Math.sin(t * 0.9) * 6 + 8}deg) scale(${0.9 + 0.1 * spring({ frame, fps, config: { damping: 12 } })})` }}>?</div>
        ) : null}
        {style === "glow" ? (
          <div style={{ position: "absolute", left: -200, right: -200, top: cy - 6, height: 12, opacity: 0.5 + 0.2 * Math.sin(t * 2),
                        background: "linear-gradient(90deg, transparent, rgba(252,163,17,.7) 40%, #fff 50%, rgba(252,163,17,.7) 60%, transparent)",
                        filter: "blur(6px)", transform: `translateX(${Math.sin(t * 0.8) * 80}px)` }} />
        ) : null}
        {style === "imagine" ? (
          <>
            <div style={{ position: "absolute", left: 540 - 560, top: cy - 420, width: 1120, height: 840, borderRadius: "50%",
                          opacity: imagineHalo, background: "radial-gradient(ellipse, rgba(170,190,255,.32) 0%, rgba(120,140,255,.12) 40%, transparent 70%)" }} />
            <Sparkles t={t} cy={cy} />
          </>
        ) : null}
        {p.icon ? (
          <div style={{ position: "absolute", left: 540 - 130, top: cy - 560, transform: `translateY(${Math.sin(t * 2.2) * 10}px) scale(${iconIn}) rotate(${(1 - iconIn) * -25}deg)` }}>
            <Icon src={p.icon} size={260} />
          </div>
        ) : null}
        <div style={{ position: "absolute", left: 70, right: 70, top: cy, transform: "translateY(-50%)", display: "flex", justifyContent: "center" }}>
          {body}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

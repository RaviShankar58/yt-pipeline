import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { HeadlinesShot } from "../types";
import { clamp, easeInOut, easeOut, splitAccent } from "./common";
import { SetView } from "./SetView";

const BADGES = ["#C1121F", "#1D70B8", "#2A9D8F", "#6A4C93", "#E76F51", "#264653"];
const badgeColor = (s: string) => {
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return BADGES[h % BADGES.length];
};

const ROT = [-2.6, 2.1, -1.4];

export const HeadlinesScene: React.FC<{ p: HeadlinesShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const cards = p.cards.slice(0, 3);
  const n = cards.length;
  const step = n >= 3 ? 330 : 400;
  const top0 = n >= 3 ? 330 : n === 2 ? 500 : 640;
  const stagger = Math.max(6, Math.min(14, Math.round((dur * 0.45) / Math.max(1, n))));
  const zoom = interpolate(frame, [0, dur], [1, 1.05], { ...clamp, easing: easeInOut });
  const drift = interpolate(frame, [0, dur], [10, -20], { ...clamp, easing: easeInOut });
  const tagIn = spring({ frame, fps, config: { damping: 14 } });
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <SetView set={p.set} fallback="neutral" dur={dur} zoom={zoom} />
      <AbsoluteFill style={{ transform: `scale(${zoom}) translateY(${drift}px)`, transformOrigin: "50% 45%" }}>
        <div style={{ position: "absolute", left: 80, top: top0 - 120, display: "flex", alignItems: "center", gap: 16,
                      opacity: tagIn, transform: `translateX(${(1 - tagIn) * -60}px)` }}>
          <div style={{ width: 22, height: 22, borderRadius: "50%", background: "#ff3b3b",
                        boxShadow: `0 0 ${10 + 8 * Math.sin(t * 6)}px #ff3b3b` }} />
          <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 38, letterSpacing: 5, color: colors.white,
                        textShadow: "0 4px 14px rgba(0,0,0,.5)" }}>IN THE NEWS</div>
        </div>
        {cards.map((c, i) => {
          const d = 3 + i * stagger;
          const k = spring({ frame: frame - d, fps, config: { damping: 15, stiffness: 105 } });
          if (frame < d) return null;
          const dir = i % 2 ? 1 : -1;
          const rot = ROT[i % 3] + (1 - k) * dir * 14 + Math.sin(t * 1.3 + i) * 0.35;
          const swipe = interpolate(frame, [d + 12, d + 26], [0, 100], { ...clamp, easing: easeOut });
          const titleSize = c.title.length > 70 ? 46 : c.title.length > 45 ? 52 : 60;
          return (
            <div key={i} style={{ position: "absolute", left: 70, width: 940, top: top0 + i * step,
                                  transform: `translateX(${(1 - k) * dir * 1150}px) rotate(${rot}deg)`,
                                  background: "linear-gradient(180deg, #ffffff 0%, #fbf8f1 100%)", borderRadius: 28,
                                  padding: "30px 40px 36px", boxShadow: "0 34px 60px rgba(0,0,0,.45), 0 4px 0 rgba(0,0,0,.08)" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 18, marginBottom: 16 }}>
                <div style={{ width: 58, height: 58, borderRadius: 14, background: badgeColor(c.source), color: "#fff",
                              fontFamily: fonts.heading, fontWeight: 800, fontSize: 32, display: "flex", alignItems: "center",
                              justifyContent: "center" }}>{c.source.trim().slice(0, 1).toUpperCase()}</div>
                <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 34, color: colors.ink, flex: 1,
                              whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{c.source}</div>
                {c.date ? <div style={{ fontFamily: fonts.heading, fontWeight: 600, fontSize: 28, color: colors.muted }}>{c.date}</div> : null}
              </div>
              <div style={{ height: 3, background: "rgba(20,33,61,.08)", marginBottom: 18, borderRadius: 2 }} />
              <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: titleSize, lineHeight: 1.2, color: colors.ink,
                            display: "-webkit-box", WebkitLineClamp: 3, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                {splitAccent(c.title, c.highlight).map((part, j) =>
                  part.on ? (
                    <span key={j} style={{ backgroundImage: "linear-gradient(180deg, transparent 22%, rgba(252,163,17,.78) 22%, rgba(252,163,17,.78) 92%, transparent 92%)",
                                           backgroundRepeat: "no-repeat", backgroundSize: `${swipe}% 100%`,
                                           WebkitBoxDecorationBreak: "clone", boxDecorationBreak: "clone", padding: "0 4px", margin: "0 -4px" }}>
                      {part.s}
                    </span>
                  ) : <span key={j}>{part.s}</span>,
                )}
              </div>
            </div>
          );
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

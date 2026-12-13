import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { IconsShot } from "../types";
import { clamp, easeInOut, fitFont, H, Icon } from "./common";
import { SetView, toneOf } from "./SetView";

export const IconsScene: React.FC<{ p: IconsShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const items = p.items.slice(0, 9);
  const n = items.length;
  const cols = n <= 4 ? 2 : 3;
  const rows = Math.ceil(n / cols);
  const tile = cols === 2 ? 400 : 300;
  const iconSize = cols === 2 ? 230 : 170;
  const gapX = cols === 2 ? 60 : 30;
  const gapY = cols === 2 ? 70 : 50;
  const gridH = rows * (tile + 40) + (rows - 1) * gapY;
  const top = Math.max(p.title ? 430 : 300, 850 - gridH / 2 + (p.title ? 60 : 0));
  const tone = toneOf(p.set, "calm");
  // Entrances settle within the first ~40% of the shot, so a mid-shot frame shows a regular grid.
  const stagger = Math.max(2, Math.min(6, Math.round((dur * 0.22) / Math.max(1, n))));
  // Labels: one font size for the whole grid; long labels wrap (max 2 lines) inside a pill of fixed max width.
  const pillW = tile - 16;
  const inner = pillW - 44;
  const base = cols === 2 ? 42 : 34;
  const oneLine = Math.min(base, ...items.map((it) => inner / (0.6 * Math.max(1, it.label.length))));
  const labelFont = Math.max(24, Math.round(oneLine >= base * 0.8 ? oneLine : Math.min(base, ...items.map((it) => {
    const longest = Math.max(1, ...it.label.split(/\s+/).map((w) => w.length));
    return Math.min(inner / (0.62 * longest), (2 * inner) / (0.62 * it.label.length * 1.1));
  }))));
  const zoom = interpolate(frame, [0, dur], [1, 1.05], { ...clamp, easing: easeInOut });
  const titleIn = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <SetView set={p.set} fallback="calm" dur={dur} zoom={zoom} />
      <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 45%" }}>
        {p.title ? (
          <div style={{ position: "absolute", left: 60, right: 60, bottom: H - top + 46, textAlign: "center", opacity: titleIn,
                        transform: `translateY(${(1 - titleIn) * -40}px)` }}>
            <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: fitFont(p.title, 940, 150, 82, 48), lineHeight: 1.1,
                          color: tone.text, textShadow: tone.shadow }}>{p.title}</div>
            <div style={{ margin: "18px auto 0", height: 10, borderRadius: 5, width: 200 * titleIn, background: colors.marigold }} />
          </div>
        ) : null}
        <div style={{ position: "absolute", left: 0, right: 0, top, display: "flex", flexWrap: "wrap", justifyContent: "center",
                      alignItems: "flex-start", columnGap: gapX, rowGap: gapY, padding: "0 40px" }}>
          {items.map((it, i) => {
            const k = spring({ frame: frame - 2 - i * stagger, fps, config: { damping: 14, stiffness: 190 } });
            const bob = Math.sin(t * 2.1 + i * 1.3) * 6; // the icon floats inside its circle; the grid itself stays regular
            const rot = (1 - k) * (i % 2 ? 24 : -24) + Math.sin(t * 1.5 + i) * 2.5;
            return (
              <div key={i} style={{ width: tile, display: "flex", flexDirection: "column", alignItems: "center",
                                    opacity: Math.min(1, k * 2), transform: `translateY(${(1 - k) * 50}px) scale(${k})` }}>
                <div style={{ width: tile * 0.86, height: tile * 0.86, flex: "0 0 auto", borderRadius: "50%", display: "flex", alignItems: "center",
                              justifyContent: "center",
                              background: "radial-gradient(circle at 50% 35%, rgba(255,255,255,.34) 0%, rgba(255,255,255,.1) 55%, rgba(255,255,255,.04) 100%)",
                              border: "3px solid rgba(255,255,255,.22)", boxShadow: "0 24px 50px rgba(0,0,0,.25), inset 0 0 40px rgba(255,255,255,.08)" }}>
                  <Icon src={it.icon} size={iconSize} style={{ transform: `translateY(${bob}px) rotate(${rot}deg)` }} />
                </div>
                <div style={{ marginTop: 18, maxWidth: pillW, boxSizing: "border-box", padding: "10px 22px", borderRadius: 30,
                              background: "rgba(255,255,255,.96)", color: colors.ink, fontFamily: fonts.heading, fontWeight: 800,
                              fontSize: labelFont, lineHeight: 1.15, textAlign: "center", textWrap: "balance",
                              display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden",
                              boxShadow: "0 10px 24px rgba(0,0,0,.25)" }}>{it.label}</div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

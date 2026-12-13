import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { CounterShot } from "../types";
import { clamp, easeInOut, formatNumber, Icon, W } from "./common";
import { SetView, toneOf } from "./SetView";

const RING = { cx: 540, cy: 640, r: 215, stroke: 24 };
const NUM_TOP = 975;

export const CounterScene: React.FC<{ p: CounterShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const color = p.color ?? (toneOf(p.set, "neutral").light ? colors.ink : colors.marigold);
  // The count lands early (default min(1.3 s, 45% of the shot)) and then holds, so the number is readable.
  const start = 3;
  const countFrames = Math.round(Math.min(2.2, Math.max(0.5, p.duration ?? Math.min(1.3, (0.45 * dur) / fps))) * fps);
  const prog = interpolate(frame, [start, start + countFrames], [0, 1], { ...clamp, easing: (x) => 1 - Math.pow(1 - x, 3.2) });
  const from = p.from ?? 0;
  const value = from + (p.to - from) * prog;
  const decimals = p.decimals ?? 0;
  // Ring: for a percentage it shows the value itself (50% = half full); otherwise the progress of the count.
  const isPercent = (p.suffix ?? "").trim() === "%";
  const ringFill = isPercent ? Math.max(0, Math.min(1, value / 100)) : prog;
  const text = formatNumber(prog >= 1 ? p.to : value, decimals);
  const finalText = formatNumber(p.to, decimals);
  const chars = finalText.length + ((p.prefix?.length ?? 0) + (p.suffix?.length ?? 0)) * 0.55;
  const fontSize = Math.round(Math.min(240, 960 / (0.6 * Math.max(3, chars))));

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const done = frame - (start + countFrames);
  const pulse = done >= 0 ? spring({ frame: done, fps, config: { damping: 7, stiffness: 200 } }) : 0;
  const bump = done >= 0 ? 1 + 0.08 * Math.sin(Math.min(1, pulse) * Math.PI) : 1;
  const labelIn = spring({ frame: frame - 10, fps, config: { damping: 15, stiffness: 110 } });
  const iconIn = spring({ frame: frame - 2, fps, config: { damping: 9, stiffness: 140 } });

  const circ = 2 * Math.PI * RING.r;
  const ringScale = 0.7 + 0.3 * enter;
  const zoom = interpolate(frame, [0, dur], [1, 1.05], { ...clamp, easing: easeInOut });

  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <SetView set={p.set} fallback="neutral" dur={dur} zoom={zoom} />
      <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 40%" }}>
        {/* glow behind the ring and the number */}
        <div style={{ position: "absolute", left: RING.cx - 450, top: RING.cy - 450, width: 900, height: 900, borderRadius: "50%",
                      background: `radial-gradient(circle, ${color}55 0%, ${color}18 40%, transparent 70%)`, opacity: 0.6 + 0.4 * prog }} />
        <svg width={W} height={1200} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
          <g transform={`translate(${RING.cx} ${RING.cy}) scale(${ringScale}) rotate(${t * 12})`}>
            {Array.from({ length: 72 }, (_, i) => (
              <line key={i} x1={0} y1={-(RING.r + 34)} x2={0} y2={-(RING.r + (i % 6 === 0 ? 58 : 46))}
                    stroke={`rgba(255,255,255,${i % 6 === 0 ? 0.45 : 0.18})`} strokeWidth={i % 6 === 0 ? 5 : 3}
                    transform={`rotate(${i * 5})`} strokeLinecap="round" />
            ))}
          </g>
          <g transform={`translate(${RING.cx} ${RING.cy}) scale(${ringScale}) rotate(-90)`}>
            <circle r={RING.r} fill="rgba(5,10,30,.35)" stroke="rgba(255,255,255,.12)" strokeWidth={RING.stroke} />
            <circle r={RING.r} fill="none" stroke={color} strokeWidth={RING.stroke} strokeLinecap="round"
                    strokeDasharray={`${circ}`} strokeDashoffset={circ * (1 - ringFill)}
                    style={{ filter: `drop-shadow(0 0 14px ${color})` }} />
          </g>
        </svg>
        {/* shockwave when the count lands */}
        {done >= 0 && done < 22 ? (
          <div style={{ position: "absolute", left: RING.cx - RING.r, top: RING.cy - RING.r, width: RING.r * 2, height: RING.r * 2,
                        borderRadius: "50%", border: `${Math.max(1, 14 * (1 - done / 22))}px solid ${color}`,
                        opacity: 0.9 * (1 - done / 22), transform: `scale(${1 + done * 0.045})`, boxShadow: `0 0 30px ${color}` }} />
        ) : null}
        {p.icon ? (
          <div style={{ position: "absolute", left: RING.cx - 135, top: RING.cy - 135, width: 270, height: 270,
                        transform: `translateY(${Math.sin(t * 2.1) * 8}px) scale(${iconIn}) rotate(${(1 - iconIn) * -30}deg)` }}>
            <Icon src={p.icon} size={270} />
          </div>
        ) : null}
        {/* number */}
        <div style={{ position: "absolute", left: 0, right: 0, top: NUM_TOP, textAlign: "center", whiteSpace: "nowrap",
                      transform: `translateY(${(1 - enter) * 60}px) scale(${(0.85 + 0.15 * enter) * bump})`, opacity: enter }}>
          <span style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize, lineHeight: 1, color,
                         fontVariantNumeric: "tabular-nums", letterSpacing: -2,
                         textShadow: `0 0 50px ${color}88, 0 10px 0 rgba(0,0,0,.25)` }}>
            {p.prefix ? <span style={{ fontSize: fontSize * 0.6, marginRight: 8 }}>{p.prefix}</span> : null}
            {text}
            {p.suffix ? <span style={{ fontSize: fontSize * 0.55, marginLeft: 6 }}>{p.suffix}</span> : null}
          </span>
        </div>
        {/* label */}
        <div style={{ position: "absolute", left: 70, right: 70, top: NUM_TOP + 30 + fontSize, textAlign: "center",
                      opacity: labelIn, transform: `translateY(${(1 - labelIn) * 40}px)` }}>
          <span style={{ display: "inline-block", fontFamily: fonts.heading, fontWeight: 700, fontSize: p.label.length > 34 ? 50 : 60,
                         lineHeight: 1.2, color: colors.white, padding: "14px 34px", borderRadius: 28,
                         background: "rgba(5,10,30,.42)", border: "2px solid rgba(255,255,255,.12)" }}>
            {p.label}
          </span>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

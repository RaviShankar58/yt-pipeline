import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { TimelineShot } from "../types";
import { clamp, easeInOut, Icon, SAFE_BOTTOM } from "./common";
import { SetView, toneOf } from "./SetView";

// A vertical timeline (reads well in 9:16): the line draws down, each year pops when the line reaches it and the
// camera follows the line's head.
const LINE_X = 190;
const STEP = 330;
const CARD_W = 730;
const TOP_FADE = "linear-gradient(to bottom, transparent 150px, black 340px)";

export const TimelineScene: React.FC<{ p: TimelineShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const ev = p.events.slice(0, 6);
  const n = ev.length;
  const focus = Math.max(0, Math.min(n - 1, p.focus ?? n - 1));
  // Draw speed: ~0.6 s per event, but always done by 60% of the shot.
  const drawEnd = Math.max(14, Math.min(Math.round(dur * 0.6), Math.round(8 + focus * 0.6 * fps)));
  const FIRST_Y = Math.max(p.title ? 520 : 440, 880 - ((Math.min(n, 4) - 1) * STEP) / 2);
  // Head position in "event units" (0 = first event): eased, with a short dwell on each event.
  const raw = interpolate(frame, [6, drawEnd], [0, focus], { ...clamp, easing: easeInOut });
  const base = Math.floor(raw);
  const frac = raw - base;
  const head = base + (frac < 0.25 ? 0 : (frac - 0.25) / 0.75);
  const headY = FIRST_Y + head * STEP;
  // Camera: keep the head around y=760 once the list is taller than the safe area.
  const lastY = FIRST_Y + (n - 1) * STEP;
  const maxShift = Math.max(0, lastY + 220 - SAFE_BOTTOM + 60);
  const shift = Math.min(maxShift, Math.max(0, headY - 760));
  const zoom = interpolate(frame, [0, dur], [1, 1.04], { ...clamp, easing: easeInOut });
  const titleIn = spring({ frame, fps, config: { damping: 14 } });
  const lineStart = FIRST_Y - 60;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <SetView set={p.set} fallback="neutral" dur={dur} zoom={zoom} />
      {/* the list scrolls under a soft top edge once the camera follows the line down */}
      <AbsoluteFill style={shift > 0 ? { WebkitMaskImage: TOP_FADE, maskImage: TOP_FADE } : undefined}>
      <AbsoluteFill style={{ transform: `scale(${zoom}) translateY(${-shift}px)`, transformOrigin: "50% 40%" }}>
        {p.title ? (
        <div style={{ position: "absolute", left: 70, right: 70, top: FIRST_Y - 250, fontFamily: fonts.heading, fontWeight: 800, fontSize: 64,
                      color: toneOf(p.set, "neutral").text, opacity: titleIn, transform: `translateY(${(1 - titleIn) * -30}px)`,
                      textShadow: toneOf(p.set, "neutral").shadow }}>{p.title}</div>
      ) : null}
        {/* faint full track, then the drawn part */}
        <div style={{ position: "absolute", left: LINE_X - 4, top: lineStart, width: 8, height: lastY - lineStart + 160, borderRadius: 4,
                      background: "repeating-linear-gradient(180deg, rgba(255,255,255,.22) 0 18px, transparent 18px 34px)" }} />
        <div style={{ position: "absolute", left: LINE_X - 6, top: lineStart, width: 12, height: Math.max(0, headY - lineStart), borderRadius: 6,
                      background: `linear-gradient(180deg, rgba(252,163,17,.2) 0%, ${colors.marigold} 40%)`,
                      boxShadow: `0 0 24px ${colors.marigold}` }} />
        <div style={{ position: "absolute", left: LINE_X - 15, top: headY - 15, width: 30, height: 30, borderRadius: "50%",
                      background: "#fff", boxShadow: `0 0 30px 10px ${colors.marigold}` }} />
        {ev.map((e, i) => {
          const y = FIRST_Y + i * STEP;
          const reachF = 6 + (drawEnd - 6) * (focus > 0 ? i / focus : 0);
          const reached = i <= focus;
          const k = reached ? spring({ frame: frame - reachF, fps, config: { damping: 11, stiffness: 140 } }) : 0;
          const future = !reached;
          const isFocus = i === focus;
          const fadeFuture = future ? interpolate(frame, [drawEnd - 10, drawEnd + 10], [0, 0.35], clamp) : 1;
          const cardScale = isFocus ? 1 + 0.04 * Math.min(1, Math.max(0, (frame - reachF - 8) / 10)) : 1;
          const dotPulse = isFocus && frame > reachF ? 1 + 0.12 * Math.sin((frame - reachF) / 5) : 1;
          return (
            <React.Fragment key={i}>
              <div style={{ position: "absolute", left: LINE_X - 34, top: y - 34, width: 68, height: 68, borderRadius: "50%",
                            background: reached ? colors.marigold : "rgba(255,255,255,.25)", border: "8px solid #fff",
                            boxShadow: reached ? `0 0 30px ${colors.marigold}` : undefined, opacity: reached ? 1 : fadeFuture,
                            transform: `scale(${(reached ? 0.4 + 0.6 * k : 0.6) * dotPulse})` }} />
              <div style={{ position: "absolute", left: LINE_X + 70, top: y - 100, width: CARD_W,
                            opacity: future ? fadeFuture : Math.min(1, k * 1.4),
                            transform: `translateX(${future ? 0 : (1 - k) * 120}px) scale(${cardScale})`, transformOrigin: "0% 50%" }}>
                <div style={{ position: "relative", borderRadius: 32, padding: "26px 34px 30px", minHeight: 170,
                              paddingRight: e.icon ? 190 : 34,
                              background: isFocus ? "linear-gradient(135deg, rgba(252,163,17,.28), rgba(20,33,61,.75))" : "rgba(10,16,40,.62)",
                              border: `3px solid ${isFocus ? colors.marigold : "rgba(255,255,255,.14)"}`,
                              boxShadow: "0 24px 50px rgba(0,0,0,.35)" }}>
                  <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 84, lineHeight: 1, color: colors.marigold,
                                textShadow: `0 0 30px rgba(252,163,17,.45)` }}>{e.year}</div>
                  <div style={{ marginTop: 12, fontFamily: fonts.heading, fontWeight: 700, fontSize: e.text.length > 34 ? 38 : 44,
                                lineHeight: 1.2, color: colors.white }}>{e.text}</div>
                  {e.icon ? (
                    <div style={{ position: "absolute", right: 18, top: "50%", marginTop: -80,
                                  transform: `translateY(${Math.sin(t * 2 + i) * 6}px) rotate(${(1 - k) * 25}deg) scale(${0.5 + 0.5 * k})` }}>
                      <Icon src={e.icon} size={160} />
                    </div>
                  ) : null}
                </div>
              </div>
            </React.Fragment>
          );
        })}
      </AbsoluteFill>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

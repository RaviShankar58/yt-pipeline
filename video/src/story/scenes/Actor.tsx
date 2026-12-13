import React from "react";
import { Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { Actor } from "../types";
import { H, hash, Icon, W } from "./common";
import type { BubbleBox, ReactionPos } from "./layout";

const ASPECT = 0.75; // stills are 720x960; other sizes are fitted (contain) into a 3:4 box, bottom-aligned

export const actorBox = (a: Actor) => {
  const boxH = (a.height ?? 0.5) * H;
  const boxW = boxH * ASPECT;
  const cx = a.x * W;
  const bottom = (a.y ?? 1) * H;
  return { boxW, boxH, cx, bottom, top: bottom - boxH, left: cx - boxW / 2 };
};

/** 0..1 weight of "this actor is speaking": eases in over 5 frames at a window start and out over 6 after it. */
export const talkWeight = (frame: number, fps: number, talk: [number, number][] | undefined) => {
  let w = 0;
  for (const [a, b] of talk ?? []) {
    const fa = Math.round(a * fps), fb = Math.round(b * fps);
    const up = (frame - fa) / 5, down = (fb + 6 - frame) / 6;
    w = Math.max(w, Math.max(0, Math.min(1, up, down)));
  }
  return w;
};

/** Speaker pop: a quick ~5% scale bounce at the start of each talk window (damped sine, starts and ends at 1). */
const speakerPop = (frame: number, fps: number, talk: [number, number][] | undefined) => {
  let last = -1;
  for (const [a] of talk ?? []) {
    const fa = Math.round(a * fps);
    if (fa <= frame && fa > last) last = fa;
  }
  if (last < 0) return 1;
  const f = frame - last;
  return f > 30 ? 1 : 1 + 0.09 * Math.exp(-f / 6) * Math.sin(f * 0.55);
};

const ENTER_SPRING = { damping: 15, stiffness: 110, mass: 0.9 };

/** Entrance/exit transform for an actor or a prop. Returns the transform pieces and opacity. */
const entrance = (kind: Actor["enter"], p: number, a: Actor, boxW: number, boxH: number) => {
  const q = 1 - p;
  switch (kind) {
    case "left": return { tx: -q * (a.x * W + boxW * 0.7), ty: 0, s: 1, o: p > 0.001 ? 1 : 0 };
    case "right": return { tx: q * ((1 - a.x) * W + boxW * 0.7), ty: 0, s: 1, o: p > 0.001 ? 1 : 0 };
    case "pop": return { tx: 0, ty: 0, s: Math.max(0, p), o: p > 0.001 ? 1 : 0 };
    case "none": return { tx: 0, ty: 0, s: 1, o: 1 };
    case "rise":
    default: return { tx: 0, ty: q * boxH * 0.55, s: 1, o: Math.min(1, p * 2.2) };
  }
};

const ReactionBubble: React.FC<{ icon: string; at: number; size: number; side: 1 | -1 }> = ({ icon, at, size, side }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const f = frame - Math.round(at * fps);
  if (f < 0) return null;
  const s = spring({ frame: f, fps, config: { damping: 12, stiffness: 170 } }); // ≤ ~8% overshoot (layout.ts allows for it)
  const bob = Math.sin((f / fps) * 2.6) * 6;
  const wob = Math.sin((f / fps) * 3.1) * 3;
  return (
    <div style={{ position: "absolute", width: size, height: size, left: -size / 2, top: -size / 2,
                  transform: `translateY(${bob}px) rotate(${wob * side}deg) scale(${s})`, transformOrigin: `${side > 0 ? 20 : 80}% 100%` }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: "50%", background: "#fff",
                    boxShadow: "0 14px 30px rgba(0,0,0,.30), inset 0 -6px 0 rgba(20,33,61,.08)" }} />
      <div style={{ position: "absolute", width: size * 0.26, height: size * 0.26, background: "#fff", bottom: -size * 0.04,
                    left: side > 0 ? size * 0.08 : undefined, right: side < 0 ? size * 0.08 : undefined,
                    transform: `rotate(${side > 0 ? 35 : -35}deg) skewX(${side > 0 ? 20 : -20}deg)`, borderRadius: 6 }} />
      <div style={{ position: "absolute", inset: size * 0.13 }}>
        <Icon src={icon} size={size * 0.74} shadow={false} />
      </div>
    </div>
  );
};

export const ActorView: React.FC<{ actor: Actor; index: number; listen?: number; reactionPos?: ReactionPos | null }> = ({
  actor: a, index, listen = 0, reactionPos,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const { boxW, boxH, left, top } = actorBox(a);
  const start = Math.round((a.at ?? 0) * fps);
  const kind = a.enter ?? "rise";
  let p = kind === "none" ? 1 : spring({ frame: frame - start, fps, config: kind === "pop" ? { damping: 10, stiffness: 140 } : ENTER_SPRING });
  if (frame < start && kind !== "none") p = 0;
  if (a.exit !== undefined) {
    const e = spring({ frame: frame - Math.round(a.exit * fps), fps, config: { damping: 16, stiffness: 120 } });
    p = Math.min(p, 1 - e);
  }
  const en = entrance(kind, p, a, boxW, boxH);
  if (en.o <= 0 || en.s <= 0.001) return null;

  // No lip movement: the speaker gets a pop + a warm rim glow; listeners are dimmed a little.
  const phase = index * 1.9 + a.x * 3;
  const tw = talkWeight(frame, fps, a.talk);
  const pop = speakerPop(frame, fps, a.talk);
  const dimW = Math.max(a.dim ? 1 : 0, listen * (1 - tw) * 0.6);
  const breathe = Math.sin((t * 2 * Math.PI) / 3.3 + phase);
  const sway = Math.sin((t * 2 * Math.PI) / 5.2 + phase) * (0.6 + 0.5 * tw);
  const sy = 1 + 0.013 * breathe;
  const sx = 1 - 0.004 * breathe;
  const blinkPeriod = 92 + (index % 3) * 13;
  const blinking = !!a.blink && (frame + 23 + index * 41) % blinkPeriod < 4;
  const fadeBottom = (a.y ?? 1) < 0.975;
  const mask = fadeBottom ? "linear-gradient(to top, transparent 0%, black 15%)" : undefined;
  const layer = (src: string | undefined, on: boolean) =>
    src ? (
      <Img src={staticFile(src)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "contain",
                                          objectPosition: "50% 100%", opacity: on ? 1 : 0 }} />
    ) : null;
  const rp: ReactionPos = reactionPos ?? { side: a.x < 0.6 ? 1 : -1, xf: 0.3, dy: 0 };
  const side = rp.side;
  const bubbleSize = Math.max(130, boxW * 0.3);
  const glow = tw > 0.01 ? ` drop-shadow(0 0 ${10 + 14 * tw}px rgba(255,226,170,${(0.75 * tw).toFixed(3)}))` : "";
  const light = dimW > 0.01 ? ` brightness(${(1 - 0.36 * dimW).toFixed(3)}) saturate(${(1 - 0.3 * dimW).toFixed(3)})`
              : tw > 0.01 ? ` brightness(${(1 + 0.05 * tw).toFixed(3)})` : "";

  return (
    <div style={{ position: "absolute", left, top, width: boxW, height: boxH, opacity: en.o,
                  transform: `translate(${en.tx}px, ${en.ty}px)` }}>
      {fadeBottom ? (
        <div style={{ position: "absolute", left: boxW * 0.08, right: boxW * 0.08, bottom: -boxH * 0.035, height: boxH * 0.08,
                      borderRadius: "50%", background: "radial-gradient(ellipse, rgba(0,0,0,.45) 0%, rgba(0,0,0,0) 70%)" }} />
      ) : null}
      <div style={{ position: "absolute", inset: 0, transformOrigin: "50% 100%",
                    transform: `scale(${en.s * pop}) rotate(${sway}deg) scale(${sx}, ${sy})` }}>
        <div style={{ position: "absolute", inset: 0, transform: a.flip ? "scaleX(-1)" : undefined,
                      filter: `drop-shadow(0 26px 34px rgba(0,0,0,.38))${glow}${light}`,
                      WebkitMaskImage: mask, maskImage: mask }}>
          {layer(a.src, !blinking)}
          {layer(a.blink, blinking)}
        </div>
      </div>
      {a.reaction ? (
        <div style={{ position: "absolute", left: boxW * (0.5 + side * rp.xf), top: boxH * 0.02 + rp.dy }}>
          <ReactionBubble icon={a.reaction.icon} at={a.reaction.at} size={bubbleSize} side={side} />
        </div>
      ) : null}
    </div>
  );
};

/** A speech bubble (≤4 words) at the spot the layout solver picked (clear of props, reactions and faces). */
export const SpeechBubble: React.FC<{ box: BubbleBox; text: string; at: number }> = ({ box, text, at }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const f = frame - Math.round(at * fps);
  if (f < 0) return null;
  const s = spring({ frame: f, fps, config: { damping: 13, stiffness: 160 } });
  const bob = Math.sin((f / fps) * 2.4) * 5;
  const { cx, bottom, width, height, fontSize, tailX } = box;
  return (
    <div style={{ position: "absolute", left: cx - width / 2, top: bottom - height, width, height,
                  transformOrigin: `${50 + (tailX / width) * 100}% 100%`, transform: `translateY(${bob}px) scale(${s})` }}>
      <div style={{ position: "absolute", bottom: -24, left: width / 2 + tailX - 26, width: 52, height: 52, background: "#fff",
                    transform: "rotate(45deg)", borderRadius: 8, boxShadow: "0 18px 40px rgba(0,0,0,.25)" }} />
      <div style={{ position: "absolute", inset: 0, background: "#fff", borderRadius: 44, padding: "0 30px", display: "flex",
                    alignItems: "center", justifyContent: "center", textAlign: "center", textWrap: "balance",
                    fontFamily: fonts.heading, fontWeight: 800, fontSize, lineHeight: 1.12, color: colors.ink,
                    boxShadow: "0 18px 40px rgba(0,0,0,.32), inset 0 -8px 0 rgba(20,33,61,.07)" }}>
        {text}
      </div>
    </div>
  );
};

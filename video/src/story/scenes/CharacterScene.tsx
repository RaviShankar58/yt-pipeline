import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { CharacterShot, Prop } from "../types";
import { ActorView, SpeechBubble, talkWeight } from "./Actor";
import { clamp, easeInOut, H, Icon, Pill, W } from "./common";
import { layoutCharacterShot, pillFont } from "./layout";
import { SetView } from "./SetView";

/** A prop; `move` is the solver's nudge, `pill` the label pill's centre relative to the prop's centre (px). */
export const PropView: React.FC<{ p: Prop; index: number; move?: { dx: number; dy: number }; pill?: { dx: number; dy: number } }> = ({
  p, index, move = { dx: 0, dy: 0 }, pill,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const f = frame - Math.round((p.at ?? 0) * fps);
  if (f < 0) return null;
  const t = f / fps;
  const size = p.size * W;
  const anim = p.anim ?? "pop";
  const phase = index * 1.3;
  let tx = 0, ty = 0, s = 1, rot = p.rotate ?? 0, o = 1;
  const bob = Math.sin(t * 2.2 + phase) * size * 0.035;
  switch (anim) {
    case "pop": {
      const k = spring({ frame: f, fps, config: { damping: 9, stiffness: 150 } });
      s = k;
      rot += (1 - k) * -25 + Math.sin(t * 1.7 + phase) * 2;
      ty = bob;
      break;
    }
    case "float": {
      o = interpolate(f, [0, 12], [0, 1], clamp);
      ty = bob * 1.6 + (1 - o) * 40;
      rot += Math.sin(t * 1.4 + phase) * 4;
      break;
    }
    case "drop": {
      const k = spring({ frame: f, fps, config: { damping: 7, stiffness: 120, mass: 0.8 } });
      ty = (1 - k) * -(p.y * H + size);
      rot += (1 - k) * 30;
      break;
    }
    case "shake": {
      const k = spring({ frame: f, fps, config: { damping: 10, stiffness: 160 } });
      s = k;
      const cycle = f % 36;
      rot += cycle < 12 ? Math.sin(cycle * 1.6) * 10 * (1 - cycle / 12) : 0;
      break;
    }
    case "slide-left":
    case "slide-right": {
      const dir = anim === "slide-left" ? -1 : 1;
      const k = spring({ frame: f, fps, config: { damping: 18, stiffness: 70 } });
      const startX = dir < 0 ? W + size - p.x * W : -size - p.x * W;
      tx = (1 - k) * startX + dir * t * size * 0.12;
      ty = bob * 0.6;
      rot += Math.sin(t * 2 + phase) * 2;
      break;
    }
  }
  const scale = s;
  return (
    <div style={{ position: "absolute", left: p.x * W + move.dx - size / 2, top: p.y * H + move.dy - size / 2, width: size, height: size, opacity: o,
                  transform: `translate(${tx}px, ${ty}px) rotate(${rot}deg) scale(${scale})`, transformOrigin: "50% 80%" }}>
      <Icon src={p.src} size={size} />
      {p.label ? (
        <div style={{ position: "absolute", left: size / 2 + (pill?.dx ?? 0), top: size / 2 + (pill?.dy ?? size * 0.48 + pillFont(size) * 0.86),
                      transform: "translate(-50%, -50%)" }}>
          <Pill text={p.label} size={pillFont(size)} />
        </div>
      ) : null}
    </div>
  );
};

const Sign: React.FC<{ text: string; x: number; y: number }> = ({ text, x, y }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const k = spring({ frame: frame - 4, fps, config: { damping: 8, stiffness: 90 } });
  const swing = Math.sin((frame / fps) * 1.8) * 2.2 * k + (1 - k) * -14;
  const fontSize = text.length > 10 ? 64 : 84;
  return (
    <div style={{ position: "absolute", left: x * W, top: y * H, transform: `translate(-50%, -50%) translateY(${(1 - k) * -260}px)` }}>
      <div style={{ transformOrigin: "50% -120px", transform: `rotate(${swing}deg)`, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ display: "flex", gap: 260, height: 90, marginBottom: -6 }}>
          <div style={{ width: 6, background: "linear-gradient(#cfd6e6, #8a93a8)", transform: "rotate(12deg)", transformOrigin: "50% 100%" }} />
          <div style={{ width: 6, background: "linear-gradient(#cfd6e6, #8a93a8)", transform: "rotate(-12deg)", transformOrigin: "50% 100%" }} />
        </div>
        <div style={{ padding: "22px 56px", borderRadius: 26, background: `linear-gradient(180deg, #22355f 0%, ${colors.ink} 100%)`,
                      border: `6px solid ${colors.marigold}`, color: colors.white, fontFamily: fonts.heading, fontWeight: 800,
                      fontSize, letterSpacing: 6, whiteSpace: "nowrap",
                      boxShadow: "0 24px 50px rgba(0,0,0,.45), 0 0 50px rgba(252,163,17,.35), inset 0 2px 0 rgba(255,255,255,.2)",
                      textShadow: "0 0 24px rgba(252,163,17,.55)" }}>
          {text}
        </div>
      </div>
    </div>
  );
};

export const CharacterScene: React.FC<{ p: CharacterShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const [z0, z1] = p.zoom ?? [1, 1.04];
  const talkW = p.actors.map((a) => talkWeight(frame, fps, a.talk));
  const listenFor = (i: number) => Math.max(0, ...talkW.filter((_, j) => j !== i));
  const z = interpolate(frame, [0, Math.max(1, dur)], [z0, z1], { ...clamp, easing: easeInOut });
  const focusX = p.actors.length ? p.actors.reduce((s, a) => s + a.x, 0) / p.actors.length : 0.5;
  const props = p.props ?? [];
  const bubble = p.bubble && p.actors[p.bubble.actor] ? p.bubble : null;
  const lay = useMemo(() => layoutCharacterShot(p), [p]);
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <SetView set={p.set} dur={dur} focusX={focusX} zoom={1 + (z - 1) * 0.45} />
      <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: `${focusX * 100}% 45%` }}>
        {p.sign ? <Sign {...p.sign} /> : null}
        {props.map((pr, i) => (pr.behind ? <PropView key={`b${i}`} p={pr} index={i} move={lay.props[i]} pill={lay.pills[i]} /> : null))}
        {p.actors.map((a, i) => <ActorView key={i} actor={a} index={i} listen={listenFor(i)} reactionPos={lay.reactions[i]} />)}
        {props.map((pr, i) => (!pr.behind ? <PropView key={`f${i}`} p={pr} index={i} move={lay.props[i]} pill={lay.pills[i]} /> : null))}
        {bubble && lay.bubble ? <SpeechBubble box={lay.bubble} text={bubble.text} at={bubble.at ?? 0.3} /> : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

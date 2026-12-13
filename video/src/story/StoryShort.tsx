import React, { useMemo } from "react";
import { AbsoluteFill, Audio, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { brand, colors, fonts } from "../brand";
import { Captions } from "./Captions";
import { ShotView } from "./registry";
import { clamp, easeInOut, easeOut, Grain, H, W } from "./scenes/common";
import type { ShotEntry, StoryShortProps, Transition, Word } from "./types";

// StoryShort: a vertical Short made of shots acted out per line (scene library v1). See types.ts for the contract.

export const TRANSITION_FRAMES: Record<Transition, number> = { cut: 0, fade: 8, zoom: 10, whip: 8, slide: 10 };

/** How `cur` enters over `prev`: map → map always cuts (the map camera carries the continuity). */
const transitionOf = (prev: ShotEntry | undefined, cur: ShotEntry | undefined): Transition => {
  if (!prev || !cur) return "cut";
  if (prev.shot.type === "map" && cur.shot.type === "map") return "cut";
  return cur.transition ?? "fade";
};

/** Wraps a shot: animates its entrance (first `tin` frames) and its exit under the next shot (after `dur`). */
const TransitionFrame: React.FC<{
  kindIn: Transition; tin: number; kindOut: Transition; tout: number; dur: number; children: React.ReactNode;
}> = ({ kindIn, tin, kindOut, tout, dur, children }) => {
  const f = useCurrentFrame();
  let opacity = 1, tx = 0, ty = 0, scale = 1, blur = 0, bright = 1;
  if (tin > 0 && f < tin) {
    const p = interpolate(f, [0, tin], [0, 1], { ...clamp, easing: kindIn === "whip" ? easeInOut : easeOut });
    if (kindIn === "fade") opacity = p;
    if (kindIn === "zoom") { opacity = Math.min(1, p * 1.8); scale = 1.3 - 0.3 * p; blur = (1 - p) * 10; }
    if (kindIn === "whip") { tx = (1 - p) * W; blur = Math.sin(p * Math.PI) * 14; }
    if (kindIn === "slide") { ty = (1 - p) * H; }
  }
  if (tout > 0 && f >= dur) {
    const q = interpolate(f, [dur, dur + tout], [0, 1], { ...clamp, easing: kindOut === "whip" ? easeInOut : easeOut });
    if (kindOut === "zoom") { scale *= 1 + 0.35 * q; blur = q * 8; }
    if (kindOut === "whip") { tx = -q * W; blur = Math.sin(q * Math.PI) * 14; }
    if (kindOut === "slide") { ty = -q * H * 0.3; bright = 1 - 0.5 * q; }
    if (kindOut === "fade") { bright = 1 - 0.25 * q; }
  }
  const filters = [blur > 0.3 ? `blur(${blur.toFixed(1)}px)` : "", bright < 0.999 ? `brightness(${bright.toFixed(3)})` : ""].filter(Boolean).join(" ");
  return (
    <AbsoluteFill style={{ opacity, transform: tx || ty || scale !== 1 ? `translate(${tx}px, ${ty}px) scale(${scale})` : undefined,
                           filter: filters || undefined, boxShadow: kindIn === "slide" && f < tin ? "0 -30px 60px rgba(0,0,0,.5)" : undefined }}>
      {children}
    </AbsoluteFill>
  );
};

/** Speech spans (seconds) from the word timings, short gaps merged. */
const speechSpans = (words: Word[]) => {
  const spans: [number, number][] = [];
  for (const w of words) {
    const last = spans[spans.length - 1];
    if (last && w.start - last[1] < 0.35) last[1] = Math.max(last[1], w.end);
    else spans.push([w.start, w.end]);
  }
  return spans;
};

const Music: React.FC<{ src: string; volume: number; duck: boolean; total: number; fps: number; words: Word[] }> = ({
  src, volume, duck, total, fps, words,
}) => {
  const spans = useMemo(() => speechSpans(words), [words]);
  return (
    <Audio src={staticFile(src)} loop volume={(f) => {
      const t = f / fps;
      let gain = 1;
      if (duck && spans.length) {
        let near = Infinity;
        for (const [a, b] of spans) near = Math.min(near, t < a ? a - t : t > b ? t - b : 0);
        gain = 0.5 + 0.5 * Math.min(1, Math.max(0, (near - 0.1) / 0.3)); // half under speech, full in pauses
      }
      const fadeIn = Math.min(1, f / fps); // 1 s
      const fadeOut = Math.min(1, Math.max(0, (total - f) / (1.5 * fps))); // 1.5 s
      return Math.min(1, Math.max(0, volume * gain * fadeIn * fadeOut));
    }} />
  );
};

const Watermark: React.FC = () => (
  <div style={{ position: "absolute", left: 42, top: 58, display: "flex", alignItems: "center", gap: 12, opacity: 0.62,
                fontFamily: fonts.heading, fontWeight: 700, fontSize: 30, color: colors.white, letterSpacing: 0.5,
                textShadow: "0 2px 8px rgba(0,0,0,.65)" }}>
    <div style={{ width: 12, height: 12, borderRadius: "50%", background: colors.marigold, boxShadow: "0 0 10px rgba(252,163,17,.8)" }} />
    {brand.handle}
  </div>
);

export const StoryShort: React.FC<StoryShortProps> = (p) => {
  const shots = p.shots ?? [];
  return (
    <AbsoluteFill style={{ backgroundColor: colors.ink }}>
      {shots.map((e, i) => {
        const prev = shots[i - 1], next = shots[i + 1];
        const kindIn = i === 0 ? "cut" : transitionOf(prev, e);
        const kindOut = transitionOf(e, next);
        const tin = TRANSITION_FRAMES[kindIn];
        const tout = next ? TRANSITION_FRAMES[kindOut] : 0;
        const total = e.durationInFrames + tout;
        return (
          <Sequence key={e.id ?? i} from={e.from} durationInFrames={total} name={`${e.id} ${e.shot.type}`}>
            <TransitionFrame kindIn={kindIn} tin={tin} kindOut={kindOut} tout={tout} dur={e.durationInFrames}>
              <ShotView shot={e.shot} dur={total} />
            </TransitionFrame>
          </Sequence>
        );
      })}
      <Grain opacity={0.06} />
      <Captions words={p.captions?.words ?? []} style={p.captions?.style ?? "pop"} />
      {p.watermark !== false ? <Watermark /> : null}
      {p.voice ? <Audio src={staticFile(p.voice)} /> : null}
      {p.music ? <Music src={p.music.src} volume={p.music.volume} duck={p.music.duck !== false} total={p.durationInFrames}
                        fps={p.fps} words={p.captions?.words ?? []} /> : null}
      {(p.sfx ?? []).map((s, i) => (
        <Sequence key={`sfx${i}`} from={Math.max(0, Math.round(s.at * p.fps))} name={`sfx ${s.src}`}>
          <Audio src={staticFile(s.src)} volume={s.volume ?? 0.5} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

export const storyShortDefaults: StoryShortProps = {
  fps: 30,
  durationInFrames: 150,
  voice: "",
  shots: [
    { id: "S1", from: 0, durationInFrames: 75, shot: { type: "title", props: { text: "Imagine…", sub: "a world explained simply", style: "imagine" } } },
    { id: "S2", from: 75, durationInFrames: 75, transition: "zoom",
      shot: { type: "counter", props: { to: 1000000, label: "people watching", suffix: "+" } } },
  ],
  captions: { words: [] },
};

import React from "react";
import {
  AbsoluteFill, Audio, Easing, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { brand, colors, fonts } from "../brand";
import { BrandLogo, EndCard, EndCardProps } from "./EndCard";

// ---- Props (built by pipeline/stages/render.py; all times in frames unless noted) ----
export type CaptionWord = { t: string; s: number; e: number };           // seconds
export type CaptionChunk = { s: number; e: number; words: CaptionWord[]; who?: string; asker?: boolean }; // seconds; who = speaker name
export type ShortScene = {
  id: string; role: string; from: number; dur: number;
  onScreen: string; highlight: string; sources: string;
  visual: { kind: "video" | "image" | "none"; src: string; rate: number;
            type: "stock" | "number" | "text"; number: string; numberLabel: string };
};
export type ShortProps = {
  fps: number; durationInFrames: number; audio: string; tag: string;
  scenes: ShortScene[]; chunks: CaptionChunk[];
  endCard: (Omit<EndCardProps, "logo"> & { from: number }) | null;  // appended after the voice ends
  music: { src: string; speech: number[][]; gain?: number } | null;  // background track; speech = [start, end] frames; gain scales the volume
};

export const shortDefaults: ShortProps = {
  fps: 30, durationInFrames: 150, audio: "", tag: "KYUN HUA?", chunks: [], endCard: null, music: null,
  scenes: [{ id: "S1", role: "hook", from: 0, dur: 150, onScreen: "Gold sasta, phir bhi notice?", highlight: "notice?",
             sources: "RBI", visual: { kind: "none", src: "", rate: 1, type: "text", number: "", numberLabel: "" } }],
};

// Shorts UI covers the top ~200px, the right ~150px (buttons) and the bottom ~380px (title, channel).
const SAFE = { top: 230, side: 70, right: 170, bottom: 400 };
const FADE = 8;

const Background: React.FC<{ scene: ShortScene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, scene.dur + FADE], [1.0, 1.1], { extrapolateRight: "clamp" });
  const opacity = interpolate(frame, [0, FADE], [0, 1], { extrapolateRight: "clamp" });
  const v = scene.visual;
  const media: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover", transform: `scale(${scale})` };
  return (
    <AbsoluteFill style={{ opacity, backgroundColor: colors.ink }}>
      {v.kind === "video" && v.src ? (
        <OffthreadVideo src={staticFile(v.src)} muted playbackRate={v.rate} style={media} />
      ) : v.kind === "image" && v.src ? (
        <Img src={staticFile(v.src)} style={media} />
      ) : null}
      <AbsoluteFill style={{ background: `linear-gradient(180deg, rgba(20,33,61,.70) 0%, rgba(20,33,61,.30) 30%,
        rgba(20,33,61,.45) 55%, rgba(20,33,61,.93) 100%)` }} />
    </AbsoluteFill>
  );
};

export const Highlighted: React.FC<{ text: string; word: string }> = ({ text, word }) => {
  const w = word.trim().toLowerCase();
  return (
    <>
      {text.split(" ").map((t, i) => (
        <span key={i} style={{ color: w && t.toLowerCase().replace(/[^\p{L}\p{N}₹%.]/gu, "") ===
                                 w.replace(/[^\p{L}\p{N}₹%.]/gu, "") ? colors.marigold : colors.white }}>
          {t}{" "}
        </span>
      ))}
    </>
  );
};

const parseNumber = (s: string) => {
  const m = s.match(/(\d[\d,]*(?:\.\d+)?)/);
  if (!m) return null;
  const raw = m[1];
  const decimals = raw.includes(".") ? raw.split(".")[1].length : 0;
  return { value: parseFloat(raw.replace(/,/g, "")), decimals, prefix: s.slice(0, m.index), suffix: s.slice((m.index ?? 0) + raw.length), grouped: raw.includes(",") };
};

export const BigNumber: React.FC<{ number: string; label: string }> = ({ number, label }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = parseNumber(number);
  const prog = interpolate(frame, [4, 4 + fps * 0.9], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  let shown = number;
  if (p) {
    const v = p.value * prog;
    const body = p.grouped ? v.toLocaleString("en-IN", { maximumFractionDigits: p.decimals, minimumFractionDigits: p.decimals })
                           : v.toFixed(p.decimals);
    shown = `${p.prefix}${body}${p.suffix}`;
  }
  const pop = spring({ frame, fps, config: { damping: 12 } });
  return (
    <div style={{ textAlign: "center", transform: `scale(${0.7 + 0.3 * pop})` }}>
      <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: number.length > 9 ? 140 : 190, color: colors.marigold,
                    lineHeight: 1, textShadow: "0 8px 30px rgba(0,0,0,.45)" }}>{shown}</div>
      {label ? <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 52, color: colors.white, marginTop: 18 }}>{label}</div> : null}
    </div>
  );
};

const SceneText: React.FC<{ scene: ShortScene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const exit = interpolate(frame, [scene.dur - 6, scene.dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const isHook = scene.role === "hook";
  return (
    <AbsoluteFill style={{ padding: `${SAFE.top + 170}px ${SAFE.right}px 0 ${SAFE.side}px`, alignItems: "center", opacity: exit }}>
      <div style={{ transform: `translateY(${(1 - enter) * 40}px)`, opacity: enter, width: "100%", textAlign: "center" }}>
        {scene.visual.type === "number" && scene.visual.number ? (
          <BigNumber number={scene.visual.number} label={scene.visual.numberLabel} />
        ) : (
          <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: isHook ? 92 : 80, lineHeight: 1.12,
                        textShadow: "0 6px 24px rgba(0,0,0,.55)" }}>
            <Highlighted text={scene.onScreen} word={scene.highlight} />
          </div>
        )}
        {scene.visual.type === "number" && scene.onScreen ? (
          <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 50, marginTop: 30, color: colors.paper }}>
            <Highlighted text={scene.onScreen} word={scene.highlight} />
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// Speaker tag colours: the asker (Tinku) wears teal, the explainer (Pinku) marigold.
const TEAL = "#2A9D8F";
export const Captions: React.FC<{ chunks: CaptionChunk[]; top?: number }> = ({ chunks, top = 1150 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const chunk = chunks.find((c) => t >= c.s && t < c.e);
  if (!chunk) return null;
  const pop = spring({ frame: frame - Math.round(chunk.s * fps), fps, config: { damping: 15, stiffness: 200 } });
  return (
    <AbsoluteFill style={{ top, height: 260, alignItems: "center", padding: `0 ${SAFE.right}px 0 ${SAFE.side + 30}px` }}>
      <div style={{ transform: `scale(${0.92 + 0.08 * pop})`, textAlign: "center", fontFamily: fonts.heading, fontWeight: 800,
                    fontSize: 66, lineHeight: 1.18, WebkitTextStroke: "2px rgba(0,0,0,.6)",
                    textShadow: "0 4px 14px rgba(0,0,0,.8)" }}>
        {chunk.who ? (
          <div style={{ display: "inline-block", fontSize: 34, fontWeight: 800, letterSpacing: 2, WebkitTextStroke: "0",
                        textShadow: "none", color: chunk.asker ? colors.white : colors.ink,
                        background: chunk.asker ? TEAL : colors.marigold,
                        padding: "4px 20px", borderRadius: 30, marginBottom: 10 }}>{chunk.who.toUpperCase()}</div>
        ) : null}
        <div>
          {chunk.words.map((w, i) => (
            <span key={i} style={{ color: t >= w.s ? (t < w.e ? colors.marigold : colors.white) : "rgba(255,255,255,.55)" }}>
              {w.t}{" "}
            </span>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// Channel name in the top-left corner (the "KYUN HUA?" tag was dropped on 2026-12-06).
export const BRAND_TOP = 110;
export const TopBar: React.FC = () => (
  <AbsoluteFill style={{ top: BRAND_TOP, left: 44, width: 600, height: 76, flexDirection: "row", alignItems: "center", gap: 16 }}>
    <div style={{ width: 72, height: 72, position: "relative", overflow: "hidden", borderRadius: "50%" }}>
      <BrandLogo variant={brand.logo} size={72} />
    </div>
    <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 34, color: colors.white,
                  textShadow: "0 2px 10px rgba(0,0,0,.5)" }}>{brand.name}</div>
  </AbsoluteFill>
);

// Source label: small, bottom-right (links are in the description).
export const SourceTag: React.FC<{ text: string; style?: React.CSSProperties }> = ({ text, style }) =>
  text ? (
    <div style={{ position: "absolute", fontFamily: fonts.body, fontWeight: 600, fontSize: 26, color: "rgba(245,241,232,.9)",
                  background: "rgba(20,33,61,.7)", padding: "4px 14px", borderRadius: 8, ...style }}>Source: {text}</div>
  ) : null;
const Sources: React.FC<{ text: string }> = ({ text }) => <SourceTag text={text} style={{ right: SAFE.right, top: 1450 }} />;

export const Progress: React.FC<{ total: number }> = ({ total }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ top: 1912, height: 8, background: "rgba(255,255,255,.15)" }}>
      <div style={{ width: `${(frame / total) * 100}%`, height: "100%", background: colors.marigold }} />
    </AbsoluteFill>
  );
};

// Background music: only there to fill the gaps. ~8% volume in pauses, ~3.5% under speech.
const MUSIC_HIGH = 0.085, MUSIC_LOW = 0.035, RAMP = 8;
export const Music: React.FC<{ src: string; speech: number[][]; total: number; gain?: number }> = ({ src, speech, total, gain = 1 }) => (
  <Audio src={staticFile(src)} loop volume={(f) => {
    let near = Infinity;
    for (const [s, e] of speech) {
      const d = f < s ? s - f : f > e ? f - e : 0;
      if (d < near) near = d;
    }
    const base = near >= RAMP ? MUSIC_HIGH : MUSIC_LOW + (MUSIC_HIGH - MUSIC_LOW) * (near / RAMP);
    const fadeIn = Math.min(1, f / 15);
    const fadeOut = Math.min(1, (total - f) / 30);
    return Math.min(0.2, Math.max(0, base * gain * fadeIn * fadeOut));
  }} />
);

export const Short: React.FC<ShortProps> = ({ audio, scenes, chunks, tag, durationInFrames, endCard, music }) => (
  <AbsoluteFill style={{ backgroundColor: colors.ink }}>
    {scenes.map((sc) => (
      <Sequence key={`bg-${sc.id}`} from={Math.max(0, sc.from - FADE)} durationInFrames={sc.dur + FADE}>
        <Background scene={{ ...sc, dur: sc.dur }} />
      </Sequence>
    ))}
    <TopBar />
    {scenes.map((sc) => (
      <Sequence key={`tx-${sc.id}`} from={sc.from} durationInFrames={sc.dur}>
        <SceneText scene={sc} />
        {sc.role === "close" ? null : <Sources text={sc.sources} />}
      </Sequence>
    ))}
    <Captions chunks={chunks} />
    {endCard ? (
      <Sequence from={endCard.from}>
        <EndCard {...endCard} logo={brand.logo} />
      </Sequence>
    ) : null}
    <Progress total={durationInFrames} />
    {audio ? <Audio src={staticFile(audio)} /> : null}
    {music ? <Music src={music.src} speech={music.speech} total={durationInFrames} gain={music.gain} /> : null}
  </AbsoluteFill>
);

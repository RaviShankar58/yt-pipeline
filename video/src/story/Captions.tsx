import React, { useMemo } from "react";
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../brand";
import type { Word } from "./types";

// Word-by-word captions in the bottom band of the frame (centre ≈ y 1580, i.e. the top of the bottom ~22%).
// pop: 1–3 big uppercase words, the spoken word in marigold with a small pop.
// line: up to ~6 words, the spoken word on a marigold pill.

export const CAPTION_CENTER = 1580;
const OUTLINE = "#0b1020";

type Chunk = { words: Word[]; start: number; end: number };

const ENDS_PHRASE = /[.,!?;:…]["')\]]?$/;

export const chunkWords = (words: Word[], maxWords: number, maxChars: number): Chunk[] => {
  const chunks: Chunk[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (cur.length) chunks.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end });
    cur = [];
  };
  for (const w of words) {
    if (!w.text.trim()) continue;
    if (cur.length) {
      const prev = cur[cur.length - 1];
      const chars = cur.reduce((s, x) => s + x.text.length + 1, 0) + w.text.length;
      // A short phrase-ending word ("it,", "on.") may join a full chunk rather than stand alone.
      const tail = ENDS_PHRASE.test(w.text) && w.text.length <= 4 && cur.length <= maxWords && chars <= maxChars + 5;
      if (ENDS_PHRASE.test(prev.text) || w.start - prev.end > 0.35 || ((cur.length >= maxWords || chars > maxChars) && !tail)) flush();
    }
    cur.push(w);
  }
  flush();
  // Each chunk stays until the next one starts (short gaps) or 0.6 s after its last word.
  for (let i = 0; i < chunks.length; i++) {
    const next = chunks[i + 1];
    chunks[i].end = next ? Math.min(next.start, chunks[i].end + 0.6) : chunks[i].end + 0.6;
  }
  return chunks;
};

const stroke = (px: number): React.CSSProperties => ({ WebkitTextStroke: `${px}px ${OUTLINE}`, paintOrder: "stroke fill" });

export const Captions: React.FC<{ words: Word[]; style?: "pop" | "line" }> = ({ words, style = "pop" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const pop = style !== "line";
  const chunks = useMemo(() => chunkWords(words, pop ? 3 : 6, pop ? 19 : 34), [words, pop]);
  const ci = chunks.findIndex((c) => t >= c.start - 0.04 && t < c.end);
  if (ci < 0) return null;
  const c = chunks[ci];
  const enter = spring({ frame: frame - Math.round(c.start * fps), fps, config: { damping: 13, stiffness: 220 } });
  // Active word: the last word whose start has passed (it stays lit through short gaps).
  let ai = -1;
  c.words.forEach((w, i) => { if (t >= w.start - 0.02) ai = i; });
  const chars = c.words.reduce((s, w) => s + w.text.length, 0) + c.words.length - 1;
  const fontSize = pop ? Math.min(104, Math.round(930 / (0.68 * Math.max(8, chars)))) : Math.min(66, Math.round(1900 / (0.6 * Math.max(16, chars))));

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 50, right: 50, top: CAPTION_CENTER, transform: `translateY(-50%) translateY(${(1 - enter) * 26}px) scale(${0.86 + 0.14 * enter})`,
                    opacity: Math.min(1, enter * 2), display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "center",
                    columnGap: pop ? fontSize * 0.34 : fontSize * 0.22, rowGap: 6 }}>
        {c.words.map((w, i) => {
          const active = i === ai;
          const wf = frame - Math.round(w.start * fps);
          const k = active ? spring({ frame: wf, fps, config: { damping: 9, stiffness: 260 } }) : 0;
          const text = pop ? w.text.toUpperCase() : w.text;
          if (pop) {
            return (
              <span key={i} style={{ display: "inline-block", fontFamily: fonts.heading, fontWeight: 800, fontSize, lineHeight: 1.08,
                                     color: active ? colors.marigold : colors.white, ...stroke(Math.round(fontSize * 0.16)),
                                     textShadow: `0 ${Math.round(fontSize * 0.07)}px 0 ${OUTLINE}, 0 10px 30px rgba(0,0,0,.55)`,
                                     transform: `scale(${1 + 0.07 * k}) translateY(${-8 * k}px)` }}>
                {text}
              </span>
            );
          }
          return (
            <span key={i} style={{ display: "inline-block", position: "relative", fontFamily: fonts.heading, fontWeight: 800, fontSize,
                                   lineHeight: 1.25, padding: "0 10px", transform: `scale(${1 + 0.06 * k})` }}>
              {active ? (
                <span style={{ position: "absolute", left: 0, right: 0, top: "6%", bottom: "2%", borderRadius: 16, background: colors.marigold,
                               boxShadow: "0 8px 22px rgba(0,0,0,.35)", transform: `scaleX(${0.6 + 0.4 * Math.min(1, k)})` }} />
              ) : null}
              <span style={{ position: "relative", color: active ? colors.ink : colors.white,
                             ...(active ? {} : stroke(Math.round(fontSize * 0.15))),
                             textShadow: active ? undefined : `0 5px 0 ${OUTLINE}, 0 8px 22px rgba(0,0,0,.5)` }}>{text}</span>
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

import React from "react";
import {
  AbsoluteFill, Audio, Easing, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { brand, colors, fonts } from "../brand";
import { EndCard, EndCardProps } from "./EndCard";
import { BigNumber, CaptionChunk, Captions, Highlighted, Music, Progress, SourceTag, TopBar } from "./Short";

// Two-character Short: Tinku (asks, left) and Pinku (explains, right) under a stage panel.
// Built by pipeline/stages/render.py (build_duo_props); times in frames unless noted.

type Role = "asker" | "explainer";
export type Stage = {
  kind: "headlines" | "number" | "compare" | "chain" | "checklist" | "text" | "media";
  title?: string; number?: string; label?: string; before?: string; after?: string; change?: string;
  steps?: string[]; items?: { text: string; ok: boolean }[]; text?: string; highlight?: string;
  media?: { kind: "video" | "image"; src: string; rate: number }; caption?: string;
};
export type StageSpan = { id: string; from: number; dur: number; stage: Stage; sources: string };
export type Line = { id: string; from: number; speechEnd: number; end: number; speaker: Role;
                     speakerPose: string; listenerPose: string };
export type PoseFiles = { src: string; open: string; blink: string };
export type CastMember = { name: string; side: "left" | "right"; poses: Record<string, PoseFiles> };
export type Headline = { publisher: string; title: string; date: string };

export type ShortDuoProps = {
  fps: number; durationInFrames: number; audio: string; chunks: CaptionChunk[];
  endCard: (Omit<EndCardProps, "logo"> & { from: number }) | null;
  music: { src: string; speech: number[][]; gain?: number } | null;
  stages: StageSpan[]; lines: Line[]; cast: Record<Role, CastMember>; endPoses: Record<Role, string>;
  mouth: string; headlines: Headline[];
};

export const shortDuoDefaults: ShortDuoProps = {
  fps: 30, durationInFrames: 120, audio: "", chunks: [], endCard: null, music: null, mouth: "",
  stages: [{ id: "S1", from: 0, dur: 120, sources: "", stage: { kind: "chain", title: "ASLI WAJAH",
             steps: ["RBI repo ↑", "Bank ka rate ↑", "Aapki EMI ↑"] } }],
  lines: [], cast: { asker: { name: "Tinku", side: "left", poses: {} }, explainer: { name: "Pinku", side: "right", poses: {} } },
  endPoses: { asker: "", explainer: "" }, headlines: [],
};

// ---- Layout (1080x1920). YouTube covers the top ~200 px on the right, the right ~170 px buttons
// column lower down and the bottom ~400 px (title); faces stay out of those. ----
const PANEL = { left: 40, top: 220, width: 1000, height: 660 };
const CAPTION_TOP = 900;
const CHAR = { top: 1095, width: 660, height: 880 };
const SPEAKER_SCALE = { speaker: 1.04, listener: 0.86 };
const CHAR_LEFT: Record<Role, number> = { asker: -30, explainer: 430 };
const TEAL = "#2A9D8F";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// ---------------- stage panel ----------------

const useEnter = (delay = 0, damping = 14) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping } });
};

const Title: React.FC<{ text?: string }> = ({ text }) =>
  text ? (
    <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 30, letterSpacing: 3, color: colors.marigold,
                  marginBottom: 22, textTransform: "uppercase" }}>{text}</div>
  ) : null;

const badgeColor = (s: string) => {
  const palette = ["#C1121F", "#2A9D8F", "#6A4C93", "#E76F51", "#264653", "#1D70B8"];
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return palette[h % palette.length];
};

const Headlines: React.FC<{ items: Headline[] }> = ({ items }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const shown = items.slice(0, 3);
  const lines = shown.length >= 3 ? 2 : 3;
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18, width: "100%" }}>
      {shown.map((h, i) => {
        const s = spring({ frame: frame - 6 - i * 16, fps, config: { damping: 12, stiffness: 140 } });
        return (
          <div key={i} style={{ background: "#fff", borderRadius: 22, padding: "20px 26px", boxShadow: "0 12px 30px rgba(0,0,0,.35)",
                                opacity: s, transform: `translateY(${(1 - s) * -40}px) scale(${0.92 + 0.08 * s}) rotate(${i % 2 ? 0.8 : -0.8}deg)` }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
              <div style={{ width: 40, height: 40, borderRadius: 10, background: badgeColor(h.publisher), color: "#fff",
                            fontFamily: fonts.heading, fontWeight: 800, fontSize: 24, display: "flex", alignItems: "center",
                            justifyContent: "center" }}>{h.publisher.slice(0, 1).toUpperCase()}</div>
              <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 28, color: colors.ink }}>{h.publisher}</div>
              {h.date ? <div style={{ fontFamily: fonts.body, fontSize: 24, color: colors.muted }}>· {h.date}</div> : null}
            </div>
            <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 35, lineHeight: 1.3, color: colors.ink,
                          display: "-webkit-box", WebkitLineClamp: lines, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
              {h.title}
            </div>
          </div>
        );
      })}
    </div>
  );
};

const Compare: React.FC<{ st: Stage }> = ({ st }) => {
  const frame = useCurrentFrame();
  const a = useEnter(4);
  const arrow = interpolate(frame, [14, 26], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const b = useEnter(24, 10);
  const c = useEnter(36);
  const Box: React.FC<{ tag: string; value: string; s: number; hot?: boolean }> = ({ tag, value, s, hot }) => (
    <div style={{ textAlign: "center", opacity: s, transform: `scale(${0.8 + 0.2 * s})` }}>
      <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 28, letterSpacing: 2, color: colors.muted }}>{tag}</div>
      <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: value.length > 7 ? 74 : 96, lineHeight: 1.1,
                    color: hot ? colors.marigold : colors.white }}>{value}</div>
    </div>
  );
  return (
    <div style={{ width: "100%", textAlign: "center" }}>
      {st.label ? <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 50, color: colors.white, marginBottom: 34 }}>{st.label}</div> : null}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 30 }}>
        <Box tag="PEHLE" value={st.before ?? ""} s={a} />
        <div style={{ fontSize: 90, color: colors.marigold, opacity: arrow, transform: `translateX(${(1 - arrow) * -30}px)` }}>➜</div>
        <Box tag="AB" value={st.after ?? ""} s={b} hot />
      </div>
      {st.change ? (
        <div style={{ display: "inline-block", marginTop: 40, background: colors.marigold, color: colors.ink, borderRadius: 40,
                      padding: "10px 34px", fontFamily: fonts.heading, fontWeight: 800, fontSize: 48, opacity: c,
                      transform: `scale(${0.7 + 0.3 * c})` }}>{st.change}</div>
      ) : null}
    </div>
  );
};

const Sequential: React.FC<{ count: number; dur: number; children: (i: number, s: number) => React.ReactNode }> = ({ count, dur, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const gap = Math.max(12, Math.min(40, (dur * 0.6) / Math.max(count, 1)));
  return <>{Array.from({ length: count }, (_, i) => children(i, spring({ frame: frame - 4 - i * gap, fps, config: { damping: 13 } })))}</>;
};

const Chain: React.FC<{ st: Stage; dur: number }> = ({ st, dur }) => {
  const steps = st.steps ?? [];
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: "100%" }}>
      <Sequential count={steps.length} dur={dur}>
        {(i, s) => (
          <React.Fragment key={i}>
            {i > 0 ? <div style={{ fontSize: 52, lineHeight: 1, color: colors.marigold, opacity: s, margin: "8px 0" }}>⬇</div> : null}
            <div style={{ width: 800, boxSizing: "border-box", background: i === steps.length - 1 ? "rgba(252,163,17,.16)" : "rgba(255,255,255,.08)",
                          borderLeft: `10px solid ${i === steps.length - 1 ? colors.marigold : TEAL}`, borderRadius: 18, padding: "18px 28px",
                          fontFamily: fonts.heading, fontWeight: 800, fontSize: steps.length > 3 ? 42 : 52, color: colors.white,
                          opacity: s, transform: `translateY(${(1 - s) * 30}px)` }}>{steps[i]}</div>
          </React.Fragment>
        )}
      </Sequential>
    </div>
  );
};

const Checklist: React.FC<{ st: Stage; dur: number }> = ({ st, dur }) => {
  const items = st.items ?? [];
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 26, width: "100%", paddingLeft: 30 }}>
      <Sequential count={items.length} dur={dur}>
        {(i, s) => (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 26, opacity: s, transform: `translateX(${(1 - s) * -40}px)` }}>
            <div style={{ width: 78, height: 78, flex: "0 0 78px", borderRadius: "50%", background: items[i].ok ? TEAL : colors.ledgerRed,
                          color: "#fff", fontSize: 48, fontWeight: 800, display: "flex", alignItems: "center", justifyContent: "center",
                          transform: `scale(${0.6 + 0.4 * s})` }}>{items[i].ok ? "✓" : "✗"}</div>
            <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 48, color: colors.white, lineHeight: 1.2 }}>{items[i].text}</div>
          </div>
        )}
      </Sequential>
    </div>
  );
};

const Media: React.FC<{ st: Stage; dur: number }> = ({ st, dur }) => {
  const frame = useCurrentFrame();
  const m = st.media!;
  const zoom = interpolate(frame, [0, dur], [1.0, 1.08], clamp);
  const style: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover", transform: `scale(${zoom})` };
  return (
    <AbsoluteFill style={{ borderRadius: 36, overflow: "hidden" }}>
      {m.kind === "video" ? <OffthreadVideo src={staticFile(m.src)} muted playbackRate={m.rate} style={style} />
                          : <Img src={staticFile(m.src)} style={style} />}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(20,33,61,0) 45%, rgba(20,33,61,.92) 100%)" }} />
      {st.caption ? (
        <div style={{ position: "absolute", left: 40, right: 40, bottom: 70, textAlign: "center", fontFamily: fonts.heading,
                      fontWeight: 800, fontSize: 62, lineHeight: 1.12, textShadow: "0 4px 18px rgba(0,0,0,.6)" }}>
          <Highlighted text={st.caption} word={st.highlight ?? ""} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const StageView: React.FC<{ span: StageSpan; headlines: Headline[] }> = ({ span, headlines }) => {
  const frame = useCurrentFrame();
  const enter = useEnter(0, 15);
  const fade = interpolate(frame, [0, 6], [0, 1], clamp);
  const st = span.stage;
  const content =
    st.kind === "headlines" ? <Headlines items={headlines} /> :
    st.kind === "number" ? <BigNumber number={st.number ?? ""} label={st.label ?? ""} /> :
    st.kind === "compare" ? <Compare st={st} /> :
    st.kind === "chain" ? <Chain st={st} dur={span.dur} /> :
    st.kind === "checklist" ? <Checklist st={st} dur={span.dur} /> :
    st.kind === "text" ? (
      <div style={{ textAlign: "center", fontFamily: fonts.heading, fontWeight: 800, fontSize: (st.text ?? "").length > 28 ? 74 : 92,
                    lineHeight: 1.12, transform: `scale(${0.85 + 0.15 * enter})` }}>
        <Highlighted text={st.text ?? ""} word={st.highlight ?? ""} />
      </div>
    ) : null;
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      {st.kind === "media" && st.media ? <Media st={st} dur={span.dur} /> : (
        <AbsoluteFill style={{ padding: 44, justifyContent: "center", alignItems: "center" }}>
          <div style={{ width: "100%", transform: `translateY(${(1 - enter) * 24}px)` }}>
            {st.kind !== "headlines" && st.kind !== "media" ? <Title text={st.title} /> : null}
            {content}
          </div>
        </AbsoluteFill>
      )}
      <SourceTag text={span.sources} style={{ right: 18, bottom: 16 }} />
    </AbsoluteFill>
  );
};

// ---------------- characters ----------------

const lineAt = (lines: Line[], frame: number) => {
  let i = -1;
  for (let k = 0; k < lines.length; k++) if (lines[k].from <= frame) i = k;
  return i;
};

const Character: React.FC<{ role: Role; member: CastMember; lines: Line[]; endFrom: number | null; endPose: string; mouth: string }> =
  ({ role, member, lines, endFrom, endPose, mouth }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!lines.length) return null;
  const idx = lineAt(lines, frame);
  const L = lines[Math.max(idx, 0)];
  const P = idx > 0 ? lines[idx - 1] : null;
  const inEnd = endFrom !== null && frame >= endFrom;
  const isSpeaker = L.speaker === role;
  const poseOf = (l: Line) => (l.speaker === role ? l.speakerPose : l.listenerPose);
  const pose = inEnd ? endPose : poseOf(L);
  const prevPose = inEnd ? (P ? poseOf(L) : pose) : P ? poseOf(P) : pose;
  const poseStart = inEnd ? (endFrom as number) : L.from;
  const t = frame - poseStart;
  const pop = pose !== prevPose || inEnd ? spring({ frame: t, fps, config: { damping: 9, stiffness: 170 } }) : 1;
  const wasSpeaker = P ? P.speaker === role : isSpeaker;
  // Who's talking: the speaker stands ~20% bigger and fully lit, the listener smaller and dimmer. On a change of
  // turn the spring overshoots a little, so the new speaker visibly pops forward.
  const turn = spring({ frame: frame - L.from, fps, config: { damping: 10, stiffness: 180 } });
  const weight = (wasSpeaker ? 1 : 0) + ((isSpeaker ? 1 : 0) - (wasSpeaker ? 1 : 0)) * turn;
  const size = inEnd ? 0.98 : SPEAKER_SCALE.listener + (SPEAKER_SCALE.speaker - SPEAKER_SCALE.listener) * weight;
  const light = inEnd ? 1 : 0.7 + 0.3 * Math.min(1, Math.max(0, weight));
  const enter = spring({ frame: frame - (role === "asker" ? 0 : 5), fps, config: { damping: 14 } });
  const breathe = Math.sin(((frame / fps) * 2 * Math.PI) / 3.4 + (role === "asker" ? 0 : 1.7)) * 4;
  const shake = pose.includes("shocked") && t < 14 ? Math.sin(t * 1.9) * 9 * (1 - t / 14) : 0;
  const files = member.poses[pose] ?? Object.values(member.poses)[0];
  if (!files) return null;
  const talking = isSpeaker && frame >= L.from && frame < L.speechEnd && mouth[frame] === "1";
  const blinking = !talking && (frame + (role === "asker" ? 0 : 47)) % 104 < 4;
  const show = talking && files.open ? "open" : blinking && files.blink ? "blink" : "src";
  const layer = (src: string, on: boolean) =>
    src ? <Img src={staticFile(src)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: on ? 1 : 0 }} /> : null;
  return (
    <div style={{ position: "absolute", left: CHAR_LEFT[role], top: CHAR.top + (1 - enter) * 320 + breathe,
                  width: CHAR.width, height: CHAR.height, zIndex: isSpeaker ? 2 : 1, transformOrigin: "50% 100%",
                  transform: `translateX(${shake}px) scale(${size * (0.9 + 0.1 * pop)})`,
                  filter: `brightness(${light}) saturate(${0.75 + 0.25 * light})` }}>
      {layer(files.src, show === "src")}
      {layer(files.open, show === "open")}
      {layer(files.blink, show === "blink")}
    </div>
  );
};

// ---------------- composition ----------------

export const ShortDuo: React.FC<ShortDuoProps> = (p) => {
  const endFrom = p.endCard ? p.endCard.from : null;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 30%, #22345e 0%, ${colors.ink} 70%)` }}>
      <div style={{ position: "absolute", left: PANEL.left, top: PANEL.top, width: PANEL.width, height: PANEL.height,
                    borderRadius: 36, background: "linear-gradient(160deg, #213566 0%, #182a52 100%)",
                    border: "2px solid rgba(255,255,255,.08)", boxShadow: "0 20px 50px rgba(0,0,0,.35)", overflow: "hidden" }}>
        {p.stages.map((s) => (
          <Sequence key={s.id} from={s.from} durationInFrames={s.dur} layout="none">
            <StageView span={s} headlines={p.headlines} />
          </Sequence>
        ))}
      </div>
      <TopBar />
      <Captions chunks={p.chunks} top={CAPTION_TOP} />
      {p.endCard ? (
        <Sequence from={p.endCard.from}>
          <EndCard {...p.endCard} compact logo={brand.logo} />
        </Sequence>
      ) : null}
      {(["asker", "explainer"] as Role[]).map((r) => (
        <Character key={r} role={r} member={p.cast[r]} lines={p.lines} endFrom={endFrom} endPose={p.endPoses[r]} mouth={p.mouth} />
      ))}
      <Progress total={p.durationInFrames} />
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
      {p.music ? <Music src={p.music.src} speech={p.music.speech} total={p.durationInFrames} gain={p.music.gain} /> : null}
    </AbsoluteFill>
  );
};

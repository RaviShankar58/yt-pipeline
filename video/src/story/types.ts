// StoryShort contract: Python (scene crafting / render stage) writes StoryShortProps as JSON; Remotion renders it.
//
// Conventions
// - Asset paths (`src`, `voice`, `icon`, ...) are relative to the render's public dir (each run folder), resolved with
//   staticFile(). An `icon` that does not look like a file path (no image extension) is drawn as text, e.g. "🛢️".
// - Shot placement (`from`, `durationInFrames`) is in frames of the whole video.
// - Times INSIDE a shot (`at`, `talk`, `reaction.at`, `bubble.at`) are seconds from the start of that shot.
// - Caption word times are seconds of the whole video.
// - x/y positions are fractions of the 1080x1920 frame (0..1). Keep important content above y ≈ 0.76: the bottom ~22%
//   belongs to the captions.
//
// Changes against the first draft of the contract (all additive and optional):
// - Prop.behind: draw the prop behind the actors (default: in front).
// - Prop.rotate: a fixed tilt in degrees.
// - Actor.open removed: no lip movement (PLAN §3.5). `talk` windows drive a speaker pop + rim glow instead.
// - Actor.exit (s): the actor leaves (its entrance reversed) at that time.
// - Headlines card.highlight: a phrase of the title that gets a marigold highlighter swipe.
// - Title.accent: a word or phrase of the text drawn in marigold.
// - Counter.duration (s): how long the count runs (default ~60% of the shot, max 2.2 s).
// - Photo.darken: 0..1 extra darkening of the photo (default 0.1).
// - Photo.from/to x,y mean the pan position over the whole photo (0 = left/top edge in view, 1 = right/bottom edge),
//   so a landscape photo can pan across its full width in the vertical frame; scale zooms about that point.
// - Timeline.title: an optional heading above the line.
// - ShotEntry.transition default: "fade"; map → map is always a cut.
// - StoryShortProps.music.duck: music drops to half its volume while words are spoken (default true).
// - StoryShortProps.captions.style default: "pop".
import type { MapSceneProps } from "../map/MapScene";

// Map shots use the map engine's own props unchanged (video/src/map/MapScene.tsx). Its durationInFrames drives the
// camera timing; set it to the shot's durationInFrames.
export type { MapSceneProps };

/** Background of a shot. */
export type Set =
  // A designed backdrop: gradient + horizon/floor + light spot + drifting particles + vignette, coloured by mood.
  | { kind: "stage"; mood: Mood }
  // A full-frame picture (setting, illustration, photo) with a slow push-in. blur in px (0..30), darken 0..1.
  | { kind: "image"; src: string; blur?: number; darken?: number };

export type Mood = "neutral" | "calm" | "tense" | "happy" | "night" | "money" | "nature";

/** A character still placed in a character shot. */
export type Actor = {
  src: string; // pose PNG (transparent), e.g. "chars/tinku/t04_shocked.png"
  blink?: string; // eyes-closed variant; enables an occasional blink when not talking
  x: number; // 0..1 horizontal centre of the character
  y?: number; // 0..1 bottom edge of the still ("feet line"); default 1 = frame bottom. Above ~0.97 the cut edge fades out
  height?: number; // fraction of the frame height (1920 px); default 0.5
  flip?: boolean; // mirror horizontally (face the other way)
  enter?: "left" | "right" | "pop" | "rise" | "none"; // entrance, default "rise"
  at?: number; // s, when the entrance starts (default 0)
  exit?: number; // s, when the actor leaves (entrance reversed); default: stays
  // s windows when this character speaks. No lip movement (owner's rule): the speaker holds a pose that fits the
  // line, gets a quick "speaker pop" (~5% scale bounce) at the start of each window and a soft rim glow while it
  // lasts; the other actors in the shot are slightly dimmed meanwhile.
  talk?: [number, number][];
  reaction?: { icon: string; at: number }; // a 3D emoji in a white bubble that pops above the head at `at` s
  dim?: boolean; // darker and desaturated: a background / listening character
};

/** An object (usually a Fluent 3D icon) in a character shot. */
export type Prop = {
  src: string; // image path (or emoji text)
  x: number; // 0..1 centre
  y: number; // 0..1 centre
  size: number; // fraction of the frame width (0.2 = 216 px)
  at?: number; // s, appearance time (default 0)
  anim?: "pop" | "float" | "drop" | "shake" | "slide-left" | "slide-right"; // default "pop".
  // slide-left/right: enters from the right/left edge, glides to x,y, then keeps drifting slowly the same way.
  label?: string; // a small pill under the prop
  behind?: boolean; // draw behind the actors (default false: in front)
  rotate?: number; // degrees
};

export type CharacterShot = {
  set: Set;
  actors: Actor[];
  props?: Prop[];
  sign?: { text: string; x: number; y: number }; // a hanging sign board (e.g. "BANK"), centre at x,y
  bubble?: { actor: number; text: string; at?: number }; // speech bubble (≤4 words) above actors[actor]
  zoom?: [number, number]; // camera scale at start → end, e.g. [1, 1.12]; default [1, 1.04]
};

export type CounterShot = {
  from?: number; // default 0
  to: number;
  prefix?: string; // e.g. "$", "₹"
  suffix?: string; // e.g. "%", " km", "M"
  decimals?: number; // default 0; numbers get thousands separators (1,234,567)
  label: string; // what the number is, under it
  icon?: string; // shown inside the progress ring
  color?: string; // number/ring colour, default marigold
  duration?: number; // s the count takes; default min(2.2, 60% of the shot)
  set?: Set; // default stage "neutral"
};

export type VersusSide = {
  title: string; // e.g. "TODAY"
  value?: string; // e.g. "$95"
  icon?: string;
  color?: string; // card colour; defaults left red #C1121F, right green #2A9D8F
};
export type VersusShot = { left: VersusSide; right: VersusSide; label?: string; set?: Set };

export type HeadlinesShot = {
  // 2–3 generic news cards (no outlet logos: the source is plain text with a letter badge). Never invent or reword.
  cards: { source: string; title: string; date?: string; highlight?: string }[];
  set?: Set; // default stage "neutral"
};

export type TimelineShot = {
  events: { year: string; text: string; icon?: string }[]; // 2–6 events, drawn top to bottom
  focus?: number; // index the line draws to and the camera ends on; default last
  title?: string;
  set?: Set;
};

export type TitleShot = {
  text: string; // the statement or question; words appear one by one
  sub?: string; // smaller line under it
  style: "glow" | "question" | "stamp" | "imagine";
  // glow: big white text with a marigold glow · question: a giant "?" behind · stamp: a red stamp slams in ·
  // imagine: dreamy, letter-spaced reveal with sparkles (text e.g. "IMAGINE…")
  icon?: string;
  accent?: string; // a word/phrase of `text` drawn in marigold
  set?: Set; // defaults: glow neutral, question calm, stamp tense, imagine night
};

export type PhotoShot = {
  src: string; // archive / satellite photo, covers the frame
  credit: string; // always shown, small
  // Ken Burns start/end: [x, y, scale]. x/y = pan position over the WHOLE photo, 0..1 (0 = its left/top edge in view,
  // 1 = its right/bottom edge; a landscape photo in the vertical frame can pan across its full width), scale ≥ 1
  // zooms about that point. Defaults [.5,.5,1.04] → [.5,.5,1.16].
  from?: [number, number, number];
  to?: [number, number, number];
  caption?: string; // big text near the bottom (above the captions band)
  darken?: number; // 0..1, default 0.1
};

export type IconsShot = {
  items: { icon: string; label: string }[]; // 2–9 items popping in a grid, one by one
  title?: string;
  set?: Set;
};

export type Shot =
  | { type: "map"; props: MapSceneProps }
  | { type: "character"; props: CharacterShot }
  | { type: "counter"; props: CounterShot }
  | { type: "versus"; props: VersusShot }
  | { type: "headlines"; props: HeadlinesShot }
  | { type: "timeline"; props: TimelineShot }
  | { type: "title"; props: TitleShot }
  | { type: "photo"; props: PhotoShot }
  | { type: "icons"; props: IconsShot };

export type Transition = "cut" | "fade" | "zoom" | "whip" | "slide";

export type ShotEntry = {
  id: string;
  from: number; // frame where the shot starts (its line starts)
  durationInFrames: number; // until the next shot starts
  // How this shot enters over the previous one (the previous shot is held under it for the overlap).
  // Default "fade" (8 frames). zoom 10, whip 8, slide 10 frames. A map shot after a map shot always cuts.
  transition?: Transition;
  shot: Shot;
};

export type Word = { text: string; start: number; end: number }; // seconds, whole video

export type StoryShortProps = {
  fps: number; // 30
  durationInFrames: number; // whole video
  voice: string; // voice-over audio path
  // Background track, looped. volume = its level in pauses (≈ 0.06–0.12); with duck (default true) it drops to half
  // while words are spoken (from captions.words). Fades in over 1 s and out over the last 1.5 s.
  music?: { src: string; volume: number; duck?: boolean };
  sfx?: { src: string; at: number; volume?: number }[]; // one-shot sounds, `at` in seconds of the whole video
  shots: ShotEntry[];
  captions: { words: Word[]; style?: "pop" | "line" }; // pop: 1–3 big words · line: up to ~6 words
  watermark?: boolean; // "@SimplifiedByRavi" top-left, default true
};

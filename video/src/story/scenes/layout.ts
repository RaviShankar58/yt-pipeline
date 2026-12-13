// Character-shot layout solver: keeps reaction bubbles, the speech bubble, props and their label pills from covering
// each other (or a face). Pure geometry on the final (settled) positions, computed once per shot.
//
// Order: reaction bubbles pick a side → props are nudged a little (icon + its pill as one unit) off reactions,
// faces and each other → the speech bubble takes the nearest clear spot above its actor → each pill sits under its
// prop, or is nudged (sideways, above, beside) when something is in the way.
import type { CharacterShot } from "../types";
import { actorBox } from "./Actor";
import { H, SAFE_BOTTOM, W } from "./common";

export type Rect = { x0: number; y0: number; x1: number; y1: number };
const rect = (cx: number, cy: number, w: number, h: number): Rect => ({ x0: cx - w / 2, y0: cy - h / 2, x1: cx + w / 2, y1: cy + h / 2 });
const overlap = (a: Rect, b: Rect) =>
  Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
const overlapAll = (a: Rect, list: Rect[]) => list.reduce((s, b) => s + overlap(a, b), 0);
const union = (a: Rect, b: Rect): Rect => ({ x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) });
/** Area of `r` outside the usable frame (below the watermark, above the captions band). */
const outside = (r: Rect, top = 210) => {
  const w = r.x1 - r.x0, h = r.y1 - r.y0;
  const ix = Math.max(0, Math.min(r.x1, W - 24) - Math.max(r.x0, 24));
  const iy = Math.max(0, Math.min(r.y1, SAFE_BOTTOM) - Math.max(r.y0, top));
  return w * h - ix * iy;
};

// ---- sizes (must match the components) ----
export const pillFont = (propSize: number) => Math.max(26, Math.min(40, propSize * 0.15));
export const pillSize = (label: string, font: number) => ({ w: label.length * 0.6 * font + 1.4 * font, h: 1.71 * font });
export const reactionSize = (boxW: number) => Math.max(130, boxW * 0.3);
export const BUBBLE = { padX: 34, padY: 26, maxW: 640, lineH: 1.12, tail: 26 };

const headRect = (a: CharacterShot["actors"][number]): Rect => {
  const b = actorBox(a);
  return { x0: b.cx - b.boxW * 0.18, x1: b.cx + b.boxW * 0.18, y0: b.top + b.boxH * 0.04, y1: b.top + b.boxH * 0.31 };
};

/** The face core (a reaction may touch the head's edge, not cover the face). */
const faceRect = (a: CharacterShot["actors"][number]): Rect => {
  const b = actorBox(a);
  return { x0: b.cx - b.boxW * 0.13, x1: b.cx + b.boxW * 0.13, y0: b.top + b.boxH * 0.08, y1: b.top + b.boxH * 0.3 };
};

export type ReactionPos = { side: 1 | -1; xf: number; dy: number };
export type BubbleBox = { cx: number; bottom: number; width: number; height: number; fontSize: number; tailX: number };
export type CharacterLayout = {
  reactions: (ReactionPos | null)[]; // per actor
  props: { dx: number; dy: number }[]; // nudge of each prop (px)
  pills: { dx: number; dy: number }[]; // pill centre relative to the (nudged) prop centre (px)
  bubble: BubbleBox | null;
};

const reactionRect = (a: CharacterShot["actors"][number], r: ReactionPos): Rect => {
  const b = actorBox(a);
  const s = reactionSize(b.boxW);
  const cx = b.left + b.boxW * (0.5 + r.side * r.xf);
  const cy = b.top + b.boxH * 0.02 + r.dy;
  const m = 16; // safety margin: the bubble bobs, and its pop overshoots (~8%) upward from the tail
  return { x0: cx - s / 2 - m - s * 0.05, x1: cx + s / 2 + m + s * 0.05, y0: cy - s / 2 - m - s * 0.12, y1: cy + s / 2 + s * 0.12 + m };
};

/** Two lines with the most even split. */
const balancedLines = (text: string) => {
  const words = text.split(/\s+/).filter(Boolean);
  if (words.length < 2) return [text];
  let best = [text], bestLen = Infinity;
  for (let i = 1; i < words.length; i++) {
    const a = words.slice(0, i).join(" "), b = words.slice(i).join(" ");
    const m = Math.max(a.length, b.length);
    if (m < bestLen) { bestLen = m; best = [a, b]; }
  }
  return best;
};

export const layoutCharacterShot = (p: CharacterShot): CharacterLayout => {
  const actors = p.actors;
  const props = p.props ?? [];
  const heads = actors.map(headRect);
  // The hanging sign (CharacterScene's Sign) is a fixed obstacle: board + strings.
  const signs: Rect[] = [];
  if (p.sign) {
    const fs = p.sign.text.length > 10 ? 64 : 84;
    const w = p.sign.text.length * 0.7 * fs + 124, h = fs * 1.2 + 56;
    signs.push({ x0: p.sign.x * W - w / 2, x1: p.sign.x * W + w / 2, y0: p.sign.y * H - h / 2 - 90, y1: p.sign.y * H + h / 2 });
  }

  // 1. reaction bubbles: default side faces the frame centre; switch or lift when a prop or face is in the way.
  const propIcon = (i: number, dx = 0, dy = 0) => {
    const pr = props[i], s = pr.size * W;
    return rect(pr.x * W + dx, pr.y * H + dy, s * 0.84, s * 0.84);
  };
  const pillBelow = (i: number, dx = 0, dy = 0): Rect | null => {
    const pr = props[i];
    if (!pr.label) return null;
    const s = pr.size * W, f = pillFont(s), ps = pillSize(pr.label, f);
    return rect(pr.x * W + dx, pr.y * H + dy + s * 0.48 + ps.h / 2, ps.w, ps.h);
  };
  // Props get small nudges (≤ 0.9 × size) so icon + pill clear the reaction bubbles, faces and earlier props.
  const nudgeProps = (reacts: Rect[]) => {
    const moves: { dx: number; dy: number }[] = [];
    const placed: Rect[] = [];
    let total = 0;
    props.forEach((pr, i) => {
      const s = pr.size * W;
      const sliding = pr.anim === "slide-left" || pr.anim === "slide-right"; // moving anyway: leave where authored
      const steps = sliding ? [0] : [0, -0.3, 0.3, -0.6, 0.6, -0.9, 0.9];
      let best = { dx: 0, dy: 0 }, bestCost = Infinity;
      for (const fy of steps) {
        for (const fx of steps) {
          const dx = fx * s, dy = fy * s;
          const icon = propIcon(i, dx, dy);
          const pill = pillBelow(i, dx, dy);
          const unit = pill ? union(icon, pill) : icon;
          const cost = 6 * (overlapAll(icon, reacts) + (pill ? overlapAll(pill, reacts) : 0))
            + 6 * overlapAll(icon, heads) + 3 * (pill ? overlapAll(pill, heads) : 0)
            + 4 * overlapAll(unit, placed) + 4 * overlapAll(unit, signs) + 20 * outside(unit, 200)
            + (Math.abs(dx) + Math.abs(dy)) * 2;
          if (cost < bestCost) { bestCost = cost; best = { dx, dy }; }
        }
      }
      moves.push(best);
      total += bestCost;
      const icon = propIcon(i, best.dx, best.dy), pill = pillBelow(i, best.dx, best.dy);
      placed.push(pill ? union(icon, pill) : icon);
    });
    return { moves, total };
  };

  // 1+2. Reaction bubbles, chosen jointly with the prop nudges they cause: the default spot (beside the head, towards
  // the frame centre) wins when moving a prop a little clears it; else the other side, higher, or lower by the cheek.
  const reactions: (ReactionPos | null)[] = actors.map(() => null);
  const placedReactions: Rect[] = [];
  actors.forEach((a, i) => {
    if (!a.reaction) return;
    const def: 1 | -1 = a.x < 0.6 ? 1 : -1;
    const s = reactionSize(actorBox(a).boxW);
    let best: ReactionPos = { side: def, xf: 0.3, dy: 0 }, bestCost = Infinity;
    for (const side of [def, -def as 1 | -1]) {
      for (const xf of [0.3, 0.38, 0.46]) {
        for (const dy of [0, -0.35 * s, -0.7 * s, 0.35 * s, 0.6 * s]) {
          const r = { side, xf, dy };
          const rr = reactionRect(a, r);
          const own = 3 * overlap(rr, faceRect(a)) + 4 * overlapAll(rr, heads.filter((_, k) => k !== i))
            + 4 * overlapAll(rr, placedReactions) + 20 * outside(rr)
            + (side !== def ? 400 : 0) + (xf - 0.3) * 1500 + Math.abs(dy) * 1.5;
          const cost = own + nudgeProps([...placedReactions, rr]).total;
          if (cost < bestCost) { bestCost = cost; best = r; }
        }
      }
    }
    reactions[i] = best;
    placedReactions.push(reactionRect(a, best));
  });
  const propMoves = nudgeProps(placedReactions).moves;
  const propIcons = props.map((_, i) => propIcon(i, propMoves[i].dx, propMoves[i].dy));

  // 3. speech bubble: one or two (balanced) lines, nearest clear spot above its actor's head.
  let bubble: BubbleBox | null = null;
  const b = p.bubble && actors[p.bubble.actor] ? p.bubble : null;
  if (b) {
    const a = actors[b.actor];
    const box = actorBox(a), head = heads[b.actor];
    const fontSize = b.text.length > 16 ? 52 : 60;
    const charW = 0.6 * fontSize;
    const shapes: { width: number; height: number }[] = [];
    const one = b.text.length * charW + 2 * BUBBLE.padX;
    if (one <= BUBBLE.maxW) shapes.push({ width: Math.max(260, one), height: fontSize * BUBBLE.lineH + 2 * BUBBLE.padY });
    const two = balancedLines(b.text);
    if (two.length === 2) {
      shapes.push({ width: Math.min(BUBBLE.maxW, Math.max(260, Math.max(...two.map((l) => l.length)) * charW + 2 * BUBBLE.padX)),
                    height: 2 * fontSize * BUBBLE.lineH + 2 * BUBBLE.padY });
    }
    if (!shapes.length) shapes.push({ width: BUBBLE.maxW, height: 3 * fontSize * BUBBLE.lineH + 2 * BUBBLE.padY });
    const pillsDefault = props.map((_, i) => pillBelow(i, propMoves[i].dx, propMoves[i].dy)).filter((r): r is Rect => !!r);
    let bestCost = Infinity;
    for (const sh of shapes) {
      for (const off of [0, -0.12, 0.12, -0.25, 0.25, -0.4, 0.4]) {
        const cx = Math.max(40 + sh.width / 2, Math.min(W - 40 - sh.width / 2, box.cx + off * W));
        for (let k = 0; k <= 14; k++) {
          const bottom = head.y0 - 16 - k * 40;
          const r: Rect = { x0: cx - sh.width / 2, x1: cx + sh.width / 2, y0: bottom - sh.height, y1: bottom + BUBBLE.tail };
          const cost = 6 * overlapAll(r, propIcons) + 5 * overlapAll(r, pillsDefault) + 6 * overlapAll(r, placedReactions)
            + 8 * overlapAll(r, heads) + 6 * overlapAll(r, signs) + 30 * outside(r, 220)
            + Math.abs(cx - box.cx) * 0.6 + (head.y0 - 16 - bottom) * 0.8 + (sh.height > shapes[0].height ? 30 : 0);
          if (cost < bestCost) {
            bestCost = cost;
            const tailX = Math.max(-sh.width / 2 + 50, Math.min(sh.width / 2 - 50, box.cx - cx));
            bubble = { cx, bottom, width: sh.width, height: sh.height, fontSize, tailX };
          }
        }
      }
    }
  }
  const bubbleRect: Rect | null = bubble
    ? { x0: (bubble as BubbleBox).cx - (bubble as BubbleBox).width / 2, x1: (bubble as BubbleBox).cx + (bubble as BubbleBox).width / 2,
        y0: (bubble as BubbleBox).bottom - (bubble as BubbleBox).height - 12, y1: (bubble as BubbleBox).bottom + BUBBLE.tail + 12 }
    : null;

  // 4. pills: under their own prop; nudged sideways / above / beside when that spot is taken.
  const pills: { dx: number; dy: number }[] = props.map(() => ({ dx: 0, dy: 0 }));
  const placedPills: Rect[] = [];
  props.forEach((pr, i) => {
    const s = pr.size * W;
    if (!pr.label) return;
    const ps = pillSize(pr.label, pillFont(s));
    const cx = pr.x * W + propMoves[i].dx, cy = pr.y * H + propMoves[i].dy;
    const below = s * 0.48 + ps.h / 2, above = -(s * 0.46 + ps.h / 2), side = s * 0.44 + ps.w / 2;
    const cands: [number, number, number][] = [
      [0, below, 0], [-0.3 * s, below, 60], [0.3 * s, below, 60], [-0.6 * s, below, 120], [0.6 * s, below, 120],
      [0, below + 0.25 * s, 90], [0, above, 200], [-0.3 * s, above, 240], [0.3 * s, above, 240], [-side, 0, 260], [side, 0, 260],
    ];
    const others = propIcons.filter((_, j) => j !== i);
    const obstacles = [...others, ...placedReactions, ...heads, ...placedPills, ...signs, ...(bubbleRect ? [bubbleRect] : [])];
    let best = { dx: 0, dy: below }, bestCost = Infinity;
    for (const [dx, dy, pen] of cands) {
      const r = rect(cx + dx, cy + dy, ps.w, ps.h);
      const cost = 8 * overlapAll(r, obstacles) + 30 * outside(r, 200) + pen;
      if (cost < bestCost) { bestCost = cost; best = { dx, dy }; }
    }
    pills[i] = best;
    placedPills.push(rect(cx + best.dx, cy + best.dy, ps.w, ps.h));
  });

  return { reactions, props: propMoves, pills, bubble };
};

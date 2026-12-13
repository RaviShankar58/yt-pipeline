import React from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { colors, fonts } from "../../brand";
import type { PhotoShot } from "../types";
import { clamp, easeInOut, fitFont, Particles, Vignette } from "./common";

export const PhotoScene: React.FC<{ p: PhotoShot; dur: number }> = ({ p, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const [x0, y0, s0] = p.from ?? [0.5, 0.5, 1.04];
  const [x1, y1, s1] = p.to ?? [0.5, 0.5, 1.16];
  const k = interpolate(frame, [0, Math.max(1, dur)], [0, 1], { ...clamp, easing: easeInOut });
  const fx = x0 + (x1 - x0) * k, fy = y0 + (y1 - y0) * k, s = s0 + (s1 - s0) * k;
  const capIn = spring({ frame: frame - 8, fps, config: { damping: 14, stiffness: 120 } });
  const darken = p.darken ?? 0.1;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      {/* Ken Burns. object-position pans across the whole photo (0 = left/top edge in view, 1 = right/bottom edge), so
          a landscape photo can be panned in the vertical frame and an edge is never exposed; scale zooms about that point. */}
      <Img src={staticFile(p.src)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover",
                                            objectPosition: `${(fx * 100).toFixed(3)}% ${(fy * 100).toFixed(3)}%`,
                                            transform: `scale(${Math.max(1, s).toFixed(4)})`,
                                            transformOrigin: `${(fx * 100).toFixed(2)}% ${(fy * 100).toFixed(2)}%` }} />
      <AbsoluteFill style={{ background: `rgba(5,8,20,${darken})` }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(5,8,20,.45) 0%, rgba(5,8,20,0) 16%, rgba(5,8,20,0) 52%, rgba(5,8,20,.72) 80%, rgba(5,8,20,.9) 100%)" }} />
      <Particles color="#ffffff" count={7} seed={5} opacity={0.35} />
      <Vignette strength={0.5} />
      {p.caption ? (
        <div style={{ position: "absolute", left: 60, right: 60, top: 1180, textAlign: "center", opacity: capIn,
                      transform: `translateY(${(1 - capIn) * 40}px)` }}>
          <div style={{ display: "inline-block", width: 120 * capIn, height: 8, borderRadius: 4, background: colors.marigold, marginBottom: 18 }} />
          <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: fitFont(p.caption, 940, 200, 84, 48), lineHeight: 1.1,
                        color: colors.white, textShadow: "0 6px 24px rgba(0,0,0,.7)" }}>{p.caption}</div>
        </div>
      ) : null}
      <div style={{ position: "absolute", right: 34, top: 1418, fontFamily: fonts.heading, fontWeight: 600, fontSize: 22,
                    color: "rgba(255,255,255,.72)", textShadow: "0 2px 6px rgba(0,0,0,.8)", maxWidth: 700, textAlign: "right" }}>
        {p.credit}
      </div>
    </AbsoluteFill>
  );
};

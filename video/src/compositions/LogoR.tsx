import React from "react";
import { AbsoluteFill } from "remotion";
import { colors, fonts } from "../brand";

// "R" logo options for Simplified By Ravi. Each works inside a circle (YouTube/Instagram crop)
// and stays readable at 48 px.
export type LogoRVariant = "rupee" | "bubble" | "bars" | "spark";

const Disc: React.FC<{ bg: string; ring?: string; children: React.ReactNode }> = ({ bg, ring, children }) => (
  <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", backgroundColor: "transparent" }}>
    <div style={{ width: "100%", height: "100%", borderRadius: "50%", background: bg, position: "relative",
      display: "flex", alignItems: "center", justifyContent: "center",
      boxShadow: ring ? `inset 0 0 0 26px ${ring}` : undefined }}>
      {children}
    </div>
  </AbsoluteFill>
);

const R: React.FC<{ color: string; size?: number; dx?: number; dy?: number }> = ({ color, size = 540, dx = 0, dy = 30 }) => (
  <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: size, color, lineHeight: 1,
    transform: `translate(${dx}px, ${dy}px)`, letterSpacing: -10 }}>R</div>
);

export const LogoR: React.FC<{ variant: LogoRVariant }> = ({ variant }) => {
  if (variant === "rupee") {
    // R with the two bars of the ₹ sign: money, simply.
    return (
      <Disc bg={colors.ink} ring={colors.marigold}>
        <R color={colors.marigold} dx={30} />
        {[0, 1].map((i) => (
          <div key={i} style={{ position: "absolute", left: 150, top: 268 + i * 92, width: 170, height: 34,
            borderRadius: 17, background: colors.paper }} />
        ))}
      </Disc>
    );
  }
  if (variant === "bubble") {
    // R inside a speech bubble: the channel explains.
    return (
      <Disc bg={colors.ink}>
        <svg width="620" height="620" viewBox="0 0 620 620" style={{ position: "absolute" }}>
          <path d="M110 90 h400 a70 70 0 0 1 70 70 v250 a70 70 0 0 1 -70 70 h-230 l-120 100 l20 -100 h-70 a70 70 0 0 1 -70 -70 v-250 a70 70 0 0 1 70 -70 z"
            fill={colors.marigold} />
        </svg>
        <R color={colors.ink} size={400} dy={-30} />
      </Disc>
    );
  }
  if (variant === "bars") {
    // Navy R on marigold, with the growth bars of the old logo.
    return (
      <Disc bg={colors.marigold}>
        <R color={colors.ink} dx={-40} />
        <div style={{ position: "absolute", right: 128, bottom: 190, display: "flex", alignItems: "flex-end", gap: 12 }}>
          {[50, 90, 136].map((h, i) => (
            <div key={i} style={{ width: 30, height: h, borderRadius: 6, background: i === 2 ? colors.profitGreen : colors.ink }} />
          ))}
        </div>
      </Disc>
    );
  }
  // "spark": white R with a marigold idea-spark — the "aha" moment.
  return (
    <Disc bg={colors.ink}>
      <R color={colors.white} dx={-20} />
      <svg width="170" height="170" viewBox="-50 -50 100 100" style={{ position: "absolute", right: 110, top: 120 }}>
        {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
          <rect key={a} x={-6} y={-48} width={12} height={a % 90 === 0 ? 30 : 20} rx={6}
            fill={colors.marigold} transform={`rotate(${a})`} />
        ))}
        <circle r={13} fill={colors.marigold} />
      </svg>
      <div style={{ position: "absolute", bottom: 150, left: 230, width: 300, height: 22, borderRadius: 11, background: colors.marigold }} />
    </Disc>
  );
};

import React from "react";
import { AbsoluteFill } from "remotion";
import { brand, colors, fonts } from "../brand";
import { LogoR } from "./LogoR";

// Monogram logo: marigold "S" on a navy disc, with a small rising-bar motif (business/growth).
export const LogoMark: React.FC<{ round?: boolean }> = ({ round = true }) => (
  <AbsoluteFill style={{ backgroundColor: round ? "transparent" : colors.ink, alignItems: "center", justifyContent: "center" }}>
    <div
      style={{
        width: "100%", height: "100%", borderRadius: round ? "50%" : 0, background: colors.ink,
        display: "flex", alignItems: "center", justifyContent: "center", position: "relative",
        boxShadow: `inset 0 0 0 28px ${colors.marigold}`,
      }}
    >
      <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 520, color: colors.marigold, lineHeight: 1, marginTop: 40 }}>
        S
      </div>
      <div style={{ position: "absolute", right: 150, bottom: 175, display: "flex", alignItems: "flex-end", gap: 14 }}>
        {[44, 78, 118].map((h, i) => (
          <div key={i} style={{ width: 30, height: h, background: i === 2 ? colors.profitGreen : colors.paper, borderRadius: 6 }} />
        ))}
      </div>
    </div>
  </AbsoluteFill>
);

// Horizontal wordmark for banners/site headers.
export const Wordmark: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: colors.ink, flexDirection: "row", alignItems: "center", padding: "0 70px", gap: 50 }}>
    <div style={{ width: 300, height: 300, position: "relative" }}>
      <BrandLogoInline />
    </div>
    <div>
      <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 112, color: colors.white, lineHeight: 1.05, whiteSpace: "nowrap" }}>
        Simplified <span style={{ color: colors.marigold }}>By Ravi</span>
      </div>
      <div style={{ fontFamily: fonts.body, fontSize: 52, color: colors.paper, marginTop: 10 }}>
        हर चीज़ के पीछे का बिज़नेस, सिंपल भाषा में।
      </div>
    </div>
  </AbsoluteFill>
);

const LogoMarkSmall: React.FC = () => (
  <div style={{ width: 300, height: 300, borderRadius: "50%", background: colors.ink, boxShadow: `inset 0 0 0 11px ${colors.marigold}`,
    display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
    <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 196, color: colors.marigold, lineHeight: 1, marginTop: 16 }}>S</div>
    <div style={{ position: "absolute", right: 56, bottom: 66, display: "flex", alignItems: "flex-end", gap: 5 }}>
      {[17, 29, 44].map((h, i) => (
        <div key={i} style={{ width: 11, height: h, background: i === 2 ? colors.profitGreen : colors.paper, borderRadius: 3 }} />
      ))}
    </div>
  </div>
);

// The current brand logo (brand.logo) at 300 px, for the wordmark.
const BrandLogoInline: React.FC = () =>
  brand.logo === "S" ? <LogoMarkSmall /> : (
    <div style={{ width: 800, height: 800, transform: "scale(0.375)", transformOrigin: "top left", position: "relative" }}>
      <LogoR variant={brand.logo} />
    </div>
  );

// Square version (navy background, no transparent corners) for profile pictures.
export const BrandLogoSquare: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: colors.ink }}>
    {brand.logo === "S" ? <LogoMark round /> : <LogoR variant={brand.logo} />}
  </AbsoluteFill>
);

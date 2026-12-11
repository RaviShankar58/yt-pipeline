import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { brand, colors, fonts } from "../brand";
import { LogoMark } from "./Logo";
import { LogoR, LogoRVariant } from "./LogoR";

// End card appended after every Short (and later every long video): logo, Subscribe (tapped),
// Instagram / X handles. Handles come from .env (INSTAGRAM_HANDLE, X_HANDLE); a row is hidden when empty.
// compact: content packed into the top part, leaving the bottom for the two characters (ShortDuo).
export type EndCardProps = { logo: LogoRVariant | "S"; instagram: string; x: string; line: string; compact?: boolean };
export const endCardDefaults: EndCardProps = {
  logo: "bubble", instagram: "@your_instagram", x: "@your_x_handle", line: "Roz ek naya \"Kyun hua?\"",
};

const SAFE = { top: 230, side: 70, right: 170, bottom: 400 };

export const BrandLogo: React.FC<{ variant: LogoRVariant | "S"; size: number }> = ({ variant, size }) => (
  <div style={{ width: size, height: size, position: "relative" }}>
    <div style={{ width: 800, height: 800, transform: `scale(${size / 800})`, transformOrigin: "top left" }}>
      {variant === "S" ? <LogoMark round /> : <LogoR variant={variant} />}
    </div>
  </div>
);

const Bell: React.FC<{ ring: number }> = ({ ring }) => (
  <svg width="64" height="64" viewBox="0 0 24 24" style={{ transform: `rotate(${Math.sin(ring * 18) * 22 * (1 - Math.min(ring / 1.2, 1))}deg)` }}>
    <path d="M12 2a6 6 0 0 0-6 6v4.2L4.3 15.6A1 1 0 0 0 5.2 17h13.6a1 1 0 0 0 .9-1.4L18 12.2V8a6 6 0 0 0-6-6zm0 20a3 3 0 0 0 2.8-2H9.2A3 3 0 0 0 12 22z"
      fill={colors.white} />
  </svg>
);

const InstaGlyph: React.FC = () => (
  <div style={{ width: 64, height: 64, borderRadius: 18, background: "linear-gradient(45deg,#F58529,#DD2A7B,#8134AF)",
    display: "flex", alignItems: "center", justifyContent: "center" }}>
    <div style={{ width: 34, height: 34, borderRadius: 11, border: "5px solid white", position: "relative" }}>
      <div style={{ position: "absolute", inset: 6, borderRadius: "50%", border: "4px solid white" }} />
    </div>
  </div>
);

const XGlyph: React.FC = () => (
  <div style={{ width: 64, height: 64, borderRadius: 18, background: "#000", display: "flex", alignItems: "center",
    justifyContent: "center", fontFamily: fonts.heading, fontWeight: 800, fontSize: 40, color: "white" }}>𝕏</div>
);

const Row: React.FC<{ glyph: React.ReactNode; label: string; handle: string; delay: number }> = ({ glyph, label, handle, delay }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - delay, fps, config: { damping: 14 } });
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 22, opacity: s, transform: `translateY(${(1 - s) * 40}px)`,
      background: "rgba(255,255,255,.08)", borderRadius: 24, padding: "16px 36px 16px 18px", marginTop: 26, width: 620, boxSizing: "border-box" }}>
      {glyph}
      <div>
        <div style={{ fontFamily: fonts.body, fontWeight: 600, fontSize: 32, color: colors.muted, lineHeight: 1 }}>{label}</div>
        <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 48, color: colors.white, lineHeight: 1.2 }}>{handle}</div>
      </div>
    </div>
  );
};

export const EndCard: React.FC<EndCardProps> = ({ logo, instagram, x, line, compact }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 10, mass: 0.7 } });
  const textIn = spring({ frame: frame - 6, fps, config: { damping: 14 } });
  const btnIn = spring({ frame: frame - 12, fps, config: { damping: 12 } });
  const tapAt = 34; // frame the "finger" taps Subscribe
  const tapped = frame >= tapAt;
  const press = interpolate(frame, [tapAt - 4, tapAt, tapAt + 5], [1, 0.9, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const cursorX = interpolate(frame, [16, tapAt], [260, 120], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const cursorY = interpolate(frame, [16, tapAt], [190, 40], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const cursorOpacity = interpolate(frame, [14, 20, tapAt + 10, tapAt + 18], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 38%, #24345a 0%, ${colors.ink} 62%)` }}>
      <AbsoluteFill style={{ top: compact ? 200 : SAFE.top, left: SAFE.side, width: 1080 - 2 * SAFE.side,
        height: compact ? 880 : 1920 - SAFE.top - SAFE.bottom, alignItems: "center", justifyContent: compact ? "flex-start" : "center" }}>
        <div style={{ transform: `scale(${pop})` }}><BrandLogo variant={logo} size={compact ? 190 : 320} /></div>
        <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: compact ? 64 : 74, color: colors.white, marginTop: compact ? 18 : 30,
          opacity: textIn, whiteSpace: "nowrap" }}>{brand.name}</div>
        <div style={{ fontFamily: fonts.heading, fontWeight: 600, fontSize: 44, color: colors.marigold, marginTop: 6,
          opacity: textIn }}>{line}</div>
        <div style={{ position: "relative", marginTop: compact ? 34 : 48, transform: `scale(${btnIn * press})` }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16, borderRadius: 60, padding: "24px 56px",
            background: tapped ? "#3a3f4b" : "#E62117", boxShadow: tapped ? "none" : "0 10px 30px rgba(230,33,23,.45)" }}>
            <Bell ring={tapped ? (frame - tapAt) / fps : 0} />
            <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 56, color: colors.white, letterSpacing: 1 }}>
              {tapped ? "SUBSCRIBED ✓" : "SUBSCRIBE"}
            </div>
          </div>
          <div style={{ position: "absolute", left: cursorX, top: cursorY, opacity: cursorOpacity, fontSize: 84,
            filter: "drop-shadow(0 6px 10px rgba(0,0,0,.4))" }}>👆</div>
        </div>
        {instagram ? <Row glyph={<InstaGlyph />} label="Instagram pe follow karein" handle={instagram} delay={44} /> : null}
        {x ? <Row glyph={<XGlyph />} label="X (Twitter)" handle={x} delay={52} /> : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

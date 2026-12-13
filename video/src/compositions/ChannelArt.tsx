// Planet Simplified — channel art (2026-12-13): the YouTube banner (2560×1440) and a code-drawn logo (800×800).
// Render: npx remotion still src/index.ts ChannelBanner out.png --public-dir=../assets/brand/v2/public
// The banner's text and buttons sit inside YouTube's safe area (the centre 1546×423), which every device shows;
// the background art (assets/brand/v2/raw/banner_bg.png, made with Antigravity) fills the rest on desktop and TV.
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { brand, colors, fonts } from "../brand";

// mode "full": logo + name + tagline + buttons; "subscribe": only big Like / Share / Subscribe buttons (no name:
// used while the channel name can't change yet, 2026-12-13).
export type ChannelBannerProps = { bg: string; logo: string; guides?: boolean; mode?: "full" | "subscribe" };
export const channelBannerDefaults: ChannelBannerProps = { bg: "banner_bg.jpg", logo: "logo.png", guides: false, mode: "full" };

const SAFE = { x: (2560 - 1546) / 2, y: (1440 - 423) / 2, w: 1546, h: 423 };
const RED = "#E62117";

const ShareIcon: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 24 24">
    <path d="M14 4l7 7-7 7v-4.2c-5 0-8.4 1.6-11 5.2 1-5.1 4-10.1 11-11.1V4z" fill={colors.white} />
  </svg>
);

const Cursor: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size * 1.4} viewBox="0 0 20 28" style={{ filter: "drop-shadow(0 4px 8px rgba(0,0,0,0.6))" }}>
    <path d="M2 2 L2 22 L7.2 17.2 L10.6 25 L14 23.6 L10.7 15.9 L17.6 15.9 Z" fill={colors.white} stroke="#111" strokeWidth={1.4}
          strokeLinejoin="round" />
  </svg>
);

const Pill: React.FC<{ label: string; icon: React.ReactNode; main?: boolean; scale?: number }> = ({ label, icon, main, scale = 1 }) => (
  <div style={{
    display: "flex", alignItems: "center", gap: 14 * scale, height: 78 * scale, padding: `0 ${34 * scale}px 0 ${22 * scale}px`,
    borderRadius: 39 * scale,
    background: main ? RED : "rgba(255,255,255,0.12)", border: main ? "none" : "2px solid rgba(255,255,255,0.35)",
    boxShadow: main ? "0 6px 24px rgba(230,33,23,0.45)" : "0 6px 20px rgba(0,0,0,0.35)",
    fontFamily: fonts.heading, fontWeight: 800, fontSize: 34 * scale, letterSpacing: 1.5, color: colors.white,
  }}>
    {icon}
    <span>{label}</span>
  </div>
);

const SubscribeOnly: React.FC = () => {
  const k = 1.55;
  return (
    <div style={{ position: "absolute", left: SAFE.x, top: SAFE.y, width: SAFE.w, height: SAFE.h,
                  display: "flex", alignItems: "center", justifyContent: "center", gap: 34, paddingBottom: 60 }}>
      <Pill scale={k} label="LIKE" icon={<Img src={staticFile("thumbs_up.png")} style={{ width: 52 * k, height: 52 * k }} />} />
      <Pill scale={k} label="SHARE" icon={<ShareIcon size={46 * k} />} />
      <div style={{ position: "relative" }}>
        <Pill scale={k} main label="SUBSCRIBE" icon={<Img src={staticFile("bell.png")} style={{ width: 52 * k, height: 52 * k }} />} />
        <div style={{ position: "absolute", right: 46, bottom: -58 }}><Cursor size={62} /></div>
      </div>
    </div>
  );
};

export const ChannelBanner: React.FC<ChannelBannerProps> = ({ bg, logo, guides, mode }) => mode === "subscribe" ? (
  <AbsoluteFill style={{ backgroundColor: "#060B18" }}>
    <Img src={staticFile(bg)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    <div style={{ position: "absolute", left: SAFE.x - 120, top: SAFE.y - 60, width: SAFE.w + 240, height: SAFE.h + 60,
                  background: "radial-gradient(ellipse at center, rgba(4,8,20,0.5) 0%, rgba(4,8,20,0) 70%)" }} />
    <SubscribeOnly />
    {guides ? <div style={{ position: "absolute", left: SAFE.x, top: SAFE.y, width: SAFE.w, height: SAFE.h,
                            border: "4px dashed rgba(0,255,0,0.8)" }} /> : null}
  </AbsoluteFill>
) : (
  <AbsoluteFill style={{ backgroundColor: "#060B18" }}>
    <Img src={staticFile(bg)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    {/* soft dark halo behind the text, for contrast on any screen */}
    <div style={{ position: "absolute", left: SAFE.x - 120, top: SAFE.y - 60, width: SAFE.w + 240, height: SAFE.h + 60,
                  background: "radial-gradient(ellipse at center, rgba(4,8,20,0.55) 0%, rgba(4,8,20,0) 70%)" }} />
    <div style={{ position: "absolute", left: SAFE.x, top: SAFE.y, width: SAFE.w, height: SAFE.h,
                  display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 30 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 40 }}>
        <Img src={staticFile(logo)} style={{ width: 196, height: 196, borderRadius: "50%",
                                             boxShadow: `0 0 0 5px rgba(252,163,17,0.85), 0 10px 40px rgba(0,0,0,0.6)` }} />
        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 104, lineHeight: 1.02, letterSpacing: 3,
                        color: colors.white, textShadow: "0 6px 30px rgba(0,0,0,0.7)", whiteSpace: "nowrap" }}>
            PLANET <span style={{ color: colors.marigold }}>SIMPLIFIED</span>
          </div>
          <div style={{ fontFamily: fonts.heading, fontWeight: 600, fontSize: 46, color: "#E6ECF5", letterSpacing: 1,
                        textShadow: "0 4px 18px rgba(0,0,0,0.8)" }}>
            {brand.tagline}
          </div>
        </div>
      </div>
      <div style={{ display: "flex", gap: 26, alignItems: "center" }}>
        <Pill label="LIKE" icon={<Img src={staticFile("thumbs_up.png")} style={{ width: 52, height: 52 }} />} />
        <Pill label="SHARE" icon={<ShareIcon size={46} />} />
        <Pill main label="SUBSCRIBE" icon={<Img src={staticFile("bell.png")} style={{ width: 52, height: 52 }} />} />
      </div>
    </div>
    {guides ? (
      <div style={{ position: "absolute", left: SAFE.x, top: SAFE.y, width: SAFE.w, height: SAFE.h,
                    border: "4px dashed rgba(0,255,0,0.8)" }} />
    ) : null}
  </AbsoluteFill>
);

// A code-drawn logo (a fallback and one of the options): an S on a line-drawn globe with an orbit ring.
export const ChannelLogo: React.FC = () => {
  const c = 400, r = 290;
  const meridians = [0.3, 0.62, 0.9];
  return (
    <AbsoluteFill style={{ backgroundColor: colors.ink }}>
      <svg width={800} height={800} viewBox="0 0 800 800">
        <defs>
          <radialGradient id="g" cx="40%" cy="35%" r="75%">
            <stop offset="0%" stopColor="#2B5C9E" />
            <stop offset="70%" stopColor="#163463" />
            <stop offset="100%" stopColor="#0C1C3A" />
          </radialGradient>
          <clipPath id="clip"><circle cx={c} cy={c} r={r} /></clipPath>
          <filter id="glow"><feGaussianBlur stdDeviation="6" /></filter>
        </defs>
        <circle cx={c} cy={c} r={r} fill="url(#g)" />
        <g clipPath="url(#clip)" stroke={colors.marigold} strokeOpacity={0.45} strokeWidth={5} fill="none">
          {meridians.map((k) => <ellipse key={k} cx={c} cy={c} rx={r * k} ry={r} />)}
          <line x1={c} y1={c - r} x2={c} y2={c + r} />
          {[-0.62, -0.31, 0, 0.31, 0.62].map((k) => (
            <line key={k} x1={c - r} y1={c + r * k} x2={c + r} y2={c + r * k} />
          ))}
        </g>
        <circle cx={c} cy={c} r={r} fill="none" stroke={colors.marigold} strokeWidth={10} />
        <ellipse cx={c} cy={c} rx={370} ry={110} transform={`rotate(-24 ${c} ${c})`} fill="none"
                 stroke={colors.marigold} strokeWidth={14} filter="url(#glow)" opacity={0.8} />
        <ellipse cx={c} cy={c} rx={370} ry={110} transform={`rotate(-24 ${c} ${c})`} fill="none"
                 stroke={colors.marigold} strokeWidth={9} />
        <text x={c} y={c + 150} textAnchor="middle" fontFamily={fonts.heading} fontWeight={800} fontSize={440}
              fill={colors.white} style={{ filter: "drop-shadow(0 10px 18px rgba(0,0,0,0.55))" }}>S</text>
      </svg>
    </AbsoluteFill>
  );
};

import React from "react";
import { AbsoluteFill } from "remotion";
import { brand, colors, fonts } from "../brand";

// Phase 0 check: Devanagari shaping (conjuncts, matras), Hinglish, Indian number format, palette.
export const BrandTest: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: colors.ink, padding: 64, color: colors.white, fontFamily: fonts.body }}>
    <div style={{ fontFamily: fonts.heading, fontWeight: 800, fontSize: 84, color: colors.marigold }}>
      {brand.nameHi}
    </div>
    <div style={{ fontSize: 44, marginTop: 8 }}>{brand.taglineHi}</div>
    <div style={{ fontSize: 40, marginTop: 28, color: colors.paper }}>
      संयुक्ताक्षर: क्ष त्र ज्ञ श्र द्ध ट्ठ प्र क्र — शृंगार, द्वार, ऋण
    </div>
    <div style={{ fontSize: 40, marginTop: 12 }}>UPI free hai, toh PhonePe kamata kaise hai?</div>
    <div style={{ fontFamily: fonts.heading, fontWeight: 700, fontSize: 56, marginTop: 16, color: colors.profitGreen }}>
      ₹1,23,45,678 · ₹3.8 लाख करोड़
    </div>
    <div style={{ display: "flex", gap: 16, marginTop: 28 }}>
      {Object.entries(colors).map(([name, hex]) => (
        <div key={name} style={{ textAlign: "center", fontSize: 20 }}>
          <div style={{ width: 120, height: 60, background: hex, borderRadius: 10, border: "2px solid #ffffff33" }} />
          {name}
        </div>
      ))}
    </div>
  </AbsoluteFill>
);

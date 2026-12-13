// Simplified By Ravi — brand kit. Change here, every template follows.
import { loadFont as loadPoppins } from "@remotion/google-fonts/Poppins";
import { loadFont as loadMukta } from "@remotion/google-fonts/Mukta";

export const colors = {
  ink: "#14213D",        // deep navy — backgrounds, text on light
  marigold: "#FCA311",   // primary accent — highlights, hooks, numbers
  paper: "#F5F1E8",      // warm off-white — light backgrounds
  ledgerRed: "#C1121F",  // bahi-khata red — losses, warnings, "asli khel"
  profitGreen: "#2A9D8F",// gains, positive numbers
  muted: "#8D99AE",      // secondary text, gridlines
  white: "#FFFFFF",
};

// Headings: Poppins (bold, Latin + Devanagari). Body/captions: Mukta (very readable Devanagari).
export const fonts = {
  heading: loadPoppins("normal", { weights: ["600", "700", "800"], subsets: ["latin", "devanagari"] }).fontFamily,
  body: loadMukta("normal", { weights: ["400", "600", "700"], subsets: ["latin", "devanagari"] }).fontFamily,
};

export const brand = {
  name: "Simplified By Ravi",
  nameHi: "सिंपलिफाइड बाय रवि",
  handle: "@SimplifiedByRavi",
  // Logo used everywhere (top bar, end card): "S" (old) or an R option: "rupee" | "bubble" | "bars" | "spark".
  logo: "spark" as "S" | "rupee" | "bubble" | "bars" | "spark",
  tagline: "What happened, why, and how.", // v2 (2026-12-13); v1 Hindi: "Har cheez ke peeche ka business, simple bhasha mein."
  taglineHi: "हर चीज़ के पीछे का बिज़नेस, सिंपल भाषा में।",
};

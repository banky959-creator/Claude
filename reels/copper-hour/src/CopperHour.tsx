import React from "react";
import {
  AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame,
  interpolate, Easing,
} from "remotion";
import { loadFont as loadBodoni } from "@remotion/google-fonts/BodoniModa";
import { loadFont as loadAmiri } from "@remotion/google-fonts/Amiri";
import { loadFont as loadReadex } from "@remotion/google-fonts/ReadexPro";
import { C } from "./palette";

const bodoni = loadBodoni("normal", { weights: ["400", "500"], subsets: ["latin"] }).fontFamily;
const bodoniItalic = loadBodoni("italic", { weights: ["400"], subsets: ["latin"] }).fontFamily;
const amiri = loadAmiri("normal", { weights: ["400", "700"], subsets: ["arabic"] }).fontFamily;
const readex = loadReadex("normal", { weights: ["300", "400"], subsets: ["arabic", "latin"] }).fontFamily;

const FADE = 14;
const ease = Easing.bezier(0.22, 1, 0.36, 1);

type Move = { from: number; to: number; x: [number, number]; y: [number, number] };

type Shot = {
  src: string; dur: number; move: Move;
  line?: { ar: string; en?: string; pos: "top" | "bottom" };
};

const SHOTS: Shot[] = [
  { src: "01-fabric.jpg", dur: 96, move: { from: 1.18, to: 1.06, x: [0, 0], y: [-20, 10] } },
  { src: "02-lobby.jpg", dur: 84, move: { from: 1.05, to: 1.14, x: [0, -14], y: [0, -10] },
    line: { ar: "مش مجرد لبس.", en: "MORE THAN WEAR", pos: "bottom" } },
  { src: "03-rooftop.jpg", dur: 84, move: { from: 1.14, to: 1.04, x: [10, -6], y: [0, 0] },
    line: { ar: "ده إحساس.", en: "IT'S A FEELING", pos: "top" } },
  { src: "04-cafe.jpg", dur: 78, move: { from: 1.04, to: 1.13, x: [0, 12], y: [10, -6] },
    line: { ar: "تفاصيل بتتحس", en: "FELT IN THE DETAILS", pos: "top" } },
  { src: "06-car.jpg", dur: 84, move: { from: 1.12, to: 1.03, x: [-10, 6], y: [0, 6] },
    line: { ar: "لكل لحظة بتفرق", en: "FOR THE MOMENTS THAT MATTER", pos: "bottom" } },
  { src: "05-flatlay.jpg", dur: 90, move: { from: 1.03, to: 1.12, x: [0, 0], y: [-8, 8] },
    line: { ar: "أبيض · أسود · بيبي بلو", en: "WHITE · BLACK · POWDER BLUE", pos: "bottom" } },
];
const OUTRO = 105;

const starts: number[] = [];
SHOTS.reduce((acc, s) => { starts.push(acc); return acc + s.dur - FADE; }, 0);
const outroStart = starts[starts.length - 1] + SHOTS[SHOTS.length - 1].dur - FADE;
export const TOTAL = outroStart + OUTRO;

const fadeInOut = (f: number, dur: number, first = false) =>
  interpolate(f, [0, FADE, dur - FADE, dur], [first ? 1 : 0, 1, 1, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
  });

const Photo: React.FC<{ shot: Shot; first: boolean }> = ({ shot, first }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, shot.dur], [0, 1], { extrapolateRight: "clamp" });
  const { move } = shot;
  const s = interpolate(p, [0, 1], [move.from, move.to]);
  const x = interpolate(p, [0, 1], move.x);
  const y = interpolate(p, [0, 1], move.y);
  return (
    <AbsoluteFill style={{ opacity: fadeInOut(f, shot.dur, first), overflow: "hidden" }}>
      <Img
        src={staticFile(`shots/${shot.src}`)}
        style={{
          width: "100%", height: "100%", objectFit: "cover",
          transform: `translate(${x}px, ${y}px) scale(${s})`,
          filter: "contrast(1.04) saturate(0.94) sepia(0.06)",
        }}
      />
      {/* copper grade + vignette */}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(180,104,58,0.06), rgba(14,11,9,0.0) 40%, rgba(14,11,9,0.0) 60%, rgba(180,104,58,0.08))", mixBlendMode: "soft-light" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 85% 70% at 50% 48%, transparent 55%, rgba(14,11,9,0.55) 100%)" }} />
      {shot.line && <Line line={shot.line} dur={shot.dur} />}
    </AbsoluteFill>
  );
};

const Line: React.FC<{ line: NonNullable<Shot["line"]>; dur: number }> = ({ line, dur }) => {
  const f = useCurrentFrame();
  const inT = interpolate(f, [16, 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const enT = interpolate(f, [26, 50], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const out = interpolate(f, [dur - FADE - 10, dur - FADE + 2], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const top = line.pos === "top";
  return (
    <AbsoluteFill style={{
      justifyContent: top ? "flex-start" : "flex-end", alignItems: "center",
      padding: top ? "230px 80px 0" : "0 80px 300px",
    }}>
      <AbsoluteFill style={{
        background: top
          ? "linear-gradient(180deg, rgba(14,11,9,0.82) 0%, rgba(14,11,9,0.45) 22%, rgba(14,11,9,0) 46%)"
          : "linear-gradient(0deg, rgba(14,11,9,0.85) 0%, rgba(14,11,9,0.5) 24%, rgba(14,11,9,0) 50%)",
        opacity: out,
      }} />
      <div style={{ position: "relative", textAlign: "center", opacity: out }}>
        <div style={{
          fontFamily: amiri, fontWeight: 700, fontSize: 92, color: C.bone, direction: "rtl",
          lineHeight: 1.25, opacity: inT, transform: `translateY(${(1 - inT) * 26}px)`,
          textShadow: "0 2px 30px rgba(14,11,9,0.5)",
        }}>{line.ar}</div>
        {line.en && (
          <div style={{
            marginTop: 22, display: "flex", alignItems: "center", justifyContent: "center", gap: 22,
            opacity: enT, transform: `translateY(${(1 - enT) * 14}px)`,
          }}>
            <span style={{ width: 54 * enT, height: 1, background: C.rose }} />
            <span style={{ fontFamily: bodoni, fontWeight: 500, fontSize: 28, letterSpacing: 9, color: C.rose, textShadow: "0 1px 14px rgba(14,11,9,0.9)" }}>{line.en}</span>
            <span style={{ width: 54 * enT, height: 1, background: C.rose }} />
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

const Opening: React.FC = () => {
  const f = useCurrentFrame();
  const a = interpolate(f, [8, 34], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const b = interpolate(f, [22, 48], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const out = interpolate(f, [70, 88], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const track = interpolate(f, [0, 96], [24, 34]);
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: out }}>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 75% 32% at 50% 50%, rgba(14,11,9,0.78), rgba(14,11,9,0.35) 60%, transparent 100%)", opacity: a }} />
      <div style={{ textAlign: "center", position: "relative" }}>
        <div style={{ fontFamily: bodoniItalic, fontSize: 40, color: C.rose, opacity: a, letterSpacing: 2 }}>the</div>
        <div style={{
          fontFamily: bodoni, fontSize: 128, color: C.bone, letterSpacing: track, opacity: a,
          marginRight: -track, lineHeight: 1.05,
        }}>COPPER<br />HOUR</div>
        <div style={{ marginTop: 34, fontFamily: amiri, fontSize: 56, color: C.rose, opacity: b, direction: "rtl" }}>
          ساعة النحاس
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Outro: React.FC = () => {
  const f = useCurrentFrame();
  const bg = interpolate(f, [0, FADE], [0, 1], { extrapolateRight: "clamp" });
  const line = interpolate(f, [10, 44], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const word = interpolate(f, [18, 48], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const ar = interpolate(f, [34, 60], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const cta = interpolate(f, [52, 76], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  const sheen = interpolate(f, [30, 95], [-60, 160]);
  return (
    <AbsoluteFill style={{ background: C.espresso, opacity: bg, justifyContent: "center", alignItems: "center" }}>
      <AbsoluteFill style={{ background: `radial-gradient(ellipse 70% 45% at 50% 50%, rgba(180,104,58,0.20), transparent 70%)` }} />
      <div style={{ textAlign: "center", position: "relative" }}>
        <div style={{
          fontFamily: bodoni, fontWeight: 500, fontSize: 112, letterSpacing: 22, marginRight: -22,
          opacity: word, transform: `scale(${0.96 + 0.04 * word})`,
          backgroundImage: `linear-gradient(100deg, ${C.copper} 0%, ${C.rose} ${sheen - 20}%, #F6D2B4 ${sheen}%, ${C.rose} ${sheen + 20}%, ${C.copper} 100%)`,
          WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent",
        }}>COPPER<br />WEAR</div>
        <div style={{ margin: "40px auto", width: 300 * line, height: 1, background: C.copper }} />
        <div style={{ fontFamily: amiri, fontSize: 64, color: C.bone, direction: "rtl", opacity: ar }}>كوبر وير</div>
        <div style={{
          marginTop: 70, opacity: cta, transform: `translateY(${(1 - cta) * 12}px)`,
          display: "inline-flex", alignItems: "center", gap: 18, direction: "rtl",
          border: `1px solid ${C.copper}`, padding: "20px 44px", borderRadius: 2,
        }}>
          <span style={{ width: 9, height: 9, borderRadius: 9, background: C.verdigris }} />
          <span style={{ fontFamily: readex, fontWeight: 300, fontSize: 34, color: C.bone }}>اطلب دلوقتي على واتساب</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Grain: React.FC = () => {
  const f = useCurrentFrame();
  const seed = (f % 6) * 17;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "overlay", opacity: 0.16 }}>
      <svg width="100%" height="100%">
        <filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={seed} /></filter>
        <rect width="100%" height="100%" filter="url(#n)" />
      </svg>
    </AbsoluteFill>
  );
};

export const CopperHour: React.FC = () => (
  <AbsoluteFill style={{ background: C.espresso }}>
    {SHOTS.map((s, i) => (
      <Sequence key={s.src} from={starts[i]} durationInFrames={s.dur}>
        <Photo shot={s} first={i === 0} />
      </Sequence>
    ))}
    <Sequence from={0} durationInFrames={96}><Opening /></Sequence>
    <Sequence from={outroStart} durationInFrames={OUTRO}><Outro /></Sequence>
    <Grain />
  </AbsoluteFill>
);

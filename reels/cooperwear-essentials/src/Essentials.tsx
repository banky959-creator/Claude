import React from "react";
import {
  AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, interpolate, Easing,
} from "remotion";
import { loadFont as loadBodoni } from "@remotion/google-fonts/BodoniModa";
import { loadFont as loadSchibsted } from "@remotion/google-fonts/SchibstedGrotesk";
import { C } from "./palette";

const bodoni = loadBodoni("normal", { weights: ["400", "500"], subsets: ["latin"] }).fontFamily;
const bodoniIt = loadBodoni("italic", { weights: ["400"], subsets: ["latin"] }).fontFamily;
const grotesk = loadSchibsted("normal", { weights: ["400", "500", "900"], subsets: ["latin"] }).fontFamily;

const FADE = 14;
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const rise = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], { ...clamp, easing: ease });

type Move = { from: number; to: number; x: [number, number]; y: [number, number] };
type Copy = { head: string; sub?: string; pos: "top" | "bottom" };
type Shot = { src: string; dur: number; move: Move; grade?: string; copy?: Copy; origin?: string };

const NEUTRAL = "contrast(1.05) saturate(0.88)";
const SHOTS: Shot[] = [
  { src: "00-real-detail.jpg", dur: 100, grade: "contrast(1.04) saturate(0.6) brightness(1.1)", origin: "70% 40%",
    move: { from: 1.55, to: 1.22, x: [0, 0], y: [0, 0] } },
  { src: "02-lobby.jpg", dur: 84, grade: "contrast(1.05) saturate(0.78)", move: { from: 1.05, to: 1.14, x: [0, -14], y: [0, -10] },
    copy: { head: "NOT JUST\nWHAT YOU WEAR.", pos: "bottom" } },
  { src: "03-rooftop.jpg", dur: 84, move: { from: 1.14, to: 1.04, x: [10, -6], y: [0, 0] },
    copy: { head: "IT'S HOW\nYOU OWN IT.", pos: "top" } },
  { src: "04-cafe.jpg", dur: 78, move: { from: 1.04, to: 1.13, x: [0, 12], y: [10, -6] },
    copy: { head: "A STATEMENT\nIN THE DETAILS.", pos: "top" } },
  { src: "06-car.jpg", dur: 84, move: { from: 1.12, to: 1.03, x: [-10, 6], y: [0, 6] },
    copy: { head: "BUILT FOR\nEVERYDAY.", sub: "MADE FOR COMFORT. WORN WITH CONFIDENCE.", pos: "bottom" } },
  { src: "05-flatlay.jpg", dur: 92, move: { from: 1.03, to: 1.12, x: [0, 0], y: [-8, 8] },
    copy: { head: "THREE SHADES.\nONE STANDARD.", sub: "BLACK  •  ICE WHITE  •  BABY BLUE", pos: "bottom" } },
];
const OUTRO = 110;

const starts: number[] = [];
SHOTS.reduce((acc, s) => { starts.push(acc); return acc + s.dur - FADE; }, 0);
const outroStart = starts[starts.length - 1] + SHOTS[SHOTS.length - 1].dur - FADE;
export const TOTAL = outroStart + OUTRO;

const Photo: React.FC<{ shot: Shot; first: boolean }> = ({ shot, first }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, shot.dur], [0, 1], clamp);
  const { move } = shot;
  const op = interpolate(f, [0, FADE, shot.dur - FADE, shot.dur], [first ? 1 : 0, 1, 1, 0], clamp);
  return (
    <AbsoluteFill style={{ opacity: op, overflow: "hidden" }}>
      <Img src={staticFile(`shots/${shot.src}`)} style={{
        width: "100%", height: "100%", objectFit: "cover",
        transform: `translate(${interpolate(p, [0, 1], move.x)}px, ${interpolate(p, [0, 1], move.y)}px) scale(${interpolate(p, [0, 1], [move.from, move.to])})`,
        filter: shot.grade ?? NEUTRAL, transformOrigin: shot.origin ?? "50% 50%",
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 90% 72% at 50% 48%, transparent 58%, rgba(13,12,11,0.5) 100%)" }} />
      {shot.copy && <CopyBlock copy={shot.copy} dur={shot.dur} />}
    </AbsoluteFill>
  );
};

const CopyBlock: React.FC<{ copy: Copy; dur: number }> = ({ copy, dur }) => {
  const f = useCurrentFrame();
  const bar = rise(f, 12, 30);
  const out = interpolate(f, [dur - FADE - 10, dur - FADE + 2], [1, 0], clamp);
  const lines = copy.head.split("\n");
  const subT = rise(f, 34, 54);
  const top = copy.pos === "top";
  return (
    <AbsoluteFill style={{ justifyContent: top ? "flex-start" : "flex-end", padding: top ? "210px 84px 0" : "0 84px 270px" }}>
      <AbsoluteFill style={{
        opacity: out,
        background: top
          ? "linear-gradient(180deg, rgba(13,12,11,0.8) 0%, rgba(13,12,11,0.4) 24%, rgba(13,12,11,0) 46%)"
          : "linear-gradient(0deg, rgba(13,12,11,0.85) 0%, rgba(13,12,11,0.45) 26%, rgba(13,12,11,0) 50%)",
      }} />
      <div style={{ position: "relative", opacity: out }}>
        <div style={{ width: 64 * bar, height: 5, background: C.oxblood, marginBottom: 30 }} />
        {lines.map((l, i) => {
          const t = rise(f, 16 + i * 7, 40 + i * 7);
          return (
            <div key={i} style={{ overflow: "hidden" }}>
              <div style={{
                fontFamily: grotesk, fontWeight: 900, fontSize: 94, lineHeight: 0.98, letterSpacing: -3, whiteSpace: "nowrap",
                color: C.bone, transform: `translateY(${(1 - t) * 105}%)`,
              }}>{l}</div>
            </div>
          );
        })}
        {copy.sub && (
          <div style={{
            marginTop: 30, fontFamily: grotesk, fontWeight: 500, fontSize: 25, letterSpacing: 6,
            color: C.bone, opacity: subT * 0.85, transform: `translateY(${(1 - subT) * 12}px)`,
          }}>{copy.sub}</div>
        )}
      </div>
    </AbsoluteFill>
  );
};

const Opening: React.FC = () => {
  const f = useCurrentFrame();
  const a = rise(f, 10, 34), b = rise(f, 20, 46), c = rise(f, 32, 58);
  const out = interpolate(f, [74, 92], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "flex-start", padding: "0 84px 300px", opacity: out }}>
      <AbsoluteFill style={{ background: "linear-gradient(0deg, rgba(237,230,220,0.92) 0%, rgba(237,230,220,0.6) 30%, rgba(237,230,220,0) 52%)", opacity: a }} />
      <div style={{ position: "relative" }}>
        <div style={{ width: 64 * a, height: 5, background: C.oxblood, marginBottom: 30 }} />
        <div style={{ fontFamily: grotesk, fontWeight: 500, fontSize: 26, letterSpacing: 12, color: C.ink, opacity: b }}>
          EVERYDAY ESSENTIALS.
        </div>
        <div style={{
          fontFamily: bodoniIt, fontSize: 150, color: C.ink, opacity: c, lineHeight: 1.05, marginTop: 8,
          transform: `translateY(${(1 - c) * 20}px)`,
        }}>Elevated.</div>
      </div>
    </AbsoluteFill>
  );
};

const Outro: React.FC = () => {
  const f = useCurrentFrame();
  const bg = interpolate(f, [0, FADE], [0, 1], clamp);
  const logo = rise(f, 8, 40), word = rise(f, 22, 50), line = rise(f, 34, 62), cta = rise(f, 50, 76), handle = rise(f, 60, 86);
  return (
    <AbsoluteFill style={{ background: C.ink, opacity: bg, justifyContent: "center", alignItems: "center" }}>
      <div style={{ textAlign: "center" }}>
        <Img src={staticFile("brand/cw-bone.png")} style={{
          width: 400, opacity: logo, transform: `scale(${0.94 + 0.06 * logo})`,
        }} />
        <div style={{
          marginTop: 56, fontFamily: bodoni, fontSize: 74, letterSpacing: 16, marginRight: -16,
          color: C.bone, opacity: word,
        }}>COOPER WEAR</div>
        <div style={{ margin: "58px auto 0", width: 90 * line, height: 4, background: C.oxblood }} />
        <div style={{
          marginTop: 58, fontFamily: grotesk, fontWeight: 900, fontSize: 64, letterSpacing: -1,
          color: C.bone, opacity: cta, transform: `translateY(${(1 - cta) * 14}px)`,
        }}>DM TO ORDER.</div>
        <div style={{
          marginTop: 24, fontFamily: grotesk, fontWeight: 400, fontSize: 30, letterSpacing: 8,
          color: C.stone, opacity: handle,
        }}>@cooperwear.eg</div>
      </div>
    </AbsoluteFill>
  );
};

const Grain: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "overlay", opacity: 0.13 }}>
      <svg width="100%" height="100%">
        <filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={(f % 6) * 17} /></filter>
        <rect width="100%" height="100%" filter="url(#n)" />
      </svg>
    </AbsoluteFill>
  );
};

export const Essentials: React.FC = () => (
  <AbsoluteFill style={{ background: C.ink }}>
    {SHOTS.map((s, i) => (
      <Sequence key={s.src} from={starts[i]} durationInFrames={s.dur}><Photo shot={s} first={i === 0} /></Sequence>
    ))}
    <Sequence from={0} durationInFrames={100}><Opening /></Sequence>
    <Sequence from={outroStart} durationInFrames={OUTRO}><Outro /></Sequence>
    <Grain />
  </AbsoluteFill>
);

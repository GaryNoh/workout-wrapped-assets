// Workout Wrapped video engine. Everything that changes per person comes from WrappedData (see schema.ts).
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, Series, staticFile, useCurrentFrame } from "remotion";
import type { BgName, CounterScene, ListScene, NumFormat, QuestionScene, Scene, StampScene, WrappedData } from "./schema";

export const FPS = 30;
const C = { bg: "#1e1e1e", salmon: "#EA998F", ink: "#121212", white: "#EDEDED", closed: "#6F6A82" };
const KR = "Pretendard, sans-serif";
const NUM = "InterTight, Pretendard, sans-serif";
const ease = Easing.bezier(0.16, 1, 0.3, 1);
const countEase = Easing.bezier(0.45, 0, 0.15, 1);
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// text colour per background: label/notes stay white-ish, the accent changes (spec 1-2)
const ACC: Record<BgName, string> = { echo: "#EA998F", orbit: "#EA998F", spectrum: "#D4E884", portal: "#A3A2EE", scatter: "#A3A2EE", flow: "#FFFFFF" };
const LABEL_C = "#FFFFFF";
const NOTE_C = "#D9D9D9";

function hex(h: string) { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
function mixHex(a: string, b: string, k: number) {
  const x = hex(a), y = hex(b);
  return `rgb(${x.map((v, i) => Math.round(v + (y[i] - v) * k)).join(",")})`;
}

export function formatNum(v: number, f: NumFormat): string {
  let s: string;
  const r = Math.round(v);
  switch (f.kind) {
    case "comma": s = r.toLocaleString("en-US"); break;
    case "mmss": s = `${Math.floor(r / 60)}:${String(r % 60).padStart(2, "0")}`; break;
    case "hmmss": s = `${Math.floor(r / 3600)}:${String(Math.floor((r % 3600) / 60)).padStart(2, "0")}:${String(r % 60).padStart(2, "0")}`; break;
    case "decimal1": s = v.toFixed(1); break;
    default: s = String(r);
  }
  return `${f.prefix ?? ""}${s}${f.suffix ?? ""}`;
}

// text centred horizontally, vertically centred on y
const T: React.FC<{ y: number; size: number; w?: number; color: string; delay?: number; children: React.ReactNode; lh?: number }> = ({
  y, size, w = 700, color, delay = 0, children, lh = 1.25,
}) => {
  const f = useCurrentFrame();
  const a = interpolate(f, [delay, delay + 9], [0, 1], { ...cl, easing: ease });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, translate: `0 calc(-50% + ${(1 - a) * 24}px)`, textAlign: "center",
      fontFamily: KR, fontWeight: w, fontSize: size, color, letterSpacing: "-0.02em", lineHeight: lh, opacity: a, whiteSpace: "pre" }}>
      {children}
    </div>
  );
};

// gradient backgrounds exported from Wrapped Gradient Studio (9:16, 8s loops, default controls)
const Frame: React.FC<{ bg: BgName; bgAt?: number; children: React.ReactNode }> = ({ bg, bgAt = 0, children }) => (
  <AbsoluteFill style={{ backgroundColor: C.bg, overflow: "hidden" }}>
    <AbsoluteFill>
      <OffthreadVideo src={staticFile(`bg/${bg}.mp4`)} muted startFrom={Math.round(bgAt * FPS)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
    {children}
  </AbsoluteFill>
);

const QuipLine: React.FC<{ y: number; text: string; color: string; at: number }> = ({ y, text, color, at }) => {
  const f = useCurrentFrame();
  const a = interpolate(f, [at, at + 6], [0, 1], { ...cl, easing: ease });
  return <div style={{ position: "absolute", left: 0, right: 0, top: y, translate: `0 calc(-50% + ${(1 - a) * 14}px)`, textAlign: "center",
    fontFamily: KR, fontWeight: 700, fontSize: 52, letterSpacing: "-0.02em", color, opacity: a }}>{text}</div>;
};

// --- 숫자 올라가는 화면: quip / big number / label / note (+ optional distance track) ---
const Counter: React.FC<{ s: CounterScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const start = s.start ?? 0.15;
  const p = interpolate(f, [start * FPS, s.end * FPS], [0, 1], { ...cl, easing: countEase });
  const col = ACC[s.bg];
  const t = f / FPS;
  const qi = s.quips.filter(([a]) => t >= a);
  const q = qi.length ? qi[qi.length - 1] : null;
  return (
    <Frame bg={s.bg} bgAt={s.bgAt}>
      {q && <QuipLine key={q[1]} y={633} text={q[1]} color={col} at={q[0] * FPS} />}
      <div style={{ position: "absolute", left: 0, right: 0, top: 914, translate: "0 -50%", textAlign: "center", fontFamily: NUM, fontWeight: 900,
        fontSize: 236, letterSpacing: "-0.035em", color: col, lineHeight: 1 }}>{formatNum(s.from + (s.to - s.from) * p, s.format)}</div>
      <T y={1166} size={60} color={LABEL_C} delay={4}>{s.label}</T>
      {s.note && <T y={1290} size={36} w={500} color={NOTE_C} delay={s.end * FPS - 6} lh={1.45}>{s.note}</T>}
      {s.track && <Track p={p} col={col} stops={s.track.stops} value={s.track.value} />}
    </Frame>
  );
};

// distance metaphor bar: stops are [km, place], the last stop is the end of the bar
const Track: React.FC<{ p: number; col: string; stops: [number, string][]; value: number }> = ({ p, col, stops, value }) => {
  const km = value * p, x0 = 150, x1 = 930, total = stops[stops.length - 1][0];
  const X = (k: number) => x0 + ((x1 - x0) * Math.min(k, total)) / total;
  return (
    <div style={{ position: "absolute", left: 0, top: 1380, width: 1080, height: 120 }}>
      <div style={{ position: "absolute", left: x0, width: x1 - x0, top: 0, height: 8, borderRadius: 4, background: "#3a3a3a" }} />
      <div style={{ position: "absolute", left: x0, width: X(km) - x0, top: 0, height: 8, borderRadius: 4, background: col }} />
      {stops.map(([k, n]) => (
        <React.Fragment key={n}>
          <div style={{ position: "absolute", left: X(k) - 13, top: -9, width: 26, height: 26, borderRadius: 13, background: km >= k ? col : "#4a4a4a" }} />
          <div style={{ position: "absolute", left: X(k) - 100, width: 200, top: 38, textAlign: "center", fontFamily: KR, fontWeight: 700, fontSize: 36, color: km >= k ? C.white : "#8a8a8a" }}>{n}</div>
        </React.Fragment>
      ))}
    </div>
  );
};

// --- 질문 카드 ---
const Question: React.FC<{ s: QuestionScene }> = ({ s }) => (
  <Frame bg={s.bg} bgAt={s.bgAt}>
    {s.lines.map((l, i) => <T key={i} y={889 + i * 89} size={66} color={ACC[s.bg]} delay={6 + i * 4}>{l}</T>)}
    <T y={889 + s.lines.length * 89 + 32} size={36} w={500} color={NOTE_C} delay={16}>{s.sub}</T>
  </Frame>
);

// --- 결과가 쾅 찍히는 화면 (도장) ---
const Stamp: React.FC<{ s: StampScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const ac = ACC[s.bg];
  return (
    <Frame bg={s.bg} bgAt={s.bgAt}>
      <T y={633} size={52} color={ac}>{s.quip}</T>
      <div style={{ position: "absolute", left: 0, right: 0, top: 914, translate: "0 -50%", textAlign: "center", fontFamily: NUM, fontWeight: 900,
        fontSize: 250, letterSpacing: "-0.035em", color: ac, lineHeight: 1,
        scale: interpolate(f, [0, 12], [0.6, 1], { ...cl, easing: Easing.bezier(0.34, 1.56, 0.64, 1) }),
        opacity: interpolate(f, [0, 5], [0, 1], cl) }}>{s.big}</div>
      <T y={1166} size={60} color={LABEL_C} delay={4}>{s.label}</T>
      <T y={1290} size={36} w={500} color={NOTE_C} delay={8}>{s.note}</T>
    </Frame>
  );
};

// --- 올해 집중한 운동 (dropdown, focus on the open row) ---
const ROW_H = 190, OPEN_PHOTO = 740, OPEN_TEXT = 150;
const FavList: React.FC<{ s: ListScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const ac = ACC[s.bg];
  const opens = s.rows.map((_, i) => {
    const [a, b] = s.open[i] ?? [99, 99];
    return interpolate(t, [a, a + 0.55], [0, 1], { ...cl, easing: ease }) * (1 - interpolate(t, [b, b + 0.5], [0, 1], { ...cl, easing: ease }));
  });
  const anyOpen = Math.max(...opens);
  const extraOf = (r: ListScene["rows"][number]) => (r.photo ? OPEN_TEXT + OPEN_PHOTO + 40 : OPEN_TEXT);
  const hs = s.rows.map((r, i) => ROW_H - 60 * anyOpen * (1 - opens[i]) + extraOf(r) * opens[i]);
  const blockH = 120 + hs.reduce((a, b) => a + b, 0) + 90; // header + rows + footer
  const top0 = (1920 - blockH) / 2;
  let y = top0 + 120;
  const single = s.rows.length === 1; // one sport: no rank number, no "운동 시간 기준" footer
  return (
    <Frame bg={s.bg} bgAt={s.bgAt}>
      <T y={top0 + 20} size={56} color={ac}>{s.header}</T>
      {!single && <T y={top0 + blockH - 30} size={34} w={500} color={C.closed} delay={6}>{s.footer}</T>}
      <div style={{ position: "absolute", left: 66, width: 948, top: y, height: 3, background: "#5a5a5a" }} />
      {s.rows.map((r, i) => {
        const o = opens[i];
        const others = anyOpen * (1 - o); // how much this row recedes while another is open
        const appear = interpolate(f, [4 + i * 4, 13 + i * 4], [0, 1], { ...cl, easing: ease });
        const extra = extraOf(r);
        const baseH = ROW_H - 60 * others;
        const h = baseH + extra * o;
        const top = y; y += h;
        const col = mixHex(C.closed, ac, Math.max(o, 1 - anyOpen));
        const nameSize = 94 - 34 * others, rankSize = 64 - 22 * others;
        const midY = baseH / 2;
        return (
          <div key={r.name} style={{ position: "absolute", left: 66, width: 948, top, height: h, opacity: appear * (1 - 0.45 * others), overflow: "hidden" }}>
            {!single && <div style={{ position: "absolute", left: 20, top: midY, translate: "0 -50%", fontFamily: KR, fontWeight: 500, fontSize: rankSize, color: col }}>{i + 1}</div>}
            <div style={{ position: "absolute", left: single ? 20 : 20 + rankSize * 1.15, top: midY, translate: "0 -50%", fontFamily: KR, fontWeight: 800, fontSize: nameSize, letterSpacing: "-0.02em", color: col }}>{r.name}</div>
            <div style={{ position: "absolute", left: 20, right: 20, top: baseH - 20, height: extra, opacity: o, translate: `0 ${(1 - o) * 30}px` }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", height: OPEN_TEXT - 30 }}>
                {r.metrics.map((x, k) => (
                  <div key={k} style={{ flex: 1, textAlign: "center", fontFamily: KR, fontWeight: 800, fontSize: 68, color: ac, letterSpacing: "-0.02em", lineHeight: 1.1 }}>{x}</div>
                ))}
              </div>
              {r.photo && <Img src={staticFile(r.photo)} style={{ display: "block", margin: "0 auto", width: OPEN_PHOTO, height: OPEN_PHOTO, objectFit: "cover", objectPosition: r.photoPos ?? "50% 40%", borderRadius: 20 }} />}
            </div>
            <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 3, background: "#5a5a5a" }} />
          </div>
        );
      })}
    </Frame>
  );
};

// liquid title: condensed black italic, pale-blue halo, displaced by noise
type TL = { text: string; size: number; kr?: boolean; y: number };
const LiquidTitle: React.FC<{ id: string; lines: TL[]; center?: boolean; inEnd: number; outStart: number; outEnd: number }> = ({ id, lines, center, inEnd, outStart, outEnd }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const scale = interpolate(t, [0, inEnd, outStart, outEnd], [140, 7, 7, 160], { ...cl, easing: Easing.bezier(0.4, 0, 0.2, 1) });
  const op = interpolate(t, [0, 0.12, outEnd - 0.12, outEnd], [0, 1, 1, 0], cl);
  const bfx = 0.008 + 0.002 * Math.sin(t * 2.1), bfy = 0.022 + 0.006 * Math.sin(t * 1.7 + 1);
  return (
    <AbsoluteFill style={{ opacity: op }}>
      <svg width="0" height="0" style={{ position: "absolute" }}>
        <filter id={id} x="-10%" y="-40%" width="120%" height="180%">
          <feTurbulence type="fractalNoise" baseFrequency={`${bfx} ${bfy}`} numOctaves={2} seed={3} result="n" />
          <feDisplacementMap in="SourceGraphic" in2="n" scale={scale} xChannelSelector="R" yChannelSelector="G" />
        </filter>
      </svg>
      <div style={{ position: "absolute", inset: 0, filter: `url(#${id})` }}>
        {lines.map((l) => (
          <div key={l.text} style={{ position: "absolute", left: center ? 0 : 84, right: center ? 0 : undefined, top: l.y, translate: "0 -50%",
            textAlign: center ? "center" : "left", whiteSpace: "nowrap", color: "#111114", lineHeight: 1,
            textShadow: "0 0 2px #eef6ff, 0 0 4px #eef6ff, 0 0 6px #e4f0ff, 0 0 14px rgba(205,226,255,0.95), 0 0 30px rgba(190,215,255,0.55)",
            fontFamily: l.kr ? KR : "BarlowC, Rubik, sans-serif", fontWeight: l.kr ? 800 : 900, fontStyle: l.kr ? "normal" : "italic",
            fontSize: l.size, letterSpacing: l.kr ? "-0.05em" : "-0.01em" }}>
            <span style={{ display: "inline-block", transform: l.kr ? "scaleX(0.84) skewX(-10deg)" : undefined, transformOrigin: center ? "center" : "left" }}>{l.text}</span>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Opener: React.FC<{ year: number; bg: BgName; bgAt?: number; en?: boolean }> = ({ year, bg, bgAt, en }) => (
  <Frame bg={bg} bgAt={bgAt}>
    <LiquidTitle id="liqIn" center inEnd={0.4} outStart={1.6} outEnd={2.0}
      lines={en
        ? [{ text: `${year} WRAPPED`, size: 132, y: 850 }, { text: "WORKOUT", size: 270, y: 1040 }]
        : [{ text: `${year} WRAPPED`, size: 132, y: 760 }, { text: "WORKOUT", size: 270, y: 950 }, { text: "연말 결산", size: 140, kr: true, y: 1160 }]} />
  </Frame>
);
const Outro: React.FC<{ text: string; bg: BgName; bgAt?: number }> = ({ text, bg, bgAt }) => (
  <Frame bg={bg} bgAt={bgAt}>
    <LiquidTitle id="liqOut" center inEnd={0.5} outStart={1.55} outEnd={2.0} lines={[{ text, size: 168, y: 960 }]} />
  </Frame>
);

export const SceneView: React.FC<{ s: Scene; year: number; en?: boolean }> = ({ s, year, en }) => {
  switch (s.type) {
    case "opener": return <Opener year={year} bg={s.bg} bgAt={s.bgAt} en={en} />;
    case "outro": return <Outro text={s.text ?? `Goodbye, ${year}`} bg={s.bg} bgAt={s.bgAt} />;
    case "counter": return <Counter s={s} />;
    case "stamp": return <Stamp s={s} />;
    case "question": return <Question s={s} />;
    case "list": return <FavList s={s} />;
  }
};

export const frames = (sec: number) => Math.round(sec * FPS);
export const totalFrames = (d: WrappedData) => d.scenes.reduce((a, s) => a + frames(s.dur), 0);

export const Recap: React.FC<{ data: WrappedData }> = ({ data }) => (
  <AbsoluteFill style={{ backgroundColor: C.bg }}>
    <Series>
      {data.scenes.map((s, i) => <Series.Sequence key={i} durationInFrames={frames(s.dur)}><SceneView s={s} year={data.year} en={data.lang === "en"} /></Series.Sequence>)}
    </Series>
  </AbsoluteFill>
);

// one scene on its own, for quick stills: --props='{"data":...,"index":3}'
export const OneScene: React.FC<{ data: WrappedData; index: number }> = ({ data, index }) => <SceneView s={data.scenes[index]} year={data.year} en={data.lang === "en"} />;

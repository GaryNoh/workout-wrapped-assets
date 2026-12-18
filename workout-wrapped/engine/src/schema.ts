// Data contract for one Workout Wrapped video.
// The analysis step writes this JSON; the video engine only draws what is in it.

export type BgName = "echo" | "orbit" | "spectrum" | "portal" | "scatter" | "flow";

// How a counting number is printed while it moves from `from` to `to`.
export type NumFormat = {
  kind: "int" | "comma" | "mmss" | "hmmss" | "decimal1";
  prefix?: string; // e.g. "+"
  suffix?: string; // e.g. "일", "m"
};

export type Quip = [number, string]; // [seconds from scene start, text]

type Base = { dur: number; bg: BgName; bgAt?: number };

export type OpenerScene = Base & { type: "opener" };
export type OutroScene = Base & { type: "outro"; text?: string };

export type CounterScene = Base & {
  type: "counter";
  from: number;
  to: number;
  format: NumFormat;
  label: string;
  note?: string;
  quips: Quip[];
  start?: number; // count starts (s), default 0.15
  end: number; // count ends (s)
  track?: { stops: [number, string][]; value: number }; // distance metaphor bar, km
};

export type StampScene = Base & { type: "stamp"; big: string; quip: string; label: string; note: string };

export type QuestionScene = Base & { type: "question"; lines: string[]; sub: string };

export type ListRow = {
  name: string;
  metrics: [string, string, string]; // time, sessions, distance
  photo?: string; // file under public/, optional
  photoPos?: string; // CSS object-position, e.g. "50% 30%"
};
export type ListScene = Base & {
  type: "list";
  header: string;
  footer: string;
  rows: ListRow[]; // 1..3, ranked
  open: [number, number][]; // per row [open, close] seconds
};

export type Scene = OpenerScene | OutroScene | CounterScene | StampScene | QuestionScene | ListScene;

export type WrappedData = {
  year: number;
  scenes: Scene[];
  lang?: "ko" | "en"; // "en": English opener (no Korean line)
};

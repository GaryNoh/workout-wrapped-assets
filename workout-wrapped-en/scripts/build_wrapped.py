#!/usr/bin/env python3
"""metrics.json + copy.json (+ photos) -> wrapped.json, the only input of the video engine.

Usage: build_wrapped.py metrics.json copy.json -o wrapped.json [--year 2026] [--photos-dir DIR]

copy.json is written by Claude with the tone rules (spec 3-6, Do / Don't):
{
  "days_quips": ["좋아요", "꾸준하네요", "엄청난데요?"],
  "minutes_quips": ["이게 다예요?", "오, 좀 하는데?", "회사… 다니는 거 맞죠?"],
  "distance_quips": ["서울-부산 거리예요.", "이제부턴 바다예요.", "60km만 더 가면 제주도예요."],
  "growth_quips": ["더 빨라졌어요", "더 멀리 갔어요"],            # optional, defaults come from metrics
  "candidates": {"streak": ["쉬지 않고", "이 정도면 습관이에요"], "best_month": "여름이 제철이었네요"},  # only the chosen ones
  "photos": {"run": "run.jpg", "hike": "hike.jpg"},               # optional; files in --photos-dir
  "photo_pos": {"run": "62% 30%"}                                 # optional crop focus
}
English: metrics.json made with `analyze.py --lang en` gives English labels; copy.json lines are English then.
Scene order, lengths and backgrounds follow spec section 2; text colours follow the background (spec 1-2).
"""
import argparse, json, os, shutil

TXT = {
    "ko": dict(sessions="{n}번의 세션", q_grow=["{y}년, 그래서", "얼마나 성장했을까요?"], q_move_then=["그럼,", "얼마나 움직였을까요?"],
               q_move=["{y}년,", "얼마나 움직였을까요?"], sub="함께 알아봐요.", hours_days="약 {h}시간, 꼬박 {d}일", hours="약 {h}시간",
               minutes="총 운동 시간(분)", list_h="올해 집중한 운동", list_f="운동 시간 기준"),
    "en": dict(sessions="{n} sessions", q_grow=["So, in {y},", "how much did you grow?"], q_move_then=["Now,", "how much did you move?"],
               q_move=["In {y},", "how much did you move?"], sub="Let's find out.", hours_days="About {h} hours. That's {d} full days.",
               hours="About {h} hours", minutes="Minutes of training", list_h="Your top workouts", list_f="Ranked by total time"),
}
COUNTER_Q = [0, 1.2, 2.4]  # quip change times in a 3-quip counter (spec: >= 1.2 s apart)
POOL = ["scatter", "spectrum", "portal", "orbit", "echo"]  # backgrounds for inserted story scenes


def counter(bg, to, fmt, label, quips, end, dur, note=None, frm=0, bg_at=None, track=None):
    s = dict(type="counter", dur=dur, bg=bg, **({"bgAt": bg_at} if bg_at else {}), **{"from": frm}, to=to, format=fmt,
             label=label, end=end, quips=quips)
    if note:
        s["note"] = note
    if track:
        s["track"] = track
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("metrics")
    ap.add_argument("copy")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--year", type=int)
    ap.add_argument("--photos-dir", default=".")
    ap.add_argument("--public", default=os.path.join(os.path.dirname(__file__), "..", "engine", "public"))
    a = ap.parse_args()
    m = json.load(open(a.metrics, encoding="utf-8"))
    c = json.load(open(a.copy, encoding="utf-8"))
    year = a.year or int(m["period"]["last"][:4])
    en = m.get("lang") == "en"
    L = TXT["en" if en else "ko"]
    warn = []
    lim = 30 if en else 18
    for k in ("days_quips", "minutes_quips", "distance_quips"):
        if len(c.get(k, [])) != 3:
            raise SystemExit(f"COPY_MISSING {k}: need exactly 3 lines")
        warn += [f"{k}: '{q}' is {len(q)} chars (> {lim})" for q in c[k] if len(q) > lim]

    if en:
        days_label = "Days you worked out" if m["period"]["label"] == "1 year" else f"Workout days in {m['period']['label']}"
    else:
        days_label = "1년 중 운동한 날" if m["period"]["label"] == "1년" else f"{m['period']['label']} 동안 운동한 날"
    S = [dict(type="opener", dur=2, bg="echo")]
    S.append(counter("orbit", m["days"], {"kind": "int", "suffix": "" if en else "일"}, days_label, list(map(list, zip(COUNTER_Q, c["days_quips"]))),
                     2.3, 3.7, note=L["sessions"].format(n=m["sessions"])))

    growth = m.get("growth", [])[:2]
    if growth:
        S.append(dict(type="question", dur=2, bg="flow", lines=[l.format(y=year) for l in L["q_grow"]], sub=L["sub"]))
        gq = c.get("growth_quips", [])
        for k, (g, bg) in enumerate(zip(growth, ["spectrum", "portal"])):
            S.append(counter(bg, g["after"], g["fmt"], g["metric"], [], 1.6, 2.8, frm=g["before"]))
            S.append(dict(type="stamp", dur=2, bg=bg, bgAt=2.8, big=g["big"], quip=gq[k] if k < len(gq) else g["quip"],
                          label=g["metric"], note=g["note"]))
        S.append(dict(type="question", dur=2, bg="flow", bgAt=3, lines=L["q_move_then"], sub=L["sub"]))
    else:
        S.append(dict(type="question", dur=2, bg="flow", lines=[l.format(y=year) for l in L["q_move"]], sub=L["sub"]))
    note = (L["hours_days"] if m["full_days"] >= 1 else L["hours"]).format(h=f"{m['hours']:,}", d=m["full_days"])
    S.append(counter("scatter", m["minutes"], {"kind": "comma"}, L["minutes"], list(map(list, zip(COUNTER_Q, c["minutes_quips"]))),
                     2.6, 4, note=note))
    if en:
        laps = m["manhattan_laps"]
        lap_note = (f"About {laps:g} laps around Manhattan" if laps >= 1.05 else "About one lap around Manhattan" if laps >= 0.95
                    else f"{round(laps * 100)}% of a lap around Manhattan")
        S.append(counter("orbit", m["distance"], {"kind": "comma"}, f"Total distance ({m['units']})",
                         list(map(list, zip([0, 1.45, 2.6], c["distance_quips"]))), 2.6, 4, bg_at=4, note=lap_note))
    else:
        S.append(counter("orbit", m["km"], {"kind": "comma"}, "총 움직인 거리(km)",
                         list(map(list, zip([0, 1.45, 2.6], c["distance_quips"]))), 2.6, 4, bg_at=4, track=m["track"]))

    # list: rows open one after another, 1.85 s each, the last one stays >= 2.1 s
    rows, photos, pos = [], c.get("photos", {}), c.get("photo_pos", {})
    os.makedirs(os.path.join(a.public, "user"), exist_ok=True)
    for t in m["top3"]:
        r = dict(name=t["name"], metrics=t["metrics"])
        if t["sport"] in photos:
            src = os.path.join(a.photos_dir, photos[t["sport"]])
            dst = f"user/{t['sport'].replace(':', '_')}{os.path.splitext(src)[1].lower()}"
            shutil.copy(src, os.path.join(a.public, dst))
            r["photo"] = dst
            r["photoPos"] = pos.get(t["sport"], "50% 40%")
        rows.append(r)
    n = len(rows)
    opens = [[round(0.7 + 1.85 * k, 2), round(0.7 + 1.85 * (k + 1), 2)] for k in range(n)]
    opens[-1][1] = 99
    S.append(dict(type="list", dur=round(0.7 + 1.85 * (n - 1) + 2.1, 2), bg="echo", header=L["list_h"], footer=L["list_f"],
                  open=opens, rows=rows))
    S.append(dict(type="outro", dur=2, bg="echo"))

    # chosen extra story scenes (max 2): after the fixed story, between the Top 3 list and the outro (spec 3-7)
    chosen = [x for x in m.get("candidates", []) if x["id"] in c.get("candidates", {})][:2]
    for x in chosen:
        at = len(S) - 1  # just before the outro, in the order the user picked them
        prev_bg, next_bg = S[at - 1]["bg"], S[at]["bg"]
        bg = next(b for b in POOL if b not in (prev_bg, next_bg))
        q = c["candidates"][x["id"]]
        if x["screen"] == "counter":
            qs = q if isinstance(q, list) else [q] if isinstance(q, str) else [x["quip"]]
            sc = counter(bg, x["to"], x["format"], x["label"], [[0, qs[0]]] + ([[1.2, qs[1]]] if len(qs) > 1 else []), 1.6, 3.2,
                         note=x["note"])
        elif x["screen"] == "stamp":
            sc = dict(type="stamp", dur=2, bg=bg, big=x["big"], quip=q if isinstance(q, str) else q[0], label=x["label"], note=x["note"])
        else:
            sc = dict(type="question", dur=2, bg="flow" if "flow" not in (prev_bg, next_bg) else bg, lines=x["lines"], sub=x["sub"])
        S.insert(at, sc)

    # every number written in the copy must come from metrics.json (no made-up figures)
    import re
    known = json.dumps(m, ensure_ascii=False).replace(",", "")
    lines = [q for k in ("days_quips", "minutes_quips", "distance_quips") for q in c[k]]
    for v in c.get("candidates", {}).values():
        lines += v if isinstance(v, list) else [v] if isinstance(v, str) else []
    for q in lines:
        for n in re.findall(r"\d+(?:[.,]\d+)?", q):
            if n.replace(",", "") not in known:
                warn.append(f"number '{n}' in '{q}' is not in metrics.json")

    out = {"data": {"year": year, "scenes": S, **({"lang": "en"} if en else {})}}
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    total = sum(s["dur"] for s in S)
    print(f"OK scenes={len(S)} seconds={total:.1f}")
    for w in warn:
        print("WARN", w)


if __name__ == "__main__":
    main()

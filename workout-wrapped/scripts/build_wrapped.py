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
Scene order, lengths and backgrounds follow spec section 2; text colours follow the background (spec 1-2).
"""
import argparse, json, os, shutil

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
    warn = []
    for k in ("days_quips", "minutes_quips", "distance_quips"):
        if len(c.get(k, [])) != 3:
            raise SystemExit(f"COPY_MISSING {k}: need exactly 3 lines")
        warn += [f"{k}: '{q}' is {len(q)} chars (> 18)" for q in c[k] if len(q) > 18]

    days_label = "1년 중 운동한 날" if m["period"]["label"] == "1년" else f"{m['period']['label']} 동안 운동한 날"
    S = [dict(type="opener", dur=2, bg="echo")]
    S.append(counter("orbit", m["days"], {"kind": "int", "suffix": "일"}, days_label, list(map(list, zip(COUNTER_Q, c["days_quips"]))),
                     2.3, 3.7, note=f"{m['sessions']}번의 세션"))

    growth = m.get("growth", [])[:2]
    if growth:
        S.append(dict(type="question", dur=2, bg="flow", lines=[f"{year}년, 그래서", "얼마나 성장했을까요?"], sub="함께 알아봐요."))
        gq = c.get("growth_quips", [])
        for k, (g, bg) in enumerate(zip(growth, ["spectrum", "portal"])):
            S.append(counter(bg, g["after"], g["fmt"], g["metric"], [], 1.6, 2.8, frm=g["before"]))
            S.append(dict(type="stamp", dur=2, bg=bg, bgAt=2.8, big=g["big"], quip=gq[k] if k < len(gq) else g["quip"],
                          label=g["metric"], note=g["note"]))
        S.append(dict(type="question", dur=2, bg="flow", bgAt=3, lines=["그럼,", "얼마나 움직였을까요?"], sub="함께 알아봐요."))
    else:
        S.append(dict(type="question", dur=2, bg="flow", lines=[f"{year}년,", "얼마나 움직였을까요?"], sub="함께 알아봐요."))
    note = f"약 {m['hours']}시간, 꼬박 {m['full_days']}일" if m["full_days"] >= 1 else f"약 {m['hours']}시간"
    S.append(counter("scatter", m["minutes"], {"kind": "comma"}, "총 운동 시간(분)", list(map(list, zip(COUNTER_Q, c["minutes_quips"]))),
                     2.6, 4, note=note))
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
    S.append(dict(type="list", dur=round(0.7 + 1.85 * (n - 1) + 2.1, 2), bg="echo", header="올해 집중한 운동", footer="운동 시간 기준",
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

    out = {"data": {"year": year, "scenes": S}}
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    total = sum(s["dur"] for s in S)
    print(f"OK scenes={len(S)} seconds={total:.1f}")
    for w in warn:
        print("WARN", w)


if __name__ == "__main__":
    main()

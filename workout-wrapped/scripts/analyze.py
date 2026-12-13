#!/usr/bin/env python3
"""activities.csv (normalize.py output) -> metrics.json: every number the video can use.

Usage: analyze.py activities.csv -o metrics.json [--home 서울]
Only rows with an empty `flag` are counted. Time is elapsed time everywhere.
"""
import argparse, csv, datetime as dt, json, statistics
from collections import Counter, defaultdict

KO = {"run": "러닝", "swim": "수영", "hike": "등산", "ride": "사이클", "walk": "걷기", "strength": "웨이트", "other": "기타"}
# sports outside the six main groups keep their own name (Apple Health names translated; user-given names kept)
OTHER_KO = {"Yoga": "요가", "Pilates": "필라테스", "Tennis": "테니스", "Badminton": "배드민턴", "Soccer": "축구", "Basketball": "농구",
            "Golf": "골프", "Climbing": "클라이밍", "Dance": "댄스", "Rowing": "로잉", "Elliptical": "일립티컬",
            "HighIntensityIntervalTraining": "HIIT", "Boxing": "복싱", "TableTennis": "탁구", "Skiing": "스키", "Snowboarding": "스노보드"}


def group_of(r):
    return r["sport"] if r["sport"] != "other" else "other:" + r["sport_raw"]


def name_of(g):
    if not g.startswith("other:"):
        return KO[g]
    raw = g.split(":", 1)[1]
    return OTHER_KO.get(raw, "기타" if raw.startswith("samsung_") or raw == "unknown" else raw)

# distance metaphor ladder from Seoul, km (rough travel distance; copy always says "정도")
LADDER = [(52, "인천공항"), (160, "대전"), (300, "대구"), (400, "부산"), (696, "제주"), (1160, "도쿄"), (2000, "홍콩"),
          (3700, "방콕"), (5500, "시드니의 절반"), (9000, "파리"), (40075, "지구 한 바퀴")]
MOUNTAINS = [("남산", 262), ("북한산", 836), ("지리산", 1915), ("한라산", 1947), ("후지산", 3776), ("에베레스트", 8849)]


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["flag"]:
                continue
            r["start"] = dt.datetime.strptime(r["start_local"], "%Y-%m-%d %H:%M")
            for k in ("elapsed_s", "moving_s", "distance_m", "elev_m", "race"):
                r[k] = int(float(r[k] or 0))
            rows.append(r)
    return sorted(rows, key=lambda r: r["start"])


def hm(sec):
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def growth(rows, q1, q3):
    """Compare the BEST effort of the first quarter of the period ("연초") with the best of the last quarter ("연말").
    Best efforts ignore easy days; quarters (not halves) show the change across the year instead of a mid-year peak.
    Needs >= 2 qualifying sessions in each quarter. Returns candidates sorted by relative improvement."""
    out = []

    def best(sel, key, better):
        a = [key(r) for r in sel if r["start"] < q1]
        b = [key(r) for r in sel if r["start"] >= q3]
        a = [x for x in a if x]
        b = [x for x in b if x]
        if len(a) < 2 or len(b) < 2:
            return None
        return (min(a), min(b)) if better == "low" else (max(a), max(b))

    runs = [r for r in rows if r["sport"] == "run"]
    for km, lo, hi in ((10, 9.8, 10.8), (5, 4.9, 5.5)):
        sel = [r for r in runs if lo * 1000 <= r["distance_m"] <= hi * 1000]
        # race-marked efforts count first if both halves have one
        v = best(sel, lambda r: round(r["moving_s"] * km * 1000 / r["distance_m"]), "low")
        if v and v[1] < v[0]:
            out.append(dict(sport="run", metric=f"러닝 {km}km 기록", before=v[0], after=v[1], unit="sec",
                            big=f"-{hm(v[0] - v[1])}", quip="더 빨라졌어요", rel=(v[0] - v[1]) / v[0],
                            note=f"{hm(v[0])} → {hm(v[1])}", fmt={"kind": "mmss"} if v[0] < 3600 else {"kind": "hmmss"}))
            break
    swims = [r for r in rows if r["sport"] == "swim" and r["elapsed_s"] >= 20 * 60 and r["distance_m"] > 0]
    v = best(swims, lambda r: round(r["distance_m"] / (r["elapsed_s"] / 3600)), "high")
    if v and v[1] > v[0]:
        out.append(dict(sport="swim", metric="수영 1시간 거리", before=v[0], after=v[1], unit="m",
                        big=f"+{v[1] - v[0]:,}m", quip="더 멀리 갔어요", rel=(v[1] - v[0]) / v[0],
                        note=f"{v[0]:,}m → {v[1]:,}m", fmt={"kind": "comma", "suffix": "m"}))
    rides = [r for r in rows if r["sport"] == "ride" and r["distance_m"] >= 10000]
    v = best(rides, lambda r: round(r["distance_m"] / r["moving_s"] * 3.6, 1), "high")
    if v and v[1] > v[0]:
        out.append(dict(sport="ride", metric="사이클 평균 속도", before=v[0], after=v[1], unit="km/h",
                        big=f"+{v[1] - v[0]:.1f}", quip="더 빨라졌어요", rel=(v[1] - v[0]) / v[0],
                        note=f"{v[0]}km/h → {v[1]}km/h", fmt={"kind": "decimal1", "suffix": "km/h"}))
    hikes = [r for r in rows if r["sport"] == "hike"]
    v = best(hikes, lambda r: r["elev_m"], "high")
    if v and v[1] > v[0]:
        out.append(dict(sport="hike", metric="등산 1회 오른 높이", before=v[0], after=v[1], unit="m",
                        big=f"+{v[1] - v[0]:,}m", quip="더 높이 올랐어요", rel=(v[1] - v[0]) / v[0],
                        note=f"{v[0]:,}m → {v[1]:,}m", fmt={"kind": "comma", "suffix": "m"}))
    return sorted(out, key=lambda g: -g["rel"])


def streak(days):
    best = cur = 1
    s = bs = be = days[0]
    for a, b in zip(days, days[1:]):
        if (b - a).days == 1:
            cur += 1
        else:
            cur, s = 1, b
        if cur > best:
            best, bs, be = cur, s, b
    return best, bs, be


def ladder(km):
    """[start, previous landmark, first landmark >= km] so the bar ends just past the total."""
    nxt = next((x for x in LADDER if x[0] >= km), LADDER[-1])
    i = LADDER.index(nxt)
    stops = [(0, "서울")] + ([LADDER[i - 1]] if i > 0 else []) + [nxt]
    return [[k, n] for k, n in stops]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    rows = load(a.csv)
    if not rows:
        raise SystemExit("NO_ROWS")
    days = sorted({r["start"].date() for r in rows})
    first, last = rows[0]["start"], rows[-1]["start"]
    span_days = (last.date() - first.date()).days + 1
    q1, q3 = first + (last - first) / 4, first + (last - first) * 3 / 4
    total_s = sum(r["elapsed_s"] for r in rows)
    km = sum(r["distance_m"] for r in rows) / 1000

    by = defaultdict(list)
    for r in rows:
        by[group_of(r)].append(r)
    top = sorted(by.items(), key=lambda kv: -sum(r["elapsed_s"] for r in kv[1]))
    # Top 3 only lists sports done at least 3 times; if none qualifies, the single biggest sport is still shown
    qualified = [kv for kv in top if len(kv[1]) >= 3] or top[:1]
    top3 = []
    for s, rs in qualified[:3]:
        h = sum(r["elapsed_s"] for r in rs) / 3600
        d = sum(r["distance_m"] for r in rs) / 1000
        third = f"{d:,.1f}km" if d >= 1 else f"평균 {round(sum(r['elapsed_s'] for r in rs) / len(rs) / 60)}분"
        top3.append(dict(sport=s, name=name_of(s), hours=round(h, 1), sessions=len(rs), km=round(d, 1),
                         metrics=[f"{round(h)}시간", f"{len(rs)}회", third]))

    # ---- extra story candidates: only ones that actually hold for this person ----
    cands = []
    month_h = Counter()
    for r in rows:
        month_h[(r["start"].year, r["start"].month)] += r["elapsed_s"] / 3600
    (y, m), mh = month_h.most_common(1)[0]
    avg_mh = statistics.mean(month_h.values())
    if len(month_h) >= 3 and mh >= avg_mh * 1.3:
        cands.append(dict(id="best_month", screen="stamp", big=f"{m}월", label="가장 열심히 운동한 달",
                          note=f"한 달에 {mh:.1f}시간", data=dict(year=y, month=m, hours=round(mh, 1), avg=round(avg_mh, 1))))
    n, s, e = streak(days)
    if n >= 5:
        cands.append(dict(id="streak", screen="counter", to=n, format={"kind": "int", "suffix": "일"}, label="최장 연속 운동",
                          note=f"{s.month}월 {s.day}일 → {e.month}월 {e.day}일", data=dict(days=n)))
    lr = max(rows, key=lambda r: r["elapsed_s"])
    if lr["elapsed_s"] >= 2 * 3600:
        place = f"{name_of(group_of(lr))} {lr['distance_m'] / 1000:.1f}km" if lr["distance_m"] else name_of(group_of(lr))
        cands.append(dict(id="longest", screen="stamp", big=hm(lr["elapsed_s"]), label=place,
                          note=f"{lr['start'].month}월 {lr['start'].day}일", data=dict(sport=lr["sport"], sec=lr["elapsed_s"])))
    elev = sum(r["elev_m"] for r in rows)
    if elev >= 1000:
        # most familiar comparison first: Everest when it fits, else Hallasan, else smaller Korean peaks
        mtn = next(m for m in sorted(MOUNTAINS, key=lambda m: -m[1]) if m[0] in ("에베레스트", "한라산", "북한산", "남산") and m[1] <= elev)
        cands.append(dict(id="elevation", screen="counter", to=elev, format={"kind": "comma", "suffix": "m"}, label="총 오른 높이",
                          note=f"{mtn[0]} {elev / mtn[1]:.1f}번 정도", data=dict(m=elev, mountain=mtn[0], times=round(elev / mtn[1], 1))))
    # time of day: counted per day by the first workout's start time, shown like the other counters ("163일")
    first_start = {}
    for r in rows:
        d, h = r["start"].date(), r["start"].hour + r["start"].minute / 60
        first_start[d] = min(first_start.get(d, 99), h)
    last_start = {}
    for r in rows:
        d, h = r["start"].date(), r["start"].hour + r["start"].minute / 60
        last_start[d] = max(last_start.get(d, -1), h)
    nd = len(first_start)
    tod = None
    for H in (6, 7, 8, 9):  # earliest cut-off that covers at least half of the workout days
        k = sum(1 for v in first_start.values() if v < H)
        if k / nd >= 0.5:
            tod = dict(band="아침", to=k, label=f"{H}시 전에 운동을 시작한 날", share=k / nd, cut=H)
            break
    if not tod:
        for H in (20, 19, 18):  # latest cut-off for evening people
            k = sum(1 for v in last_start.values() if v >= H)
            if k / nd >= 0.5:
                tod = dict(band="저녁", to=k, label=f"저녁 {H - 12}시 이후에 운동한 날", share=k / nd, cut=H)
                break
    if tod:
        cands.append(dict(id="time_of_day", screen="counter", to=tod["to"], format={"kind": "int", "suffix": "일"},
                          label=tod["label"], note=f"운동한 날의 {round(tod['share'] * 100)}%",
                          quip=f"알고 보니 {tod['band']} 운동러", data=dict(band=tod["band"], cut=tod["cut"], days=tod["to"], share=round(tod["share"], 2))))
    period_start = days[0]
    for s, rs in by.items():
        f0 = min(r["start"] for r in rs).date()
        if not s.startswith("other:samsung_") and (f0 - period_start).days >= 60 and len(rs) >= 3:
            cands.append(dict(id="new_sport", screen="stamp", big="NEW", label=name_of(s),
                              note=f"{f0.month}월 시작, {len(rs)}번", data=dict(sport=s, first=f0.isoformat(), sessions=len(rs))))
            break

    warnings = []
    if len(rows) < 5:
        warnings.append("few_records")  # tell the user before rendering: the video will be short and simple
    out = dict(
        warnings=warnings,
        period=dict(first=first.date().isoformat(), last=last.date().isoformat(), span_days=span_days,
                    label="1년" if span_days >= 330 else f"{round(span_days / 30.4)}개월"),
        days=len(days), sessions=len(rows),
        minutes=round(total_s / 60), hours=round(total_s / 3600), full_days=round(total_s / 86400),
        km=round(km), track=dict(stops=ladder(km), value=round(km), to_last_stop=ladder(km)[-1][0] - round(km)),
        top3=top3, growth=growth(rows, q1, q3)[:2], candidates=cands,
    )
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

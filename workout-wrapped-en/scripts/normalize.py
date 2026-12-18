#!/usr/bin/env python3
"""Turn any supported workout export into one common activities CSV, plus a check report.

Usage:
  normalize.py packed  <packed.txt> --source garmin|strava  -o activities.csv
  normalize.py garmin_csv <Activities.csv>  [more.csv ...]  -o activities.csv
  normalize.py strava_export <activities.csv>               -o activities.csv
  normalize.py apple <export.zip | export.xml>               -o activities.csv
  normalize.py samsung <com.samsung.shealth.exercise.*.csv>  -o activities.csv
Every mode also writes <output>.report.json (see check()).

Common columns:
  start_local (YYYY-MM-DD HH:MM, local clock), date, sport, sport_raw, elapsed_s, moving_s,
  distance_m, elev_m, race, source, flag
sport is one of: run, swim, hike, ride, walk, strength, other.
flag is empty for normal rows; otherwise a reason the row is left out of totals (see check()).
"""
import argparse, csv, datetime as dt, json, re, sys
from collections import Counter

DAYS = 365

# raw activity names -> common sport. Garmin typeKeys, Strava sport_type, and Korean/English CSV labels.
SPORT_MAP = {
    "run": ["running", "track_running", "trail_running", "treadmill_running", "indoor_running", "street_running", "virtual_run",
            "run", "trailrun", "virtualrun", "러닝", "달리기", "트레일 러닝", "트랙 러닝", "트레드밀 러닝", "실내 러닝"],
    "swim": ["lap_swimming", "open_water_swimming", "swimming", "swim", "수영", "실내 수영", "풀 수영", "오픈 워터 수영", "pool swim", "open water swim"],
    "hike": ["hiking", "mountaineering", "hike", "등산", "하이킹"],
    "ride": ["cycling", "road_biking", "mountain_biking", "indoor_cycling", "virtual_ride", "gravel_cycling", "e_bike_fitness",
             "ride", "virtualride", "mountainbikeride", "gravelride", "ebikeride", "사이클링", "자전거", "실내 사이클링", "산악 자전거"],
    "walk": ["walking", "casual_walking", "speed_walking", "walk", "걷기"],
    "strength": ["strength_training", "weighttraining", "crossfit", "근력 운동", "근력 트레이닝", "웨이트 트레이닝"],
}
LOOKUP = {k.lower(): s for s, ks in SPORT_MAP.items() for k in ks}

KEYWORDS = [("swim", ["swim", "수영"]), ("run", ["run", "러닝", "달리기", "조깅"]), ("hike", ["hik", "등산", "mountaineer"]),
            ("ride", ["cycl", "bik", "ride", "자전거", "사이클"]), ("walk", ["walk", "걷기", "산책"]),
            ("strength", ["strength", "weight", "근력", "웨이트", "crossfit"])]


def sport_of(raw: str) -> str:
    k = str(raw).strip().lower()
    if k in LOOKUP:
        return LOOKUP[k]
    if k.replace(" ", "_") in LOOKUP:
        return LOOKUP[k.replace(" ", "_")]
    for s, words in KEYWORDS:  # display names like "Lap Swimming", "Treadmill Running", "실내 수영"
        if any(w in k for w in words):
            return s
    return "other"


# ---------- readers ----------
def read_packed(path, source):
    """Rows produced by collect_garmin.js / collect_strava.js (chunks concatenated)."""
    text = open(path, encoding="utf-8").read().strip()
    head, body = text.split("\n", 1)
    sports = head.lstrip("#").split("|")
    out = []
    for rec in filter(None, body.replace("\n", "").split(";")):
        t, si, el, mv, dist, elev, race = rec.split(",")
        start = dt.datetime.fromtimestamp(int(t, 36), dt.timezone.utc).replace(tzinfo=None)
        raw = sports[int(si)]
        out.append(dict(start=start, sport_raw=raw, elapsed_s=int(el, 36), moving_s=int(mv, 36),
                        distance_m=int(dist, 36), elev_m=int(elev, 36), race=int(race), source=source))
    return out


def hms(v):
    """'1:02:03', '02:03', '1:02:03.5', '--' -> seconds."""
    v = str(v).strip()
    if not v or v in {"--", "-"}:
        return 0
    parts = [float(p) for p in v.split(":")]
    s = 0.0
    for p in parts:
        s = s * 60 + p
    return int(round(s))


def num(v):
    v = str(v).strip().replace(",", "")
    if not v or v in {"--", "-"}:
        return 0.0
    try:
        return float(v)
    except ValueError:
        return 0.0


# Garmin "All Activities" -> Export CSV. Header language follows the account language.
GARMIN_COLS = {
    "type": ["Activity Type", "활동 종류", "활동 유형"],
    "date": ["Date", "날짜"],
    "distance": ["Distance", "거리"],
    "time": ["Time", "시간"],
    "elapsed": ["Elapsed Time", "경과 시간"],
    "moving": ["Moving Time", "이동 시간"],
    "ascent": ["Total Ascent", "총 상승", "상승 고도"],
}


def pick(header, names):
    for n in names:
        if n in header:
            return n
    return None


def read_garmin_csv(paths, imperial=False):
    rows, units_note = [], None
    for p in paths:
        with open(p, encoding="utf-8-sig") as f:
            r = csv.DictReader(f)
            h = r.fieldnames or []
            col = {k: pick(h, v) for k, v in GARMIN_COLS.items()}
            if not (col["type"] and col["date"] and (col["time"] or col["elapsed"])):
                raise SystemExit(f"NOT_GARMIN_CSV {p}: header {h[:8]}")
            for row in r:
                raw = row[col["type"]]
                start = None
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y. %m. %d. %H:%M:%S", "%m/%d/%Y %H:%M"):
                    try:
                        start = dt.datetime.strptime(row[col["date"]].strip(), fmt)
                        break
                    except ValueError:
                        pass
                if start is None:
                    continue
                d = num(row[col["distance"]]) if col["distance"] else 0.0
                sp = sport_of(raw)
                # Garmin prints swim distance in metres (or yards) and everything else in km (or miles).
                if imperial:  # account set to statute units: miles, yards for swims, feet for ascent
                    dist_m = d * 0.9144 if sp == "swim" else d * 1609.344
                else:
                    dist_m = d if sp == "swim" else d * 1000
                el = hms(row[col["elapsed"]]) if col["elapsed"] else hms(row[col["time"]])
                mv = hms(row[col["moving"]]) if col["moving"] else hms(row[col["time"]]) if col["time"] else el
                rows.append(dict(start=start, sport_raw=raw, elapsed_s=el or mv, moving_s=mv or el, distance_m=round(dist_m),
                                 elev_m=round(num(row[col["ascent"]]) * (0.3048 if imperial else 1)) if col["ascent"] else 0,
                                 race=0, source="garmin_csv"))
    return rows


def read_strava_export(path):
    """activities.csv from Strava 'Download your data'. Duplicate column names: the 2nd Distance is metres."""
    with open(path, encoding="utf-8-sig") as f:
        r = csv.reader(f)
        h = next(r)
        idx = {}
        for i, n in enumerate(h):
            idx.setdefault(n, []).append(i)
        need = ["Activity Date", "Activity Type", "Elapsed Time"]
        if not all(n in idx for n in need):
            raise SystemExit(f"NOT_STRAVA_EXPORT {path}: header {h[:8]}")
        rows = []
        for row in r:
            g = lambda n, k=0: row[idx[n][k]] if n in idx and len(idx[n]) > k else ""
            try:
                start = dt.datetime.strptime(g("Activity Date"), "%b %d, %Y, %I:%M:%S %p")  # UTC in the export
            except ValueError:
                continue
            dist_m = num(g("Distance", 1)) if len(idx.get("Distance", [])) > 1 else num(g("Distance")) * 1000
            el = int(num(g("Elapsed Time")))
            mv = int(num(g("Moving Time"))) or el
            rows.append(dict(start=start, sport_raw=g("Activity Type"), elapsed_s=el, moving_s=mv, distance_m=round(dist_m),
                             elev_m=round(num(g("Elevation Gain"))), race=0, source="strava_export"))
        return rows


# ---------- Apple Health (iPhone 건강 앱 → 모든 건강 데이터 내보내기 → export.zip) ----------
# Only <Workout> elements are read, streaming, so a multi-GB export.xml does not fill memory.
APPLE_TYPES = {
    "Running": "run", "Swimming": "swim", "Hiking": "hike", "Cycling": "ride", "Walking": "walk",
    "TraditionalStrengthTraining": "strength", "FunctionalStrengthTraining": "strength", "CrossTraining": "strength",
}
UNIT_M = {"m": 1, "km": 1000, "mi": 1609.344, "yd": 0.9144, "ft": 0.3048, "cm": 0.01}


def read_apple(path):
    import io, xml.etree.ElementTree as ET, zipfile
    if zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        name = next((n for n in z.namelist() if n.endswith("export.xml") and "cda" not in n.lower()), None)
        if not name:
            raise SystemExit(f"NOT_APPLE_EXPORT {path}: no export.xml inside")
        fh = z.open(name)
    else:
        fh = open(path, "rb")
    rows = []
    for _, el in ET.iterparse(fh, events=("end",)):
        if el.tag == "Workout":
            a = el.attrib
            kind = a.get("workoutActivityType", "").replace("HKWorkoutActivityType", "")
            start = dt.datetime.strptime(a["startDate"][:19], "%Y-%m-%d %H:%M:%S")  # already local time ("+0900" after)
            end = dt.datetime.strptime(a["endDate"][:19], "%Y-%m-%d %H:%M:%S")
            dur = float(a.get("duration", 0) or 0) * (60 if a.get("durationUnit", "min") == "min" else 1)
            el_s = int((end - start).total_seconds()) or int(dur)
            dist = float(a.get("totalDistance", 0) or 0) * UNIT_M.get(a.get("totalDistanceUnit", "km"), 1000)
            if not dist:  # iOS 16+: distance sits in a child WorkoutStatistics element
                for st in el.iter("WorkoutStatistics"):
                    if "Distance" in st.attrib.get("type", ""):
                        dist = float(st.attrib.get("sum", 0) or 0) * UNIT_M.get(st.attrib.get("unit", "km"), 1000)
                        break
            elev = 0.0
            for md in el.iter("MetadataEntry"):
                if md.attrib.get("key") == "HKElevationAscended":
                    v = md.attrib.get("value", "0").split()
                    elev = float(v[0]) * UNIT_M.get(v[1] if len(v) > 1 else "m", 1)
            rows.append(dict(start=start, sport_raw=APPLE_TYPES.get(kind, kind) if kind in APPLE_TYPES else kind,
                             elapsed_s=el_s, moving_s=int(dur) or el_s, distance_m=round(dist), elev_m=round(elev), race=0, source="apple_health"))
            el.clear()
        elif el.tag in ("Record", "ActivitySummary", "Correlation"):
            el.clear()  # the bulk of the file; drop as we go
    return rows


# ---------- Samsung Health (앱 설정 → 개인 데이터 다운로드 → com.samsung.shealth.exercise.*.csv) ----------
# Line 1 is metadata, line 2 the header; column names carry a long prefix, so they are matched by their ending.
SAMSUNG_TYPES = {1001: "walk", 1002: "run", 11007: "ride", 13001: "hike", 14001: "swim", 14002: "swim",
                 10007: "strength", 10004: "strength", 15005: "strength", 0: "other"}


def read_samsung(paths):
    rows = []
    for p in paths:
        with open(p, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
        hdr_i = next((i for i, l in enumerate(lines[:3]) if "start_time" in l and "exercise_type" in l), None)
        if hdr_i is None:
            raise SystemExit(f"NOT_SAMSUNG_EXERCISE_CSV {p}: use the file named com.samsung.shealth.exercise.*.csv")
        r = csv.reader(lines[hdr_i:])
        h = next(r)
        col = lambda end: next((i for i, n in enumerate(h) if n.endswith(end)), None)
        ci = dict(start=col("start_time"), end=col("end_time"), type=col("exercise_type"), dur=col("duration"),
                  dist=col("distance"), off=col("time_offset"), up=col("altitude_gain"))
        for row in r:
            if not row or ci["start"] is None or len(row) <= ci["start"] or not row[ci["start"]]:
                continue
            g = lambda k: row[ci[k]] if ci[k] is not None and ci[k] < len(row) else ""
            try:
                start = dt.datetime.strptime(g("start")[:19], "%Y-%m-%d %H:%M:%S")  # stored in UTC
            except ValueError:
                continue
            m = re.match(r"UTC([+-])(\d{2})(\d{2})", g("off") or "")
            if m:
                sign = 1 if m.group(1) == "+" else -1
                start += sign * dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3)))
            code = int(float(g("type") or 0))
            dur = int(num(g("dur")) / 1000)  # milliseconds
            rows.append(dict(start=start, sport_raw=SAMSUNG_TYPES.get(code, f"samsung_{code}"), elapsed_s=dur, moving_s=dur,
                             distance_m=round(num(g("dist"))), elev_m=round(num(g("up"))), race=0, source="samsung_health"))
    return rows


# ---------- checks ----------
def flag_of(r):
    """Reason to leave a row out of totals, or ''. Kept in the file so the user can see and overrule it."""
    h = r["elapsed_s"] / 3600
    if r["elapsed_s"] < 60:
        return "too_short"
    if r["sport"] == "swim" and h > 3:
        return "watch_left_running"  # e.g. a 13 h pool swim
    if r["sport"] in {"run", "walk", "strength", "other"} and h > 8:
        return "watch_left_running"
    if r["sport"] == "run" and r["distance_m"] > 0 and r["distance_m"] / max(r["moving_s"], 1) * 3.6 > 25:
        return "gps_or_vehicle"
    if r["sport"] in {"run", "walk", "hike", "ride"} and 0 < r["distance_m"] < 1000:
        return "under_1km"  # spec 3-2: under 1 km is left out
    return ""


def dedupe(rows):
    rows = sorted(rows, key=lambda r: r["start"])
    out = []
    for r in rows:
        if out and r["sport"] == out[-1]["sport"] and abs((r["start"] - out[-1]["start"]).total_seconds()) < 120:
            continue  # same activity uploaded twice / two CSVs overlapping
        out.append(r)
    return out


def check(rows, end):
    start = end - dt.timedelta(days=DAYS)
    kept = [r for r in rows if not r["flag"]]
    first = min((r["start"] for r in rows), default=None)
    months = sorted({r["start"].strftime("%Y-%m") for r in kept})
    gap_days = (first - start).days if first else DAYS
    rep = {
        "period": [start.date().isoformat(), end.date().isoformat()],
        "rows": len(rows),
        "kept": len(kept),
        "first": first.date().isoformat() if first else None,
        "last": max(r["start"] for r in rows).date().isoformat() if rows else None,
        # > 31 days missing at the start usually means the Garmin list was not scrolled far enough,
        # or Strava was connected later than the watch. The skill tells the user (spec 3-1 retry rules).
        "coverage_ok": gap_days <= 31,
        "missing_from_start_days": max(gap_days, 0),
        "months_with_data": months,
        "flagged": Counter(r["flag"] for r in rows if r["flag"]),
        "flagged_examples": [
            {"start": r["start"].strftime("%Y-%m-%d %H:%M"), "sport": r["sport_raw"], "hours": round(r["elapsed_s"] / 3600, 1), "flag": r["flag"]}
            for r in rows if r["flag"] and r["flag"] != "under_1km"][:10],
        "unknown_sports": dict(Counter(r["sport_raw"] for r in kept if r["sport"] == "other")),
        "by_sport": {},
    }
    for s in sorted({r["sport"] for r in kept}):
        rs = [r for r in kept if r["sport"] == s]
        rep["by_sport"][s] = {"sessions": len(rs), "hours": round(sum(r["elapsed_s"] for r in rs) / 3600, 1),
                              "km": round(sum(r["distance_m"] for r in rs) / 1000, 1)}
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["packed", "garmin_csv", "strava_export", "apple", "samsung"])
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--source", default="garmin")
    ap.add_argument("--end", help="period end date YYYY-MM-DD (default: today)")
    ap.add_argument("--rename", action="append", default=[], help='raw sport name the user explained, e.g. "samsung_15006=요가"')
    ap.add_argument("--imperial", action="store_true", help="garmin_csv only: distances in miles/yards, ascent in feet")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()

    if a.mode == "packed":
        rows = [r for p in a.inputs for r in read_packed(p, a.source)]
    elif a.mode == "garmin_csv":
        rows = read_garmin_csv(a.inputs, a.imperial)
    elif a.mode == "strava_export":
        rows = read_strava_export(a.inputs[0])
    elif a.mode == "apple":
        rows = read_apple(a.inputs[0])
    else:
        rows = read_samsung(a.inputs)

    end = dt.datetime.strptime(a.end, "%Y-%m-%d") + dt.timedelta(days=1) if a.end else dt.datetime.now()
    names = dict(x.split("=", 1) for x in a.rename)
    for r in rows:
        r["sport_raw"] = names.get(r["sport_raw"], r["sport_raw"])
        r["sport"] = sport_of(r["sport_raw"])
    rows = [r for r in dedupe(rows) if end - dt.timedelta(days=DAYS) <= r["start"] < end]
    for r in rows:
        r["flag"] = flag_of(r)

    cols = ["start_local", "date", "sport", "sport_raw", "elapsed_s", "moving_s", "distance_m", "elev_m", "race", "source", "flag"]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({**{k: r[k] for k in cols if k in r}, "start_local": r["start"].strftime("%Y-%m-%d %H:%M"), "date": r["start"].date().isoformat()})
    rep = check(rows, end)
    json.dump(rep, open(a.out + ".report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

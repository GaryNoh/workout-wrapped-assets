---
name: workout-wrapped-en
description: Turns a year of Garmin, Strava, Apple Health or Samsung Health workouts into a Spotify Wrapped-style recap Reel (1080×1920, 30–45 s). Use when someone asks for a "workout wrapped", "fitness wrapped", "gym wrapped", or a year-in-review video of their workouts.
---

# Workout Wrapped

Workout records → metrics → copy → video. The design (fonts, sizes, colors, backgrounds, scene lengths) is fixed in the engine; only the data and the copy change per person. Talk to the user in English, short and friendly.

Every script runs in English mode: `analyze.py` always gets `--lang en --units <km|mi>`.

## Flow (in order; one batch of questions per step)

### 1. Ask for the data source and units
The first message is exactly one sentence, "Let's make your Workout Wrapped.", followed right away by the question card below. Don't say you're reading a guide, memory or skill files.

Ask both questions in one card (with the multiple-choice tool if there is one), using this wording as is.

"Where do you track your workouts?"

| Option | Description |
|---|---|
| Garmin | Claude can collect it for you, or you can upload a file. |
| Strava | Claude can collect it for you, or you can upload a file. |
| Apple Health | You'll export your workouts from the Health app on your iPhone. |
| Samsung Health | You'll export your workouts from the Samsung Health app. |

"Miles or kilometers?"

| Option | Description |
|---|---|
| Miles | Distances in mi, elevation in ft |
| Kilometers | Distances in km, elevation in m |

- Garmin or Strava: before opening Chrome, always ask once more (with the multiple-choice tool if there is one). Ask whatever the Chrome connection state is; the user's choice comes first.
  - Question: "Want Claude to collect your workouts, or would you rather upload a file?"
  - Options (wording as is; [Service] is Garmin or Strava):

    | Option | Description |
    |---|---|
    | Collect it for me | Claude pulls your [Service] workouts in Chrome |
    | I'll upload a file | Export a file from [Service] and drop it into this chat |

  - "Collect it for me": if the Claude in Chrome tools are in this session, collect right away with `references/collect.md` A. If not, send B's "Chrome not connected" message as is, then that service's upload guide. If the user installs the extension and says "try again", go back to A.
  - "I'll upload a file": send that service's guide from `references/collect.md` B as is, with no extra question.
  - If the user says they'd rather upload during collection, stop and send the B guide.
- Apple Health or Samsung Health: send that guide from `references/collect.md` B right away, as is, with no extra question.

### 2. Collect and clean
Follow `references/collect.md`.
- Collection (Garmin, Strava, when chosen): run `scripts/collect_*.js` with Claude in Chrome in the tab the user signed in to (read only).
- Upload (Apple, Samsung, or Garmin/Strava with "I'll upload a file"): clean the export file the user sent.
- Result: `python3 scripts/normalize.py ... -o activities.csv` → check `activities.csv.report.json` (missing period, odd records, unknown sports). Retry at most twice, then give options.

### 3. Metrics
`python3 scripts/analyze.py activities.csv -o metrics.json --lang en --units mi` (or `--units km`)
- Growth compares the best effort in the first quarter of the period with the best in the last quarter, so easy days don't skew it. If nothing improved, the growth part is skipped.
- Extra story candidates only appear when the data supports them.
- The top list only includes sports done 3+ times. If none qualifies, it shows the single sport with the most time (with one sport, the rank number and "Ranked by total time" disappear).
- If `warnings` has `few_records` (under 5 records), say so before rendering: "You've only got N workouts logged, so the video will be short and simple. Still want it?"
- If analyze stops with `NO_ROWS`, don't make a video. Ask the user to check the period or the data source.

### 4. Share the numbers + ask for photos (user check)
Show the numbers in scene order: period and source, workout days and sessions, growth (which efforts were compared, with dates), total time, total distance (with the Manhattan laps), and time, sessions and distance for each top sport. Fix anything that's wrong.
Then:
- Show the extra story candidates and let them pick up to 2. Picked scenes go after the fixed story, between the top list and "Goodbye", in the order picked. Say how long the video will be with them.
- "Your top workouts this year: 1. ○○, 2. ○○, 3. ○○. Send one photo per sport and I'll put it in the video (optional). It gets cropped square, so photos with you in the middle work best."

### 5. Copy
Write `copy.json` with the rules in `references/copy.md`. Numbers come from metrics.json only.

### 6. Make the video
```
bash scripts/setup_engine.sh ./ww-work          # once: copy the engine, npm install, download backgrounds, find a browser
python3 scripts/build_wrapped.py metrics.json copy.json -o wrapped.json --photos-dir <photo folder> --public ./ww-work/engine/public
bash scripts/render.sh ./ww-work/engine wrapped.json --still 1 check.png <BROWSER>   # check one frame first
bash scripts/render.sh ./ww-work/engine wrapped.json Workout_Wrapped_<year>.mp4 <BROWSER>
```
- Rendering takes 5–10 minutes. Tell the user before starting.
- The engine in the skill folder is the original. Always work on a copy (setup_engine.sh makes it).
- If setup prints `BG_DOWNLOAD_FAILED` or `BROWSER_ENSURE_FAILED`, say plainly that rendering won't work in this environment, and hand over wrapped.json and the metrics summary.

### 7. Deliver
Send the video and close in a line or two: music goes in from Instagram's editor (try Mac Miller – Dang! or Jungle – Back On 74).

## Ground rules
- Sign-ins, passwords and verification codes are entered by the user. Claude only reads records.
- Workout records stay in this conversation and are sent nowhere else.
- The copy never pokes fun at small numbers or compares the user with anyone else.

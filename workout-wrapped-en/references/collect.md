# Collecting the data

Use the first question and options from SKILL.md step 1 as written.

## A. Garmin and Strava: collect in the browser

Only when the user picked "Collect it for me" and the Claude in Chrome tools are in this session. Otherwise go to B's "Chrome not connected" message.

1. Open a new tab and go to:
   - Garmin: `https://connect.garmin.com/modern/activities`
   - Strava: `https://www.strava.com/dashboard`
2. If it's a sign-in page, stop and ask the user to sign in themselves. Never ask for or type a password or verification code.
   - If Chrome asks to allow access to the site, say "Click Allow in Chrome and I'll keep going." and wait.
3. In the signed-in tab, run the contents of `scripts/collect_garmin.js` or `scripts/collect_strava.js` as is.
   - `OK source=... rows=N first=... last=... chunks=K` → continue.
   - `ERROR not_logged_in` → back to step 2.
   - Any other `ERROR` twice → go to B (the site has probably changed).
4. Fetch `window.__WW.chunk(0)` through `chunk(K-1)` in one browser_batch. Each reply is about 900 characters.
5. Join the chunks in order, with nothing between them, and save as `packed.txt`.
6. `python3 scripts/normalize.py packed packed.txt --source garmin|strava -o activities.csv`
7. Close the tab. The scripts only read; they never change account settings or records.

The collected data is metric whatever the account's units; the video always shows miles (`--units mi` in analyze.py).

Time: every source uses elapsed time. Strava's moving time drops swim rests and comes out much lower than Garmin's.

## B. File upload (Apple, Samsung, or Garmin/Strava by choice or without Chrome)

| Source | File from the user | Mode |
|---|---|---|
| Garmin | Activities → All Activities → "Export CSV" (top right) | `garmin_csv` (several files OK, duplicates removed) |
| Strava | `activities.csv` from the account archive zip | `strava_export` |
| Apple Health | Health app → profile picture → "Export All Health Data" → `export.zip` | `apple` (zip as is) |
| Samsung Health | Samsung Health → ⋮ → Settings → "Download personal data" → `com.samsung.shealth.exercise.….csv` in `Download/Samsung Health` | `samsung` |

- Garmin CSV follows the account's unit setting. Assume statute units (miles) and add `--imperial` to normalize.py, unless the header or the numbers clearly look metric (a 10K run showing as 10.0). Then sanity-check one familiar workout with them ("Your run on Mar 3 shows as 3.1 mi. Right?"). If it's off, run again without `--imperial`.
- Apple and Samsung have no web view, so there's no browser collection. The user makes the file on their phone and uploads it from the Claude app or a computer. Menu names can differ a little by app version.
- An Apple export can't be limited to a period, so it holds years of data. A big zip may fail to upload. If it does, ask whether their workouts also sync to Strava, and if so offer to use Strava.
- Samsung stores sports as number codes. Unknown codes stay as `samsung_<code>` and show up in the report's `unknown_sports`. If one makes the top list, ask with the date: "What was the 1-hour workout on Mar 3?" Put the answer in with `--rename "samsung_<code>=Yoga"` and clean again.

Apple Health guide (send right away when Apple is picked, as is):

> Apple Health has no web version, so you'll make the file on your iPhone. Three steps:
>
> 1. In the Health app, tap your profile picture (top right).
> 2. Scroll down and tap "Export All Health Data". It can take a few minutes.
> 3. Send the `export.zip` here as is (don't unzip it). You can upload it straight from the Claude app on your phone, or move it to a computer first.
>
> Good to know:
>
> * The export can't be limited to a date range, so it includes years of data. If the file is very large, the upload may fail.
> * Menu names can vary slightly by iOS version.
>
> Once it's here, I'll clean up your workouts and show you the numbers before making anything.

Samsung Health guide (send right away when Samsung is picked, as is):

> Samsung Health has no web version, so you'll export your data on your phone and upload the file.
>
> **How to upload**
>
> 1. On your phone: Samsung Health → ⋮ (top right) → Settings → "Download personal data"
> 2. When it's done, open My Files → Download → Samsung Health.
> 3. Send the CSV file that starts with `com.samsung.shealth.exercise.` here. You can upload it straight from the Claude app on your phone.
>
> Menu names can vary slightly by app version.
> Once it's here, I'll clean it up and show you the numbers for your video first.

Send neither guide with an opener like "Got it", a beta label, or a suggestion to switch to Garmin or Strava.

Chrome not connected (the user picked "Collect it for me" for Garmin or Strava, but there are no Claude in Chrome tools. Send as is, then that service's upload guide right after):

> Collecting automatically needs Claude in Chrome, and it isn't connected right now.
> - **To have Claude collect it:** install [Claude in Chrome](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn), sign in, and say "try again". (Paid plans, Chrome only)
> - **To upload a file instead:** follow the steps below.

Garmin guide (when the user picks "I'll upload a file", or right after the Chrome message. Send as is):

> Export your Garmin workouts as a file and send it here. It's easiest on a computer.
>
> 1. Sign in to Garmin Connect (connect.garmin.com) in a browser → **Activities → All Activities**
> 2. **Keep scrolling down** until you see workouts from a year ago. Only the workouts loaded on screen go into the file.
> 3. Click **Export CSV** (top right) and send the file here.

Strava guide (when the user picks "I'll upload a file", or right after the Chrome message. Send as is):

> Download your Strava archive and send one file from it.
>
> 1. Sign in to Strava in a browser → profile picture (top right) → **Settings → My Account → Download or Delete Your Account → Get Started → Request Your Archive**
> 2. Strava emails you a link when it's ready. It can take a few hours.
> 3. Unzip it and send just **activities.csv** here.
>
> You can leave this chat open while you wait. Send the file whenever it arrives and I'll pick up from there.

## C. Checking the result (A and B)

Read `activities.csv.report.json`.

- `coverage_ok` false: the start of the period is missing.
  - First time: "Your records start on `first`, so the first `missing_from_start_days` days are missing. Scroll the activity list back to that period and export again."
  - Second time: give options: (1) make it with this period (the copy says "N months" instead of "a year"), (2) collect in Chrome, (3) try once more.
  - Pass a re-exported CSV to `garmin_csv` together with the earlier files. Never throw away data you already have.
  - Strava may have nothing from before the account was linked. Then skip the first message and give the options right away.
- `flagged_examples`: records like a watch left running. Say in one line that they're left out of the totals, and include them if the user asks.
- `unknown_sports`: sports not seen before. Only if one makes the top 3 by time, ask "Keep it separate, or count it as Other?"

Ask everything at once. After that, continue on your own up to step 4 (sharing the numbers).

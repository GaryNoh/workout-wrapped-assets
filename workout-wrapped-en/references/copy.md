# Writing the copy (copy.json)

Claude reads metrics.json and writes copy.json. Numbers come from metrics.json only. Never make one up.

## Form
- Reread metrics.json before writing. Every number, month and place in the copy must match it (build_wrapped.py checks the digits and warns).
- Voice: the Spotify Wrapped kind. Warm, a little cheeky, like a friend reading your stats over your shoulder. Write it the way a native speaker would say it, never as a translation.
- About 30 characters per line at most (build warns past 30).
- Three beats: deadpan → credit → over-the-top reaction. The last line is the reaction or a nudge toward next year.
- Make big numbers feel real with everyday comparisons (movies, flights, a workday), and say "about" or "roughly" when the comparison is rough.
- Don't name seasons. Half the world has summer in January.

## Scene by scene
| Key | Big number (example) | Small number (example) |
|---|---|---|
| days_quips | Nice. / Pretty consistent. / Wait, seriously? | Every start counts. / About once a week. / Double it in 2027? |
| minutes_quips | That's it? / Oh, okay. / Do you… have a day job? | 1,800 minutes. / That's 15 movies. / Spent sweating instead. |
| distance_quips | Picture Manhattan. / Now loop around it. / Do that 12.5 times. | Picture Manhattan. / Start walking the edge. / You made it 40% around. |

- distance_quips always build to `metrics.manhattan_laps`: [set up Manhattan / the move / the number of laps]. The note under the number already says "About N laps around Manhattan", so the third line lands the joke rather than repeating the note word for word.
  - Under one lap, use the share of a lap (0.4 → "40% around"). Never "only".
- "Big" and "small" have no fixed cutoff. If "That's it?" would sound like a dig for this person's number, use the small-number tone.

## Don't
- Judge a small number: "only", "not much", "a bit low"
- Compare with other people or averages: "top 1%"
- Report-speak: "You completed 205 workout days."
- Bare numbers with no comparison
- Point out a missed goal: "Not quite around Manhattan yet"

## Growth and extra stories
- The growth quips from metrics (You got faster / You went further / You climbed higher) can stay. To change them, use growth_quips.
- Only the extra candidates the user picked go into candidates (2 at most).
  - counter scenes (streak, elevation): an array of 2 lines
  - stamp scenes (best_month, longest, new_sport): 1 line
  - question scenes (time_of_day): true (uses the lines and sub from metrics as is)

## Example
```json
{"days_quips": ["Nice.", "Pretty consistent.", "Wait, seriously?"],
 "minutes_quips": ["That's it?", "Oh, okay.", "Do you… have a day job?"],
 "distance_quips": ["Picture Manhattan.", "Now loop around it.", "Do that 12.5 times."],
 "candidates": {"streak": ["No days off.", "That's a habit now."], "best_month": "May was your month."},
 "photos": {"run": "run.jpg"}}
```

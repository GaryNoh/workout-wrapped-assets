// Run in the user's own logged-in connect.garmin.com tab (Claude in Chrome javascript tool).
// Read-only: it calls the activity-list endpoint the Garmin Connect web app itself uses and changes nothing.
// Step 1: paste this whole file and run it -> returns a summary line.
// Step 2: run `window.__WW.chunk(0)`, `chunk(1)`, ... until it returns "END"; append each result to a file.
(() => {
  const DAYS = 365;
  const cutoffMs = Date.now() - DAYS * 86400 * 1000;

  // Compact transport: the javascript tool shows ~1,000 characters per call, so rows are packed small.
  // Row = localEpoch36,sportIndex,elapsed36,moving36,distanceM36,elevM36,race ; rows joined by ";"
  // The first chunk starts with "#" + sport names joined by "|" + "\n".
  const pack = (rows) => {
    const sports = [...new Set(rows.map((r) => r[1]))];
    const b = (n) => Math.max(0, Math.round(n)).toString(36);
    const body = rows.map((r) => [b(r[0]), sports.indexOf(r[1]), b(r[2]), b(r[3]), b(r[4]), b(r[5]), r[6]].join(",")).join(";");
    const s = "#" + sports.join("|") + "\n" + body;
    const out = [];
    for (let i = 0; i < s.length; i += 900) out.push(s.slice(i, i + 900));
    return out;
  };
  const W = (window.__WW = { rows: [], chunks: [] });
  W.run = async () => {
    const tok = document.querySelector('meta[name="csrf-token"]')?.content;
    if (!tok) return "ERROR not_logged_in (no csrf token; ask the user to sign in to Garmin Connect, then rerun)";
    const rows = [];
    const LIMIT = 100;
    for (let start = 0; start < 20000; start += LIMIT) {
      const r = await fetch(`/gc-api/activitylist-service/activities/search/activities?start=${start}&limit=${LIMIT}`, {
        headers: { "connect-csrf-token": tok, Accept: "application/json" },
      });
      if (!r.ok) return `ERROR status ${r.status} at start ${start}`;
      const m = await r.json();
      let older = false;
      for (const a of m) {
        const t = a.startTimeLocal; // "YYYY-MM-DD HH:MM:SS", device local time
        if (Date.parse(t.replace(" ", "T")) < cutoffMs) { older = true; continue; }
        // [local start, sport typeKey, elapsed s, moving s, distance m, elevation m, race flag]
        rows.push([Date.parse(t.replace(" ", "T") + "Z") / 1000, a.activityType?.typeKey ?? "unknown", Math.round(a.duration || 0), Math.round(a.movingDuration || a.duration || 0),
          Math.round(a.distance || 0), Math.round(a.elevationGain || 0), a.eventType?.typeKey === "race" ? 1 : 0]);
      }
      if (m.length < LIMIT || older) break;
    }
    W.rows = rows;
    W.chunks = pack(rows);
    const ds = rows.map((r) => r[0]);
    const d = (x) => new Date(x * 1000).toISOString().slice(0, 10);
    return `OK source=garmin rows=${rows.length} first=${ds.length ? d(Math.min(...ds)) : "-"} last=${ds.length ? d(Math.max(...ds)) : "-"} chunks=${W.chunks.length}`;
  };
  W.chunk = (i) => (i < W.chunks.length ? W.chunks[i] : "END");
  return W.run();
})();

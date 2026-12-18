// Run in the user's own logged-in strava.com tab (Claude in Chrome javascript tool).
// Read-only: it calls the same list endpoint the "My Activities" page uses and changes nothing.
// Step 1: paste this whole file and run it -> returns a summary line.
// Step 2: run `window.__WW.chunk(0)`, `chunk(1)`, ... until it returns "END"; append each result to a file.
(() => {
  const DAYS = 365;
  const cutoff = Date.now() / 1000 - DAYS * 86400;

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
    const rows = [];
    let total = 0;
    for (let p = 1; p < 200; p++) {
      const r = await fetch(`/athlete/training_activities?page=${p}&per_page=20`, {
        headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
      });
      if (!r.ok) return `ERROR status ${r.status} on page ${p}`;
      const j = await r.json();
      total = j.total;
      const m = j.models || [];
      for (const a of m) {
        // [local start epoch s, sport, elapsed s, moving s, distance m, elevation m, race flag]
        rows.push([a.start_date_local_raw, a.sport_type, a.elapsed_time_raw, a.moving_time_raw, Math.round(a.distance_raw || 0),
          Math.round(a.elevation_gain_raw || 0), a.workout_type === 1 || a.workout_type === 11 ? 1 : 0]);
      }
      const oldest = m.length ? Math.min(...m.map((a) => a.start_date_local_raw)) : 0;
      if (!m.length || rows.length >= total || oldest < cutoff) break;
    }
    W.rows = rows.filter((r) => r[0] >= cutoff);
    W.chunks = pack(W.rows);
    const ds = W.rows.map((r) => r[0]);
    const d = (x) => new Date(x * 1000).toISOString().slice(0, 10);
    return `OK source=strava rows=${W.rows.length} of_total=${total} first=${ds.length ? d(Math.min(...ds)) : "-"} last=${ds.length ? d(Math.max(...ds)) : "-"} chunks=${W.chunks.length}`;
  };
  W.chunk = (i) => (i < W.chunks.length ? W.chunks[i] : "END");
  return W.run();
})();

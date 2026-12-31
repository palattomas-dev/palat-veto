"""Pull finished CS2 matches and per-match player lineups from the bo3.gg API into data/ (run by GitHub Actions).

data/matches.jsonl  one match per line:
  [id, start_date, team1_id, team2_id, winner_id, bo_type, tier, team1_name, team2_name, team1_rank, team2_rank,
   games[[map, winner_clan_name, winner_score, loser_score, begin_at, loser_clan_name]], slug]
  (rows stored before the loser name was added are refetched once in full)
data/lineups.jsonl  one match per line: [match_id, [[player_id, nickname, side(1|2|0), rating, kills, deaths, adr], ...]]
  (empty list = bo3.gg has no player stats for that match)
data/fetch_log.txt  appended run log (Actions logs are not readable from the session).

Plain JSON lines sorted by id so git stores daily changes as small deltas. The bo3.gg API is unofficial;
requests are paced and capped per run.
"""
import json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

API = "https://api.bo3.gg/api/v1"
MATCHES, LINEUPS, LOG = "data/matches.jsonl", "data/lineups.jsonl", "data/fetch_log.txt"
START_DAYS = 400              # first run: this many days back
LINEUP_CAP = int(os.environ.get("LINEUP_CAP", "1800"))   # player-stat requests per run
LINEUP_DAYS = 365
logs = []

def log(msg):
    line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {msg}"
    print(line, flush=True); logs.append(line)

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "palat-veto data job (personal analytics)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (404,): return None
            log(f"HTTP {e.code} try {i+1}: {url[:140]}")
            if e.code in (401, 403): raise
        except Exception as e:
            log(f"error try {i+1}: {e!r}")
        time.sleep(4 * (i + 1))
    raise RuntimeError("giving up: " + url[:140])

def load(path):
    out = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    r = json.loads(line); out[r[0]] = r
    return out

def save(path, store):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for k in sorted(store):
            f.write(json.dumps(store[k], separators=(",", ":"), ensure_ascii=False) + "\n")
    os.replace(tmp, path)

def compact(m):
    t1, t2 = m.get("team1") or {}, m.get("team2") or {}
    games = [[g.get("map_name"), g.get("winner_clan_name"), g.get("winner_clan_score"), g.get("loser_clan_score"), g.get("begin_at"), g.get("loser_clan_name")]
             for g in (m.get("games") or []) if g.get("winner_clan_score") is not None]
    return [m["id"], m.get("start_date"), m.get("team1_id"), m.get("team2_id"), m.get("winner_team_id"), m.get("bo_type"), m.get("tier"),
            t1.get("name"), t2.get("name"), t1.get("rank"), t2.get("rank"), games, m.get("slug")]

def full_run_since(days):
    """True when the log has a complete download of the whole window from the last days."""
    if not os.path.exists(LOG): return False
    now = datetime.now(timezone.utc)
    for line in open(LOG, encoding="utf-8"):
        m = re.match(r"(\S+) matches: since (\d{4}-\d\d-\d\d), pages \d+, added \d+, total \d+$", line.strip())
        if not m: continue
        at = datetime.fromisoformat(m.group(1))
        if now - at < timedelta(days=days) and at - datetime.fromisoformat(m.group(2) + "T00:00:00+00:00") > timedelta(days=START_DAYS - 30): return True
    return False

def fetch_matches(store):
    window = (datetime.now(timezone.utc) - timedelta(days=START_DAYS)).strftime("%Y-%m-%d")
    # rows older than the window cannot be downloaded again, so they must not ask for a full run every time
    old_format = any(len(g) < 6 for r in store.values() if (r[1] or "")[:10] > window for g in (r[11] or []))
    if store and not old_format and full_run_since(7):
        last = max(r[1] for r in store.values() if r[1])
        since = (datetime.fromisoformat(last[:10]) - timedelta(days=3)).strftime("%Y-%m-%d")
    else:
        since = window       # first run, old rows, or the weekly check for matches that bo3.gg added later
    off, pages, added, reached = 0, 0, 0, False
    while pages < 400:
        url = (f"{API}/matches?page%5Blimit%5D=100&page%5Boffset%5D={off}&sort=-start_date"
               f"&filter%5Bmatches.status%5D%5Bin%5D=finished&filter%5Bmatches.discipline_id%5D%5Beq%5D=1&with=games,teams")
        j = get(url) or {}; pages += 1
        res = j.get("results") or []
        if not res: break
        for m in res:
            if not m.get("start_date"): continue
            if m["id"] not in store: added += 1
            store[m["id"]] = compact(m)
        # only the date ends the download: bo3.gg sometimes sends a page with fewer than 100 matches in the middle
        if (res[-1].get("start_date") or "")[:10] < since: reached = True; break
        off += 100; time.sleep(0.4)
    log(f"matches: since {since}, pages {pages}, added {added}, total {len(store)}" + ("" if reached else ", INCOMPLETE"))
    if not reached: raise RuntimeError(f"the match list ended before {since}")

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def side_of(clan, n1, n2):
    c, a, b = norm(clan), norm(n1), norm(n2)
    if not c: return 0
    s1 = c == a or (a and (a in c or c in a)); s2 = c == b or (b and (b in c or c in b))
    return 1 if s1 and not s2 else (2 if s2 and not s1 else 0)

def fetch_lineups(matches, lineups):
    cut = (datetime.now(timezone.utc) - timedelta(days=LINEUP_DAYS)).isoformat()
    recent = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    todo = [r for r in matches.values() if r[1] and r[1] >= cut and len(r) > 12 and r[12]
            and (r[0] not in lineups or (not lineups[r[0]][1] and r[1] >= recent))]
    todo.sort(key=lambda r: r[1], reverse=True)
    done = empty = 0
    for r in todo[:LINEUP_CAP]:
        j = get(f"{API}/matches/{r[12]}/players_stats")
        rows = j if isinstance(j, list) else ((j or {}).get("results") or [])
        players = []
        for p in rows:
            sp = p.get("steam_profile") or {}
            pid = sp.get("player_id") or (sp.get("player") or {}).get("id") or sp.get("id")
            players.append([pid, sp.get("nickname"), side_of(p.get("clan_name"), r[7], r[8]), p.get("player_rating"), p.get("kills"), p.get("death"), p.get("adr")])
        lineups[r[0]] = [r[0], players]
        done += 1; empty += 0 if players else 1
        time.sleep(0.25)
    log(f"lineups: fetched {done} (empty {empty}), still missing {max(0, len(todo) - done)}, stored {len(lineups)}")

def main():
    os.makedirs("data", exist_ok=True)
    matches = load(MATCHES); lineups = load(LINEUPS)
    try:
        fetch_matches(matches)
    finally:
        save(MATCHES, matches)
    try:
        fetch_lineups(matches, lineups)
    finally:
        save(LINEUPS, lineups)

if __name__ == "__main__":
    code = 0
    try:
        main()
    except Exception as e:
        log(f"FAILED: {e!r}"); code = 1        # the workflow still commits what was saved and then ends red
    finally:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n".join(logs) + "\n")
    sys.exit(code)

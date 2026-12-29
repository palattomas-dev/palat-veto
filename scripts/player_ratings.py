"""Player ratings from data/matches.jsonl and data/lineups.jsonl -> data/player_ratings.json (read by the app for small teams).

Every player carries an own rating (logits, start 0). After a match it moves by the result against the expectation from the mean of
the two fives, and by the player's share of the team's ADR. Used only when a team has fewer than 15 rated maps; for established
teams it added nothing. Backtest 29.12.2026: 878 BO3 with such a team and 3+ known players on both sides, second half as the test:
log loss 0.642 (team rating) -> 0.602 (team + players).
Usage: python scripts/player_ratings.py
"""
import collections, json, math, re
from datetime import datetime, timedelta, timezone

STEP, ADR_W, NEW_MAPS, MIN_MAPS, KEEP_DAYS = 0.2, 0.4, 15, 6, 200

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def won_first(m, g, n):
    """1 = team 1 won the map, 0 = team 2, None = unknown (the same rule as in the app)."""
    n1, n2 = norm(m[7]), norm(m[8]); w, l = norm(g[1]), norm(g[5] if len(g) > 5 else "")
    hit = lambda x, t: bool(x and t and (x in t or t in x))
    w1, w2, l1, l2 = hit(w, n1), hit(w, n2), hit(l, n1), hit(l, n2)
    if (w1 and not w2) or (l2 and not l1 and not w2): return 1
    if (w2 and not w1) or (l1 and not l2 and not w1): return 0
    if n == math.ceil((m[5] or 1) / 2): return 1 if m[4] == m[2] else 0
    return None

def build(matches, lineups):
    R, n, seen, nick, last = collections.defaultdict(float), collections.Counter(), {}, {}, {}
    ms = sorted((m for m in matches if m[2] and m[3] and m[4] in (m[2], m[3])), key=lambda m: m[1])
    for m in ms:
        q = lineups.get(m[0])
        if not q or len(q) != 10: continue
        games = [g for g in (m[11] or []) if g and g[0]]
        ys = [y for y in (won_first(m, g, len(games)) for g in games) if y is not None]
        s1, s2 = [x for x in q if x[2] == 1], [x for x in q if x[2] == 2]
        if not ys or len(s1) != 5 or len(s2) != 5: continue
        ids = lambda s: {x[0] for x in s}
        pa, pb = last.get(m[2], set()), last.get(m[3], set())
        # which five belongs to which team: by the players of the last match, else by kills against the winner
        sc = len(ids(s1) & pa) + len(ids(s2) & pb) - len(ids(s2) & pa) - len(ids(s1) & pb)
        if sc == 0: sc = 1 if (sum(x[4] - x[5] for x in s1) > sum(x[4] - x[5] for x in s2)) == (m[4] == m[2]) else -1
        A, B = (s1, s2) if sc > 0 else (s2, s1)
        k = len(ys); d = sum(ys) - k / (1 + math.exp(-(sum(R[x[0]] for x in A) - sum(R[x[0]] for x in B)) / 5))
        for s, sign in ((A, 1), (B, -1)):
            avg = sum(x[6] or 0 for x in s) / 5 or 1
            for x in s:
                R[x[0]] += STEP * (2 if n[x[0]] < NEW_MAPS else 1) * (sign * d + ADR_W * ((x[6] or avg) / avg - 1) * k)
                n[x[0]] += k; seen[x[0]] = m[1]; nick[x[0]] = x[1]
        last[m[2]], last[m[3]] = ids(A), ids(B)
    return R, n, seen, nick

def main():
    load = lambda f: [json.loads(l) for l in open(f, encoding="utf-8")]
    R, n, seen, nick = build(load("data/matches.jsonl"), {r[0]: r[1] for r in load("data/lineups.jsonl")})
    cut = (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat()
    p = {str(i): [nick[i], round(R[i], 3), n[i]] for i in sorted(n, key=str) if n[i] >= MIN_MAPS and seen[i] >= cut and i}
    json.dump({"date": max(seen.values())[:10] if seen else None, "min": MIN_MAPS, "p": p}, open("data/player_ratings.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("players:", len(p))

if __name__ == "__main__":
    main()

"""Build vrs.json (latest Valve Regional Standings, global) for the app.

Source: github.com/ValveSoftware/counter-strike_regional_standings, live/<year>/standings_global_YYYY_MM_DD.md
Usage: python scripts/build_vrs.py [path-to-local-clone]   (without a path it downloads the newest file over HTTPS)
"""
import json, re, sys, urllib.request
from datetime import date

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def parse(md):
    teams = {}
    for line in md.splitlines():
        m = re.match(r"\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|", line)
        if m:
            k = norm(m.group(3))
            if k and k not in teams:
                teams[k] = {"name": m.group(3), "rank": int(m.group(1)), "points": int(m.group(2)), "roster": [x.strip() for x in m.group(4).split(",") if x.strip()]}
    return teams

def newest_local(root):
    import glob, os
    files = sorted(glob.glob(os.path.join(root, "live", "*", "standings_global_*.md")))
    return files[-1], open(files[-1], encoding="utf-8").read()

def newest_remote():
    y = date.today().year
    for yr in (y, y - 1):
        api = f"https://api.github.com/repos/ValveSoftware/counter-strike_regional_standings/contents/live/{yr}"
        try:
            with urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": "palat-veto"}), timeout=30) as r:
                items = json.loads(r.read().decode())
        except Exception:
            continue
        g = sorted(i["name"] for i in items if i["name"].startswith("standings_global_"))
        if g:
            url = f"https://raw.githubusercontent.com/ValveSoftware/counter-strike_regional_standings/main/live/{yr}/{g[-1]}"
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "palat-veto"}), timeout=30) as r:
                return g[-1], r.read().decode("utf-8")
    raise RuntimeError("no standings found")

if __name__ == "__main__":
    name, md = newest_local(sys.argv[1]) if len(sys.argv) > 1 else newest_remote()
    d = re.search(r"(\d{4})_(\d{2})_(\d{2})", name).groups()
    out = {"source": "Valve Regional Standings (global)", "date": "-".join(d), "teams": parse(md)}
    old = None
    try: old = json.load(open("vrs.json"))
    except Exception: pass
    if not old or old.get("date") != out["date"]:
        json.dump(out, open("vrs.json", "w"), ensure_ascii=False, separators=(",", ":"))
        print("vrs.json updated", out["date"], len(out["teams"]))
    else:
        print("vrs.json unchanged", out["date"])

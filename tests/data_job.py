"""The data job (scripts/fetch_bo3.py) with a faked bo3.gg: which days it downloads, short pages, failures."""
import importlib.util, json, os, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('fetch_bo3', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'fetch_bo3.py'))
F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
bad = []
def ok(name, cond, info=''):
    print('ok ' if cond else 'BAD', name, info)
    if not cond: bad.append(name)
os.chdir(tempfile.mkdtemp()); os.makedirs('data'); F.time.sleep = lambda s: None
now = datetime.now(timezone.utc); day = lambda n: (now - timedelta(days=n)).isoformat()
# 420 days, 5 matches a day; the third page is short, as bo3.gg sometimes sends it
feed = [{'id': 10000 - i, 'start_date': day(i / 5), 'team1_id': 1, 'team2_id': 2, 'winner_team_id': 1, 'bo_type': 3, 'tier': 'b', 'team1': {'name': 'A'}, 'team2': {'name': 'B'},
         'games': [{'map_name': 'de_nuke', 'winner_clan_name': 'A', 'winner_clan_score': 13, 'loser_clan_score': 5, 'begin_at': day(i / 5), 'loser_clan_name': 'B'}], 'slug': f's{i}'} for i in range(2100)]
def get(url, tries=4):
    off = int(url.split('offset%5D=')[1].split('&')[0]); page = feed[off:off + 100]
    return {'results': page[:-1] if off == 200 else page}
F.get = get
run = lambda st: (F.logs.clear(), F.fetch_matches(st), F.logs[-1])[2]
flush = lambda: open(F.LOG, 'a', encoding='utf-8').write('\n'.join(F.logs) + '\n')
st = {}; line = run(st); ok('first run downloads the whole window, over a short page', 1990 <= len(st) <= 2100, line[26:]); flush()
line = run(st); ok('the next run takes only the last days', 'pages 1,' in line, line[26:]); flush()
old = F.compact(feed[0]); old[0], old[1], old[11] = 5, day(415), [['de_nuke', 'A', 13, 5, day(415)]]; st[5] = old
line = run(st); ok('an old row outside the window does not force a full run', 'pages 1,' in line, line[26:])
bad_row = F.compact(feed[0]); bad_row[0], bad_row[1], bad_row[11] = 6, day(100), [['de_nuke', 'A', 13, 5, day(100)]]; st[6] = bad_row
line = run(st); ok('an old row inside the window does', 'pages 2' in line or 'pages 1' in line and 'pages 1,' not in line, line[26:]); del st[6]
txt = open(F.LOG, encoding='utf-8').read(); open(F.LOG, 'w', encoding='utf-8').write(txt.replace(now.strftime('%Y-%m-%dT'), (now - timedelta(days=8)).strftime('%Y-%m-%dT')))
line = run(st); ok('a full run comes again after a week', 'pages 1,' not in line, line[26:])
keep = feed[:]; del feed[900:]
F.logs.clear()
try: F.fetch_matches({}); ok('a list that ends too early is an error', False)
except RuntimeError as e: ok('a list that ends too early is an error', 'INCOMPLETE' in F.logs[-1], str(e))
feed[:] = keep
# as a program: exit code 1 after a failure, the log is written
import subprocess
src = open(spec.origin, encoding='utf-8').read().replace('https://api.bo3.gg/api/v1', 'http://127.0.0.1:9/').replace('time.sleep(4 * (i + 1))', 'pass')
open('job.py', 'w', encoding='utf-8').write(src); os.remove(F.LOG)
r = subprocess.run([sys.executable, 'job.py'], capture_output=True, text=True, env={**os.environ, 'NO_PROXY': '*', 'no_proxy': '*'})
ok('a failed run ends with exit code 1 and writes the log', r.returncode == 1 and 'FAILED' in open(F.LOG, encoding='utf-8').read())
print(bad)
sys.exit(1 if bad else 0)

# Match database (bo3.gg): short pages, holes, retries. The feed is faked, 45 matches a day.
from playwright.sync_api import sync_playwright
import json, sys, datetime as d
from urllib.parse import urlparse, parse_qs
now = d.datetime.now(d.timezone.utc)
def row(i): return [i, (now - d.timedelta(minutes=32 * i)).strftime('%Y-%m-%dT%H:%M:%S.000+00:00'), 1, 2, 1, 3, 'c', 'Alfa', 'Beta', None, None, [['de_nuke', 'Alfa', 13, 5, None, 'Beta']]]
ALL = [row(i) for i in range(1, 18001)]
S = {'short': 0, 'fail': None, 'hole': False, 'end': None, 'req': 0}
def feed(off):
    src = [r for r in ALL if not (S['hole'] and 4000 < r[0] < 4400)]
    if S['end']: src = src[:S['end']]
    rows = src[off:off + 100]
    return rows[:-1] if off == S['short'] else rows
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = b.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def h(r):
        u = r.request.url
        if '/bo3/feed' in u:
            off = int(parse_qs(urlparse(u).query)['offset'][0]); S['req'] += 1
            if S['fail'] == off: S['fail'] = None; return r.fulfill(status=502, body='{}')
            return r.fulfill(status=200, content_type='application/json', body=json.dumps({'rows': feed(off)}))
        return r.continue_() if 'localhost' in u else r.abort()
    pg.route('**/*', h); pg.goto('http://localhost:8123/index.html'); pg.wait_for_timeout(1000)
    def run(force=False):
        S['req'] = 0
        x = pg.evaluate("async f=>{const h=await bo3Ensure({force:f});const db=await bo3DbOpen();return {...h,last:!!(await bo3DbMeta(db,'lastDate')),txt:bo3DbStatusText(await bo3GetRatings())}}", force)
        x['req'] = S['req']; return x
    def keep(cond): pg.evaluate("async c=>{const db=await bo3DbOpen();const f=new Function('i','return '+c);const a=await bo3DbAll(db);await bo3DbTx(db,'m','readwrite',s=>{a.forEach(m=>{if(!f(m[0]))s.delete(m[0])})})}", cond)
    def wipe(): pg.evaluate("async()=>{const db=await bo3DbOpen();await bo3DbTx(db,'m','readwrite',s=>s.clear());await bo3DbTx(db,'meta','readwrite',s=>s.clear())}")
    def forget(): pg.evaluate("async()=>{const db=await bo3DbOpen();await bo3DbTx(db,'meta','readwrite',s=>s.delete('rebuiltAt'))}")
    def check(name, x, ok):
        print(name, x['req'], x['n'], x['ok'], x['txt'])
        if not ok: errs.append(name)
    S['fail'] = 300
    x = run(); check('empty, short first page, one failed page', x, x['ok'] and x['req'] > 150)
    x = run(); check('healthy: only the newest pages', x, x['ok'] and x['req'] <= 3)
    keep('i<=300'); forget()
    x = run(); check('marked complete, most rows missing', x, x['ok'] and x['req'] > 150)
    keep('i<3000||i>3400')
    x = run(); check('hole within 24 h of a rebuild: reported, not repeated', x, not x['ok'] and x['req'] <= 3 and ('úplná' in x['txt'] or 'Incomplete' in x['txt']))
    x = run(True); check('same, forced by the button', x, x['ok'] and x['req'] > 150)
    keep('i<=4000||i>=4400'); forget(); S['hole'] = True
    x = run(); check('break in the feed itself: one rebuild', x, not x['ok'] and x['req'] > 150)
    x = run(); check('and no second one', x, not x['ok'] and x['req'] <= 3)
    S['hole'] = False; wipe(); S['end'] = 1000
    x = run(); check('feed ends too early: not marked complete', x, not x['ok'] and not x['last'])
    print(errs); b.close()
sys.exit(1 if errs else 0)

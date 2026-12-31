"""Second review (31.12.2026): swapped teams give the mirrored result, format after a scan, rematch the next day, exact 50 %, phone width."""
import random, sys
from playwright.sync_api import sync_playwright
random.seed(5); bad = []
def ok(name, cond, info=''):
    print('ok ' if cond else 'BAD', name, info if not cond else '')
    if not cond: bad.append(name)
M = ['Mirage', 'Dust2', 'Inferno', 'Nuke', 'Ancient', 'Anubis', 'Cache']
def blk(title, unit, a, b, A, B, k):
    o = ['Map stats', title, 'Win %Pick %Ban %', a, b]
    for m in M: o += [f'{A[m][k][0]}%', f'{A[m][k][1]} {unit}', m, f'{B[m][k][0]}%', f'{B[m][k][1]} {unit}']
    return '\n'.join(o)
def team(): return {m: {'w': (random.randint(20, 85), random.randint(3, 18)), 'p': (random.randint(0, 70), random.randint(4, 15)), 'b': (random.randint(0, 80), random.randint(4, 15))} for m in M}
def h2h(a, b, rows, flip):
    w = [sum(r[2] > r[3] for r in rows), sum(r[2] < r[3] for r in rows)]
    if flip: a, b = b, a; w = w[::-1]
    o = ['Head to head', a, str(w[0]), 'Wins', '0', 'Overtimes', str(w[1]), 'Wins', b]
    for d, mp, x, y in rows: o += [d, a, b, 'ESL Pro League', mp, f'{y if flip else x} - {x if flip else y} {d}']
    return '\n'.join(o)
def an(a, b, ra, rb, fa, fb, flip):
    A = [a, 'PROS / CONS', f'{a} is {"better" if ra < rb else "worse"} ranked (#{ra})', f'{a} has won {fa} out of the last 5 matches']
    B = [b, 'PROS / CONS', f'{b} is {"better" if rb < ra else "worse"} ranked (#{rb})', f'{b} has won {fb} out of the last 5 matches']
    return '\n'.join(['Analytics summary'] + (B + A if flip else A + B))
RUN = '''async I=>{clearAll();const g=(i,v)=>{const e=document.getElementById(i);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))};g('veto-win-data',I.w);g('veto-pick-data',I.p);g('veto-ban-data',I.b);g('h2h-raw-data',I.h);g('analytics-raw-data',I.a);g('odds-raw-data',I.o);runFullAnalysis();
  for(let k=0;k<30;k++){await new Promise(r=>setTimeout(r,50));const e=histGet()[0];if(e&&e.team1===I.t1){const s=e.snapshot,v=x=>x&&x.adjust||0;return {p:s.p1,adj:[v(e.h2hDominance),v(e.analyticsFormSuggest),v(e.rankingAdjust)],veto:e.prediction.steps.map(x=>x.action+x.map+x.team).join(),conf:Object.entries(e.mapConf).map(([m,c])=>[m,c.t1,c.t2]),pick:s.vetoScenarios.mapPick}}}return null}'''
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); cx = b.new_context(timezone_id='Europe/Prague'); pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    cx.route('**/*', lambda r: r.fulfill(status=200, json={'results': []}) if '/bo3/' in r.request.url else r.fulfill(status=200, json={'used': 1, 'limit': 250}) if '/odds/' in r.request.url else r.continue_() if 'localhost' in r.request.url else r.abort())
    pg.goto('http://localhost:8123/index.html'); pg.wait_for_timeout(700); pg.evaluate("localStorage.setItem('vp_bo3_auto','0')")
    # 1. everything pasted in the other order of the teams: the same match, mirrored
    names = [('Alfa', 'Beta'), ('The MongolZ', 'The Huns'), ('Natus Vincere', 'NAVI Junior'), ('Spirit', 'Falcons'), ('G2', '9z'), ('Ninjas in Pyjamas', 'NIP Impact')]; wrong = []
    for i in range(30):
        a, c = names[i % 6]; A, B = team(), team(); rows = sorted([(f'{random.randint(10, 28)}/12 26', random.choice(M), *random.choice([(13, random.randint(0, 11)), (random.randint(0, 11), 13)])) for _ in range(random.randint(0, 4))], reverse=True)
        ra, rb = random.sample(range(1, 120), 2); fa, fb = random.randint(0, 5), random.randint(0, 5); oa, ob = [round(1.1 + random.random() * 3, 2) for _ in 'ab']; hf, af = random.random() < .5, random.random() < .5
        def inp(x, y, X, Y, odds): return {'t1': x, 'w': blk('Match lineup core winrate, past 3 months, min. 3 maps played', 'maps', x, y, X, Y, 'w'), 'p': blk('Team pick % of possibilities to pick a map, past 3 months', 'possibilities', x, y, X, Y, 'p'),
            'b': blk('Team ban % of possibilities to ban a map, past 3 months', 'possibilities', x, y, X, Y, 'b'), 'h': h2h(a, c, rows, hf) if rows else '', 'a': an(a, c, ra, rb, fa, fb, af), 'o': odds}
        pg.evaluate('histWipe()'); r = pg.evaluate(RUN, inp(a, c, A, B, f'{oa} {ob}')); pg.evaluate('histWipe()'); q = pg.evaluate(RUN, inp(c, a, B, A, f'{ob} {oa}'))
        same = r and q and abs(r['p'] + q['p'] - 1) < 2e-5 and r['adj'] == [-x for x in q['adj']] and r['veto'] == q['veto'] and [[m, y, x] for m, x, y in q['conf']] == r['conf'] and all(abs(v - q['pick'].get(m, 0)) < .03 for m, v in r['pick'].items())
        sign = r and (not r['adj'][2] or (r['adj'][2] > 0) == (ra < rb)) and (not r['adj'][1] or (r['adj'][1] > 0) == (fa > fb))
        if not (same and sign): wrong.append((a, c, r and r['p'], q and 1 - q['p'], r and r['adj'], q and q['adj']))
    ok('30 matches in both orders of the teams', not wrong, wrong[:3])
    # 2. format after a scan of a BO1 match, and after Clear
    raw = '\n\n'.join([blk('Match lineup core winrate, past 3 months, min. 3 maps played', 'maps', 'Alfa', 'Beta', A, B, 'w'), blk('Team pick % of possibilities to pick a map, past 3 months', 'possibilities', 'Alfa', 'Beta', A, B, 'p'), blk('Team ban % of possibilities to ban a map, past 3 months', 'possibilities', 'Alfa', 'Beta', A, B, 'b')])
    r = pg.evaluate('''async raw=>{histWipe();const F=()=>document.querySelector('input[name=analyze-format]:checked').value,seen=()=>[...document.querySelectorAll('input[name=analyze-format]')].filter(x=>x.closest('label').offsetParent).map(x=>x.value).join();
      const s=await anaAnalyzeOne({id:'1',a:'Alfa',b:'Beta',t:new Date(Date.now()+864e5).toISOString(),bo:1,c:'',w:[1.8,2]},{ms:raw,T:['Alfa','Beta']});const e=histGet()[0];const a=[s.err||'ok',e.format,F(),seen()];clearAll();return [...a,F(),seen()]}''', raw)
    ok('a scanned BO1 is BO1 and visible, then BO3 again', r == ['ok', 'BO1', 'BO1', 'BO1,BO3', 'BO3', 'BO3'], r)
    # 3. rematch the next day
    r = pg.evaluate('''async()=>{const p=x=>String(x).padStart(2,'0'),loc=t=>{const d=new Date(t);return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`},now=Date.now(),H=3600e3;
      const e=(id,t,o)=>({id,team1:'DENDELE',team2:'M80',match:'x',format:'BO3',status:'PENDING',actual:null,prediction:{format:'BO3',map1:'Cache',map2:'Inferno',decider:'Nuke'},matchStart:loc(t),matchStartHasTime:true,mapConf:{},...o});
      const row=(id,t,win,mw)=>[id,new Date(t).toISOString(),1,2,win,3,'b','DENDELE','M80',null,null,[['de_ancient',mw||(win===1?'DENDELE':'M80'),16,13,new Date(t).toISOString(),'x'],['de_mirage',mw||(win===1?'DENDELE':'M80'),13,9,new Date(t+H).toISOString(),'x']]];
      const db=await bo3DbOpen(),put=(...R)=>bo3DbTx(db,'m','readwrite',st=>{st.clear();R.forEach(x=>st.put(x,x[0]))}),run=async(E,...R)=>{await put(...R);histPut(E);await anaFillResults();return histGet().map(x=>x.actual?x.actual.winner:'-').join()};
      const day=new Date(now-3*24*H);day.setHours(0,0,0,0);
      return [await run([e(2,now-2*H),e(1,now-26*H)],row(900,now-26*H,1)),await run([e(2,now-2*H),e(1,now-26*H)],row(900,now-26*H,1),row(901,now-1.5*H,2)),await run([e(1,now-30*H)],row(900,now-10*H,1)),await run([e(1,now-96*H)],row(900,now-60*H,1)),await run([e(1,+day,{matchStart:loc(+day),matchStartHasTime:false})],row(900,+day+20*H,1)),
        // the same day: 6 hours apart, and a match that started 5 hours late
        await run([e(2,now-2*H)],row(900,now-8*H,1)),await run([e(2,now-20*H),e(1,now-26*H)],row(900,now-26*H,1)),await run([e(1,now-20*H)],row(900,now-15*H,1)),await run([e(1,now-30*H)],row(900,now-25*H,1)),
        // only the day is known: the match of the evening before is another one
        await run([e(1,+day+2*24*H,{matchStart:loc(+day+2*24*H),matchStartHasTime:false})],row(900,+day+2*24*H-4*H,1)),
        // the feed names a winner who lost both maps
        await run([e(1,now-5*H)],row(900,now-5*H,2,'DENDELE'))]}''')
    ok('rematch: each match gets its own result, a moved one is filled after 3 days', r == ['-,DENDELE', 'M80,DENDELE', '-', 'DENDELE', 'DENDELE', '-', '-,DENDELE', '-', 'DENDELE', '-', '-'], r)
    r = pg.evaluate('''()=>{const e=(id,s)=>({id,team1:'GamerLegion',team2:'SAW',match:'GamerLegion vs SAW',format:'BO3',actual:null,prediction:{format:'BO3'},matchStart:s,matchStartHasTime:true});
      const R=(date,s1,s2)=>({date,t1:'GamerLegion',t2:'SAW',s1,s2,fmt:'bo3',event:'x'}),f=(rs,es)=>matchResultsToEntries(rs,es).map(w=>w.cands.length?+riDescribe(w,w.cands[0]).checked:'-').join();
      return [f([R('2026-12-03',0,2),R('2026-12-03',2,0)],[e(1,'2026-12-03T12:00')]),f([R('2026-12-03',2,0)],[e(1,'2026-12-03T12:00')]),f([R('2026-12-04',0,2),R('2026-12-03',2,0)],[e(1,'2026-12-03T12:00')])]}'''); ok('results import: two matches on one day are left to the user', r == ['0,0', '1', '0,1'], r)
    # 4. exactly 50 % is not a favourite
    r = pg.evaluate('''()=>{const mk=(p,w,i)=>({id:1e12+i,team1:'A',team2:'B',format:'BO3',actual:{winner:w,map1:'Nuke',map2:'Mirage',decider:'NONE'},snapshot:{p1:p,p2:1-p,maps:[]}});const c=calibStats([mk(.5,'A',4),mk(.5,'B',3),mk(.7,'A',2),mk(.3,'A',1)]);return [c.modelFavouriteHits,c.modelFavouriteN,c.modelFavouriteHitRate]}'''); ok('50 % is no favourite', r == [1, 2, .5], r)
    # 5. BO5 with the fifth map predicted
    r = pg.evaluate("()=>{const P={map1:'Mirage',map2:'Nuke',map3:'Inferno',map4:'Dust2'};return [calcWAS({...P,map5:'Ancient'},{...P,map5:'Ancient',format:'BO5'}).score,calcWAS({...P,decider:'Ancient'},{...P,decider:'Ancient',format:'BO5'}).score,calcWAS({...P,decider:'Ancient'},{...P,map5:'Cache',format:'BO5'}).score]}"); ok('BO5 fifth map in both forms', r == [100, 100, 80], r)
    # 6. phone width
    for w in (390, 360):
        pg.set_viewport_size({'width': w, 'height': 800}); r = pg.evaluate("['analyze','history','scanner'].map(t=>{showTab(t);return document.documentElement.scrollWidth})"); ok(f'no sideways scroll at {w}', max(r) <= w + 1, r)
    ok('no page errors', not errs, errs); b.close()
print(bad)
sys.exit(1 if bad else 0)

"""History storage (packed blocks, full storage, delete dialog) and the fixes of 31.12.2026: team names, map 3, BO5, no-data scenarios, links."""
import base64, json, sys
from playwright.sync_api import sync_playwright
bad = []
def ok(name, cond, info=''):
    print('ok ' if cond else 'BAD', name, info if not cond else '')
    if not cond: bad.append(name)
def block(sec, unit, a='Alfa', b='Beta', nb=9):
    M = ['Mirage', 'Dust2', 'Inferno', 'Nuke', 'Ancient', 'Anubis', 'Cache']; out = ['Map stats', sec, a, b]
    for i, m in enumerate(M):
        out += [f'{30 + 6 * i}%', f'{8 + i} {unit}', m, m] + ([f'{60 - 5 * i}%', f'{nb} {unit}'] if nb else ['-', f'0 {unit}'])
    return '\n'.join(out)
src = open('tests/veto_model.py', encoding='utf-8').read().split('W=[[')[0].replace('from playwright.sync_api import sync_playwright', '')
ns = {}; exec(src, ns)
def raw(a='Alfa', b='Beta'):
    k = ns['block']; return '\n\n'.join([k(1, 'maps'), k(2, 'possibilities'), k(3, 'possibilities')]).replace('Alfa', a).replace('Beta', b)
def an(x, y, rx, ry):
    return f"{x}\nPROS / CONS\n{x} is better ranked (#{rx})\nstar1 has won 9 out of the last 10 matches\n{y}\nPROS / CONS\n{y} is worse ranked (#{ry})\nstar2 has won 2 out of the last 10 matches\nzed has played less than 10 matches with core\n"
MAKE = '''(n)=>Array.from({length:n},(_,i)=>({id:1.79e12-i*1e6,match:`A${i} vs B${i}`,team1:'A'+i,team2:'B'+i,format:'BO3',status:'PENDING',actual:null,vetoFirst:{side:'t1',basis:'odds'},
  prediction:{format:'BO3',map1:'Mirage',map2:'Nuke',decider:'Ancient',steps:[]},mapConf:{Mirage:{t1:50+i%9,t2:44,t1Played:9,t2Played:8}},reasons:Array.from({length:7},(_,k)=>({text:'důvod '+i+' '+k+' '+Math.sin(i*k).toFixed(6)}))}))'''
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); cx = b.new_context(accept_downloads=True); pg = cx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200])); reqs = []
    T = {'stara a': 11, 'stara b': 12}
    def rt(r):
        u = r.request.url
        if '/bo3/' in u: reqs.append(u.split('/bo3/')[1]); return r.fulfill(status=200, json={'results': []})
        if '/odds/' in u: return r.fulfill(status=200, json={'used': 1, 'limit': 250, 'fixtures': []})
        return r.continue_() if 'localhost' in u else r.abort()
    cx.route('**/*', rt); URL = 'http://localhost:8123/index.html'
    pg.goto(URL); pg.wait_for_timeout(700)
    pg.evaluate("localStorage.setItem('vp_bo3_auto','0')")
    # 1. short history stays plain
    r = pg.evaluate(f'''()=>{{const mk={MAKE};histPut(mk(250));return [histBlockKeys().length,JSON.parse(localStorage.vetoHistory).length,histGet().length]}}'''); ok('250 records stay plain', r == [0, 250, 250], r)
    # 2. a long plain history: backup is downloaded, then packed, nothing changes
    before = pg.evaluate(f'''()=>{{const mk={MAKE};const s=JSON.stringify(mk(664));localStorage.setItem('vetoHistory',s);return s}}''')
    with pg.expect_download() as d: pg.reload()
    pg.wait_for_timeout(500); back = json.load(open(d.value.path(), encoding='utf-8'))
    ok('backup before packing has everything', d.value.suggested_filename.startswith('cs2_historie_zaloha_pred_zabalenim_') and json.dumps(back['entries']) == json.dumps(json.loads(before)), len(back['entries']))
    r = pg.evaluate('''s=>[window._histState,histBlockKeys().length,JSON.parse(localStorage.vetoHistory).length,JSON.stringify(histGet())===s,Object.keys(localStorage).filter(k=>/^vetoHistory/.test(k)).reduce((a,k)=>a+localStorage[k].length,0)/s.length]''', before)
    ok('packed, same content and order', r[:4] == ['packed now', 5, 164, True] and r[4] < 0.5, r)
    dl = []; pg.on('download', lambda x: dl.append(x)); pg.reload(); pg.wait_for_timeout(600)
    r = pg.evaluate('s=>[window._histState,JSON.stringify(histGet())===s]', before); ok('next start: no new backup', r == ['packed', True] and not dl, r)
    # 3. add, edit an old one, delete an old one
    r = pg.evaluate('''()=>{const h=histGet(),t=performance.now();for(let i=0;i<40;i++)h.unshift({...h[0],id:h[0].id+1e6});h[600].note='x';histPut(h);const s=JSON.stringify(h);const g=histGet();const one=JSON.stringify(g)===s;
      h.splice(650,1);histPut(h);return [one,JSON.stringify(histGet())===JSON.stringify(h),histBlockKeys().length,histGet().length,new Set(histGet().map(e=>e.id)).size,Math.round(performance.now()-t)]}''')
    ok('add, edit and delete keep the order', r[:5] == [True, True, 6, 703, 703] and r[5] < 8000, r); print('   ms:', r[5])
    r = pg.evaluate('()=>{const h=histGet();const m=localStorage.vetoHistory;const x=JSON.parse(m);x.push(h[150]);localStorage.setItem("vetoHistory",JSON.stringify(x));const n=histGet().length;localStorage.setItem("vetoHistory",m);return [n,h.length]}'); ok('a record in both places is not doubled', r[0] == r[1], r)
    # 4. another tab: a change made elsewhere is seen
    p2 = cx.new_page(); p2.goto(URL); p2.wait_for_timeout(600); p2.evaluate("()=>{const h=histGet();h[700].note='from tab 2';histPut(h)}"); ok('a change from another tab is read', pg.evaluate('histGet()[700].note') == 'from tab 2'); p2.close()
    # 5. a damaged block: nothing is written over it
    r = pg.evaluate('''()=>{const z=localStorage.vetoHistory_z1,m=localStorage.vetoHistory;localStorage.setItem('vetoHistory_z1','zzz');const a=loadHistoryArr().length;let th=false;try{histPut([])}catch(e){th=true}
      const kind=document.getElementById('hist-warn')?.dataset.kind,same=localStorage.vetoHistory===m;localStorage.setItem('vetoHistory_z1',z);const n=histGet().length;histPut(histGet());return [a,th,kind,same,n,!!document.getElementById('hist-warn')]}''')
    ok('damaged block: warning, no overwrite, then works again', r == [0, True, 'read', True, 703, False], r)
    # 6. full storage
    FILL = "()=>{let n=0;for(const k of [1<<20,1<<16,1<<12,200,20])for(let i=0;i<400;i++){try{localStorage.setItem('fill'+(n++),'x'.repeat(k))}catch(e){break}}}"
    ref = pg.evaluate('JSON.stringify(histGet())'); pg.evaluate(FILL)
    r = pg.evaluate('''async raw=>{clearAll();const g=i=>document.getElementById(i);g('veto-raw-data').value=raw;runFullAnalysis();await new Promise(r=>setTimeout(r,1500));const w=g('hist-warn');return [g('prob-panel').innerText.length>200,w&&w.dataset.kind,/NEULOŽILA/.test(w&&w.innerText||''),JSON.stringify(histGet())]}''', raw('Zeta', 'Omega'))
    ok('full storage: analysis on screen, warning, old data intact', r[:3] == [True, 'full', True] and r[3] == ref, r[:3])
    r = pg.evaluate('''async raw=>{const t=Date.now();const r=await anaAnalyzeOne({id:'9',a:'Gama',b:'Delta',t:new Date(Date.now()+864e5).toISOString(),bo:3,c:'',w:[1.8,2.0]},{ms:raw,T:['Gama','Delta']});return [r.err,Date.now()-t]}''', raw('Gama', 'Delta')); ok('full storage: the scan says so at once', 'plné' in (r[0] or '') and r[1] < 5000, r)
    r = pg.evaluate('''()=>{const h=histGet();window._ri={rows:[{r:{t1:h[0].team1,t2:h[0].team2,s1:2,s2:0,fmt:'bo3',date:'2026-12-28',event:'x'},cands:[{e:h[0],flip:false}],status:'one'}],entries:h};
      const o=document.getElementById('ri-out');o.innerHTML='<input type=checkbox id=ri-chk-0 checked>';const S=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new Error('Quota')};try{riApply()}finally{Storage.prototype.setItem=S}return o.innerText}'''); ok('results import says it was not saved', 'NEULOŽILY' in r, r)
    pg.evaluate("Object.keys(localStorage).filter(k=>/^fill/.test(k)).forEach(k=>localStorage.removeItem(k))")
    # 7. delete asks first
    pg.evaluate("()=>{showTab('history');histRender()}"); n0 = pg.evaluate('histGet().length'); pid = pg.evaluate('histGet()[3].id'); pg.evaluate(f'vetoHistDelete({pid})')
    ok('delete: a dialog with the match name', 'vs' in pg.inner_text('#custom-confirm-overlay') and pg.evaluate('histGet().length') == n0)
    pg.click('#ccl-cancel'); a = pg.evaluate('histGet().length'); pg.evaluate(f'vetoHistDelete({pid})'); pg.click('#ccl-confirm'); ok('cancel keeps, confirm deletes', [a, pg.evaluate('histGet().length'), pg.evaluate(f'histGet().some(e=>e.id==={pid})')] == [n0, n0 - 1, False])
    # 8. the whole history can be cleared
    pg.evaluate('histWipe()'); ok('clear removes the blocks too', pg.evaluate("Object.keys(localStorage).filter(k=>/^vetoHistory/.test(k)).length") == 0)
    # 9. names with the same first letters
    js = '''async([raw,an])=>{clearAll();const g=i=>document.getElementById(i);g('veto-raw-data').value=raw;g('analytics-raw-data').value=an;runFullAnalysis();await new Promise(r=>setTimeout(r,900));const e=histGet()[0];return [e.lineupFlags.t1.ranking.rank,e.lineupFlags.t2.ranking.rank,e.lineupFlags.t2.rosterChange.length,e.analyticsFormSuggest&&e.analyticsFormSuggest.adjust]}'''
    r = pg.evaluate(js, [raw('The MongolZ', 'The Huns'), an('The MongolZ', 'The Huns', 5, 60)]); ok('The MongolZ - The Huns get their own data', r == [5, 60, 1, 8], r)
    r = pg.evaluate(js, [raw('Spirit', 'Falcons'), an('Team Spirit', 'Team Falcons', 5, 60)]); ok('Team Spirit = Spirit', r == [5, 60, 1, 8], r)
    r = pg.evaluate('''()=>[pairTeamKeys(['NAVI Junior','Natus Vincere'],'Natus Vincere','NAVI Junior'),pairTeamKeys(['The MongolZ'],'The Huns','The MongolZ'),pairTeamKeys(['Astr'],'Astralis','Complexity'),h2hFirstIsT1('The Huns','The MongolZ','The MongolZ','The Huns'),h2hFirstIsT1('Vitality','G2','Vitality','G2'),h2hFirstIsT1('X','Y','Vitality','G2'),teamNameScore('Y','Vitality'),teamNameScore('G2','G2 Esports')]''')
    ok('pairing of names', r == [['Natus Vincere', 'NAVI Junior'], [None, 'The MongolZ'], ['Astr', None], False, True, True, 0, 3], r)
    # 10. names left in the bo3.gg card
    pg.evaluate("localStorage.setItem('vp_bo3_auto','1')"); reqs.clear()
    run = '''async([raw,names,clear])=>{const g=i=>document.getElementById(i);if(clear)clearAll();if(names){g('bo3-t1').value=names[0];g('bo3-t2').value=names[1]}g('veto-raw-data').value=raw;runFullAnalysis();await new Promise(r=>setTimeout(r,2500));return [g('bo3-t1').value,g('bo3-t2').value]}'''
    r = pg.evaluate(run, [raw('Alfa', 'Beta'), ['Stara A', 'Stara B'], True]); ok('typed names are used for their match', r == ['Stara A', 'Stara B'] and any('Stara' in x for x in reqs), r)
    reqs.clear(); r = pg.evaluate(run, [raw('Nova X', 'Nova Y'), None, False]); ok('the next match does not use them, even without Clear', r == ['', ''] and not any('Stara' in x for x in reqs) and any('Nova' in x for x in reqs), [r, reqs[:4]])
    ok('Clear empties them', pg.evaluate("()=>{document.getElementById('bo3-t1').value='Q';document.getElementById('mc-state').value='live';clearAll();return document.getElementById('bo3-t1').value+document.getElementById('mc-state').value}") == 'pre')
    pg.evaluate("localStorage.setItem('vp_bo3_auto','0')")
    # 11. chance on map 3
    r = pg.evaluate('''()=>{const mk=(flip,pd)=>{const e={id:1,team1:'A',team2:'B',format:'BO3',prediction:{steps:[]},snapshot:{p1:.70,p1Raw:.79,probSource:'model',maps:[{name:'Mirage',p1:.70},{name:'Nuke',p1:.62}],pDecider:pd}};
      const m={id:'1',a:flip?'B':'A',b:flip?'A':'B',t:new Date(Date.now()+864e5).toISOString(),bo:3,c:'',w:[1.5,2.5],m1:[1.5,2.5],m2:[1.5,2.5],m3:[1.7,2.1]};return anaCompute(m,e,flip,null,'hltv',null).rows.filter(x=>x.key==='m3:a').map(x=>+x.model.toFixed(3))[0]};return [mk(false,.45),mk(false,.2),mk(true,.45)]}''')
    ok('map 3: a favourite stays a favourite, P(map 3 is played) plays no part', r[0] > .6 and r[0] == r[1] and abs(r[0] + r[2] - 1) < .002, r)
    # 12. BO5 by hand, detail window
    r = pg.evaluate('''()=>{const P={format:'BO5',map1:'Mirage',map2:'Nuke',map3:'Dust2',map4:'Inferno',decider:'Ancient'};histPut([{id:5,match:'A vs B',team1:'A',team2:'B',format:'BO5',prediction:P,status:'PENDING',actual:null,mapConf:{}},{id:6,match:'C vs D',team1:'C',team2:'D',format:'BO1',prediction:{format:'BO1',decider:'Mirage'},status:'PENDING',actual:null,mapConf:{}}]);
      updateActual(5,'A',['Mirage','Nuke','Dust2','Inferno','Cache']);updateActual(6,'C',['Mirage']);const g=i=>document.getElementById(i).innerText.replace(/\\s+/g,' ');const x=histGet();openModal(5);const a=[g('modal-was-content'),g('modal-actual-rows')];openModal(6);return [x[0].was,x[0].deciderHit,a,x[1].was,g('modal-was-content'),g('modal-actual-rows')]}''')
    ok('BO5: 4 of 5 maps, detail shows all five', r[0] == 80 and r[1] is False and 'Hit 4/5' in r[2][0] and all(m in r[2][1] for m in ['Mirage', 'Nuke', 'Dust2', 'Inferno', 'Cache']), r)
    ok('BO1 detail', r[3] == 100 and 'Hit 1/1 ✅' in r[4] and 'Mirage' in r[5], r)
    pg.evaluate("document.querySelectorAll('.modal-overlay,.modal').forEach(x=>x.classList.remove('open','visible','show'))")
    # 13. a team without map data: no scenarios
    r = pg.evaluate('''async raw=>{clearAll();const g=i=>document.getElementById(i);g('veto-raw-data').value=raw;const vd=parseVetoStats(collectVetoInput());Object.values(vd.maps).forEach(m=>{m.t2={...m.t2,played:0,wr:0,fb:0,fp:0}});const M=buildMatrix(vd.maps,{},{},'Alfa','Beta',null,null).matrix;
      const full=buildMatrix(parseVetoStats(collectVetoInput()).maps,{},{},'Alfa','Beta',null,null).matrix;const mc={};Object.keys(M).forEach(k=>{mc[k]={t1:50,t2:0,t1Played:M[k].t1.played,t2Played:0}});
      renderVetoScenarios({format:'BO3',team1:'Alfa',team2:'Beta',mapConf:mc,snapshot:{vetoScenarios:{runs:1,scenarios:[{picks:['Nuke','Inferno'],decider:'Ancient',p:.985}]}}});return [simulateVetoScenarios(M,'Alfa','Beta',300,'t2')===null,!!simulateVetoScenarios(full,'Alfa','Beta',300,'t2'),g('veto-scen').textContent]}''', raw())
    ok('no map data: scenarios are not calculated and the page says why', r[0] and r[1] and 'nepočítají' in r[2] and 'Beta' in r[2] and '98' not in r[2], r)
    # 14. ratings that are all "-"
    r = pg.evaluate('''()=>{const rows=n=>Array.from({length:5},(_,i)=>`Name 'p${n}${i}' X\\np${n}${i}\\n1\\n- -`).join('\\n');document.getElementById('mc-handicap-raw').value='Alfa\\nPlayer 3 months Event\\n'+rows(1)+'\\nBeta\\nPlayer 3 months Event\\n'+rows(2);try{renderMapCountPreview();return 'ok'}catch(e){return e.message}}'''); ok('players without a rating do not break the preview', r == 'ok', r)
    # 15. prepared links
    enc = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
    X = '<img src=x onerror=window.Y=1>'
    p3 = cx.new_page(); p3.on('pageerror', lambda e: errs.append(str(e)[:200]))
    p3.goto(URL + '#tip=' + enc({'src': 'tipsport', 'at': '2026-12-31T10:00:00Z', 'm': [{'id': "');window.X=1//", 'a': 'A' + X, 'b': 'B', 'c': X, 't': '2027-12-05T10:00:00Z', 'bo': 3, 'w': [1.8, 2.0]}]})); p3.wait_for_timeout(1200)
    p3.evaluate("document.querySelector('#ana-box input[onchange*=anaToggle]').click()")
    p3.evaluate('''async raw=>{localStorage.setItem('vp_bo3_auto','0');clearAll();document.getElementById('veto-raw-data').value=raw;runFullAnalysis();await new Promise(r=>setTimeout(r,1200))}''', raw(X, 'Beta'))
    r = p3.evaluate('[window.X||0,window.Y||0,JSON.parse(localStorage.vp_ana_tip).m[0].id]'); ok('code in a link or in a name does not run', r[:2] == [0, 0] and "'" not in r[2], r)
    ok('no page errors', not errs, errs)
    b.close()
print(bad)
sys.exit(1 if bad else 0)

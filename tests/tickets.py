from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1536,'height':1000}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); calls=[]
    def o(a): return {'players':{'0':[{'createdAt':t,'price':x,'active':ac} for t,x,ac in a]}}
    A='2026-12-19T10:00:00Z';B='2026-12-20T09:00:00Z'
    def two(m,a,b,x,y,x2,y2): return {m:{'outcomes':{a:o([(A,x,True),(B,x2,True),('2026-12-20T11:00:00Z',9,True)]),b:o([(A,y,True),(B,y2,True)])}}}
    mk={**two('171','171','172',2,2,1.5,3),**two('173','173','174',2,2,2,2),**two('1751','1751','1752',2,2,2,2)}
    def h(r):
        u=r.request.url
        if '/odds/history/' in u:
            calls.append(u.split('history/')[1])
            if 'fxno' in u: return r.fulfill(status=403,body='{}')
            if 'stake' in u: return r.fulfill(status=404,body='{}')
            return r.fulfill(status=200,content_type='application/json',body=json.dumps({'bookmakers':{'pinnacle':{'markets':mk}}}))
        return r.continue_() if 'localhost' in u else r.abort()
    pg.route('**/*',h); pg.goto('http://localhost:8123/index.html'); pg.wait_for_timeout(1500)
    out=pg.evaluate('''async()=>{window.anaSleep=()=>Promise.resolve();
     const s=Date.parse('2026-12-20T10:00:00Z');
     anaFxKeep([{id:'fxno1',t1:'Zeta',t2:'Yota',start:'2026-12-20T09:00:00Z'},{id:'fx1',t1:'Bravo',t2:'Alfa',start:'2026-12-20T10:00:00Z'}]);
     const T=(n,mk,sel,o,s2,dt)=>({t:Date.parse(dt||'2026-12-19T12:00:00Z')+Math.round(o*100),n,mk,sel,o,st:1,ret:s2==='WON'?o:0,s:s2});
     const tk=[T('Zeta - Yota','Víťaz zápasu','Yota',1.8,'WON'),T('Alfa - Bravo','Víťaz zápasu','Bravo',1.9,'WON'),T('Alfa - Bravo','Presný výsledok na mapy','2:1',4,'LOST'),T('Alfa - Bravo','Počet vyhraných máp Alfa','Viac ako 0.5',1.4,'WON'),T('Alfa - Bravo','Počet máp v zápase','Menej ako 2.5',1.7,'VOID'),T('Alfa - Bravo','Handicap (kolá v 1. mape)','Alfa  +7.5',1.75,'WON'),T('OG - Liquid','Víťaz zápasu','OG',2,'LOST'),T('Alfa - Bravo','Víťaz zápasu','Alfa',3,'LOST','2026-12-20T10:20:00Z')];
     const n=anaBetStore(tk), n2=anaBetStore(tk); const ok=await anaBetClose(); const again=await anaBetClose();
     showTab('scanner');document.querySelectorAll('#tab-scanner details').forEach(d=>d.open=true);
     return {n,n2,ok,again,L:anaGet(ANA_BET_KEY,[]).map(t=>[t.a,t.key,t.fx,t.fl,t.p0,t.p1,t.pin,t.live,t.tr])}}''')
    for l in out.pop('L'): print(l)
    print(out,calls,errs); el=pg.query_selector('text=Moje tikety'); el.scroll_into_view_if_needed(); pg.wait_for_timeout(300); pg.screenshot(path='/tmp/ui3.png'); b.close()

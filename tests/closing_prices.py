from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1536,'height':900}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    st='2026-12-20T10:00:00.000Z'
    def o(a): return {'players':{'0':[{'createdAt':t,'price':x,'active':ac} for t,x,ac in a]}}
    book=lambda x,y:{'markets':{'171':{'outcomes':{'171':o([('2026-12-19T10:00:00Z',9,True),('2026-12-20T09:59:00Z',x,True),('2026-12-20T09:59:30Z',5,False),('2026-12-20T10:05:00Z',7,True)]),'172':o([('2026-12-20T09:00:00Z',y,True)])}}}}
    def h(r):
        u=r.request.url
        if '/odds/history/' in u:
            if 'idnone1' in u or 'stake' in u: return r.fulfill(status=404,body='{"error":"upstream 404"}')
            return r.fulfill(status=200,content_type='application/json',body=json.dumps({'bookmakers':{'pinnacle':book(2.0,1.8),'1xbet':book(3.0,1.4)}}))
        return r.continue_() if 'localhost' in u else r.abort()
    pg.route('**/*',h)
    pg.goto('http://localhost:8123/index.html'); pg.wait_for_timeout(1500)
    pg.evaluate('''()=>{window.anaSleep=()=>Promise.resolve();const E=(id,fx,fl,sf)=>({id,match:'A vs B',team1:fl?'Bbb':'Aaa',team2:fl?'Aaa':'Bbb',format:'BO3',matchStart:'2026-12-20T11:00',prediction:{steps:[]},snapshot:{},tipsport:{id:'x'+id,a:'Aaa',b:'Bbb',flip:fl,w:[2,1.8],trk:{at:'x',prob:{key:'w:b',odd:1.8,p:.5,ev:-.1},val:{key:'w:a',odd:2.2,p:.5,ev:.1}}},sharpMarket:{fixtureId:fx,flip:sf,start:'2026-12-20T10:00:00.000Z',fetchedAt:'2026-12-20T08:00:00Z',markets:{}},actual:{score:{t1:fl?0:2,t2:fl?2:0}}});
      localStorage.setItem(VETO_HIST_KEY,JSON.stringify([E(1,'idaaaa1',false,false),E(2,'idaaaa2',true,true),E(3,'idnone1',false,false)]));}''')
    out=pg.evaluate('''async()=>{const X={w:.6,o:.45,m3:.55};const k=['cs:2:0','cs:2:1','cs:1:2','cs:0:2','tm:a:0.5:o','tm:b:1.5:o','tot:2.5:u'].map(q=>[q,anaCloseP(q,X,true)]);const n=await anaCloseAuto();showTab('scanner');document.querySelectorAll('#tab-scanner details').forEach(d=>d.open=true);return {n,k,t:loadHistoryArr().map(e=>e.tipsport.trk),left:anaCloseList().length,st:anaTrkStats()}}''')
    print(json.dumps(out)); print(errs); pg.screenshot(path='/tmp/ui2.png',full_page=True); b.close()

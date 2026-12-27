# whole hand-over on a fake Tipsport: empty offer, two pages of tickets, page 1 repeated
from playwright.sync_api import sync_playwright
import json
src=open('./bm/tipsport.js').read()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(); errs=[]
    tk=[{'dateInserted':'2026-12-%02dT10:%02d:00.000+01:00'%(26-i//10,59-i%10),'firstOpportunityMatchName':'Alfa - Bravo','opportunitiesCount':1 if i!=3 else 2,'oppNote':{'title':'Víťaz zápasu','message':'Alfa'},'totalOdd':1.5,'amountPaid':{'amount':1},'amountWon':{'amount':0},'status':'LOST'} for i in range(70)]
    def h(r):
        u=r.request.url
        if 'localhost' in u: return r.continue_()
        if 'tipsport.sk' in u:
            if 'tickets?page=' in u:
                n=int(u.split('page=')[1].split('&')[0]); return r.fulfill(status=200,content_type='application/json',body=json.dumps({'tickets':tk[50*(n-1):50*n]}))
            if '/rest/' in u: return r.fulfill(status=200,content_type='application/json',body='{}')
            return r.fulfill(status=200,content_type='text/html',body='<body><button id=x>x</button></body>')
        if 'palat-veto.palat-tomas' in u:
            if '/bm/' in u: return r.fulfill(status=200,content_type='text/javascript',body=src)
            if u.split('#')[0].endswith('.dev/'): return r.fulfill(status=200,content_type='text/html',body=open('./index.html').read())
            return r.fulfill(status=404,body='')
        return r.abort()
    c.route('**/*',h); pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.goto('https://www.tipsport.sk/')
    pg.evaluate("()=>{x.onclick=()=>{const A='https://palat-veto.palat-tomas.workers.dev';const w=window.open(A+'/#wait','_blank');window.__pv={A,w};const s=document.createElement('script');s.src=A+'/bm/tipsport.js';document.body.appendChild(s)}}")
    with c.expect_page() as q: pg.click('#x')
    a=q.value; pg.wait_for_timeout(6000)
    print(pg.evaluate("document.body.innerText")[-140:]); print(a.evaluate("()=>[anaGet(ANA_BET_KEY,[]).length,document.getElementById('ana-msg').textContent,location.hash]"),errs); b.close()

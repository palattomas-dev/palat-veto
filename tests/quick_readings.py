# CS2 winner odds every 5 minutes in the last 12 hours: one list request, no details; they stay out of the hourly steps and give the lag curve
from playwright.sync_api import sync_playwright
import json,datetime as D
src=open('./bm/tipsport.js').read(); html=open('./index.html').read()
now=D.datetime.now(D.timezone.utc); iso=lambda m:(now+D.timedelta(minutes=m)).isoformat(timespec='milliseconds').replace('+00:00','Z')
S={1:('Alfa','Bravo','3',300),2:('Far','Z','3',1500),3:('Closed','Y','1',200),4:('Dota','Q','3',100)}; G={3271:('Counter Strike',[1,2,3]),3133:('Dota 2',[4])}
def run(p,only_far):
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(); errs=[]; det=[]; lists=[]
    J=lambda r,o:r.fulfill(status=200,content_type='application/json',body=json.dumps(o))
    def h(r):
        u=r.request.url
        if 'tipsport.sk' in u:
            if '/v6/sports' in u: return J(r,[{'type':'SPORT','id':k,'title':v[0]} for k,v in G.items()])
            if '/offer/v3/offer' in u:
                k=json.loads(r.request.post_data)['id']; lists.append(k); n=lists.count(3271)
                ids=[2] if only_far and k==3271 else G[k][1]
                return J(r,{'x':[{'id':i,'nameFull':S[i][0]+' - '+S[i][1],'dateClosed':iso(S[i][3]),'oppRows':[{'oppsTab':[{'type':'1','odd':1.5+n/100,'bettingEnabled':i!=3},None,{'type':'2','odd':2.4,'bettingEnabled':True}]}]} for i in ids]})
            if '/matches/' in u:
                i=int(u.split('/matches/')[1].split('?')[0]); a,bb,bo,m=S[i]; det.append(i)
                return J(r,{'match':{'id':i,'nameFull':a+' - '+bb,'homeParticipants':[{'name':a}],'visitingParticipants':[{'name':bb}],'bestOf':bo,'dateClosed':iso(m),'eventTables':[{'name':'Víťaz zápasu','boxes':[{'name':'','cells':[{'name':a,'odd':1.5,'oppNumber':1},{'name':bb,'odd':2.4,'oppNumber':2}]}]}]}})
            if '/rest/' in u: return J(r,{})
            return r.fulfill(status=200,content_type='text/html; charset=utf-8',body='<body><button id=x>x</button></body>')
        if 'palat-veto.palat-tomas' in u:
            if '/bm/' in u: return r.fulfill(status=200,content_type='text/javascript; charset=utf-8',body=src)
            if u.split('#')[0].endswith('.dev/'): return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=html)
            return r.fulfill(status=404,body='')
        return r.abort()
    c.route('**/*',h)
    a0=c.new_page(); a0.goto('https://palat-veto.palat-tomas.workers.dev/'); a0.evaluate("()=>anaPut(ANA_WATCH_KEY,true)"); a0.close()
    pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.goto('https://www.tipsport.sk/')
    pg.evaluate("()=>{x.onclick=()=>{const A='https://palat-veto.palat-tomas.workers.dev';const w=window.open(A+'/#wait','_blank');window.__pv={A,w,check:500,quick:1500};const s=document.createElement('script');s.src=A+'/bm/tipsport.js';document.body.appendChild(s)}}")
    with c.expect_page() as q: pg.click('#x')
    a=q.value; a.on('pageerror',lambda e:errs.append('A '+str(e))); pg.wait_for_timeout(9500)
    return b,a,errs,det,lists,pg
with sync_playwright() as p:
    b,a,errs,det,lists,pg=run(p,True); n=lists.count(3271); print('nothing close: CS2 lists',n); assert n==2,lists; assert not errs,errs; b.close()
    b,a,errs,det,lists,pg=run(p,False)
    o=a.evaluate("async()=>(await anaWatchAll('obs')).map(o=>[o.a,o.q||0,o.w,o.g,o.bo,o.k])"); q=[x for x in o if x[1]]; print(o); print('lists',lists,'details',det)
    assert {x[0] for x in q}=={'Alfa'} and lists.count(3271)>=4 and lists.count(3133)==1
    assert det.count(1)==2 and det.count(4)==1, det        # the quick reading asks for no details
    assert len([x for x in o if x[0]=='Alfa' and not x[1]])>=1   # it does not replace the full reading of the same minute
    v=a.evaluate('''()=>{const m=6e4,t=1e12,O=[],add=(min,w,x)=>O.push({id:'z',a:'A',b:'B',bo:3,g:17,t,at:t-min*m,w,...x});
      add(180,[2,1.8]);add(120,[2,1.8]);add(60,[1.6,2.3]);
      for(let k=175;k>5;k-=5)add(k,k>=88?[2,1.8]:[1.6,2.3],{q:1});
      const s=anaWatchStats(O,[{id:'z',S:[[t/m-300,.47],[t/m-101,.6]]}]);
      return {bands:s.bands.map(x=>[x.n,x.ch]),ages:s.ages.map(x=>[x.b[0],x.n,+x.fo.toFixed(2),x.ev]),moves:s.moves,row:[s.rows[0].n,s.rows[0].ch]}}''')
    print(json.dumps(v))
    assert v['bands']==[[0,0],[0,0],[1,0],[1,1]] and v['moves']==1 and v['row']==[37,1], v
    A=v['ages']; assert [x[0] for x in A]==[0,5,10,15,30,60] and all(x[1]==1 for x in A)
    assert A[0][3]==1 and A[1][3]==1 and A[2][2]<.05 and A[3][2]>.5 and A[3][3]==0, A
    print(errs); assert not errs; b.close()

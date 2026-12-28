# extra reading about 5 minutes before a CS2 best of 3: once, only for CS2 BO3, again after a delay; veto table with Pinnacle
from playwright.sync_api import sync_playwright
import json,datetime as D
src=open('./bm/tipsport.js').read(); html=open('./index.html').read()
now=D.datetime.now(D.timezone.utc); iso=lambda m:(now+D.timedelta(minutes=m)).isoformat(timespec='milliseconds').replace('+00:00','Z')
S={1:('Alfa','Bravo','3',5),2:('Bo1','X','1',5),3:('Late','Y','3',5),4:('Far','Z','3',300),5:('Dota','Q','3',5)}; G={3271:('Counter Strike',[1,2,3,4]),3133:('Dota 2',[5])}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(viewport={'width':1536,'height':1100}); errs=[]; hits=[]
    J=lambda r,o:r.fulfill(status=200,content_type='application/json',body=json.dumps(o))
    def h(r):
        u=r.request.url
        if 'tipsport.sk' in u:
            if '/v6/sports' in u: return J(r,[{'type':'SPORT','id':k,'title':v[0]} for k,v in G.items()])
            if '/offer/v3/offer' in u:
                k=json.loads(r.request.post_data)['id']; return J(r,{'x':[{'id':i,'nameFull':S[i][0]+' - '+S[i][1],'dateClosed':iso(S[i][3])} for i in G[k][1]]})
            if '/matches/' in u:
                i=int(u.split('/matches/')[1].split('?')[0]); a,bb,bo,m=S[i]; n=hits.count(i); hits.append(i)
                if i==3 and n>=2: m=60                                 # put off by an hour (the click and the first round read it before)
                T=lambda n_,x,y:{'name':n_,'boxes':[{'name':'','cells':[{'name':a,'odd':x,'oppNumber':1},{'name':bb,'odd':y,'oppNumber':2}]}]}
                return J(r,{'match':{'id':i,'nameFull':a+' - '+bb,'homeParticipants':[{'name':a}],'visitingParticipants':[{'name':bb}],'bestOf':bo,'dateClosed':iso(m),'eventTables':[T('Víťaz zápasu',1.8,1.9),T('Víťaz 1. mapy',1.85,1.85),T('Víťaz 2. mapy',1.85,1.85)]}})
            if '/rest/' in u: return J(r,{})
            return r.fulfill(status=200,content_type='text/html; charset=utf-8',body='<body><button id=x>x</button></body>')
        if 'palat-veto.palat-tomas' in u:
            if '/bm/' in u: return r.fulfill(status=200,content_type='text/javascript; charset=utf-8',body=src)
            if u.split('#')[0].endswith('.dev/'): return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=html)
            if '/odds/history/' in u:
                o=lambda L:{'players':{'0':[{'createdAt':iso(t),'price':x,'active':True} for t,x in L]}}; mk=lambda a,x,y,x2,y2:{str(a):{'outcomes':{str(a):o([(-900,x),(-303,x2)]),str(a+1):o([(-900,y),(-303,y2)])}}}
                return J(r,{'bookmakers':{'pinnacle':{'markets':{**mk(171,2,2,2,2),**mk(1747,1.95,1.95,1.6,2.4),**mk(1749,1.95,1.95,2.4,1.6)}}}})
            return r.fulfill(status=404,body='')
        return r.abort()
    c.route('**/*',h)
    a0=c.new_page(); a0.goto('https://palat-veto.palat-tomas.workers.dev/'); a0.evaluate("()=>anaPut(ANA_WATCH_KEY,true)"); a0.close()
    pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.goto('https://www.tipsport.sk/')
    pg.evaluate("()=>{x.onclick=()=>{const A='https://palat-veto.palat-tomas.workers.dev';const w=window.open(A+'/#wait','_blank');window.__pv={A,w,check:1000};const s=document.createElement('script');s.src=A+'/bm/tipsport.js';document.body.appendChild(s)}}")
    with c.expect_page() as q: pg.click('#x')
    a=q.value; a.on('pageerror',lambda e:errs.append('A '+str(e))); pg.wait_for_timeout(9000)
    r=a.evaluate("async()=>(await anaWatchAll('obs')).map(o=>[o.a,o.bo,o.g,o.pre||0,!!o.m1])"); pre=[x[0] for x in r if x[3]]
    print('details read',{i:hits.count(i) for i in S},'pre',pre); assert pre==['Alfa'],r
    assert hits.count(1)==3 and hits.count(2)==2 and hits.count(3)==3 and hits.count(4)==2 and hits.count(5)==1,hits
    v=a.evaluate('''async(T)=>{window.anaSleep=()=>Promise.resolve();const t=Date.parse(T),m=6e4,O=[];
      const add=(id,a,b,at,m1,m2,pre)=>O.push({k:id+'|'+at,id,at,a,b,t,bo:3,g:17,w:[1.85,1.85],m1,m2,...(pre?{pre:1}:{})});
      add('v1','Vone','Vtwo',t-70*m,[1.85,1.85],[1.85,1.85]);add('v1','Vone','Vtwo',t-3*m,[1.85,1.85],[1.85,1.85],1);
      add('v2','Wtwo','Wone',t-70*m,[1.85,1.85],[1.85,1.85]);add('v2','Wtwo','Wone',t-3*m,[2.3,1.55],[1.55,2.3],1);
      await anaWatchPut('obs',O);anaFxKeep([{id:'fxv1',t1:'Vone',t2:'Vtwo',start:T},{id:'fxv2',t1:'Wone',t2:'Wtwo',start:T}]);
      const n=await anaWatchPin();const obs=(await anaWatchAll('obs')).filter(o=>/^v/.test(o.id)),pin=await anaWatchAll('pin');await anaWatchRender();
      return {n,pin:pin.map(x=>[x.id,x.V]),s:anaVetoStats(obs,pin),bands:anaWatchStats(obs,pin).bands.map(b=>b.n)}}''',iso(-300))
    print(json.dumps(v)); s=v['s']; V=dict((x[0],x[1]) for x in v['pin'])
    assert V['v1']==[.6,.4,.6,.4] and V['v2']==[.4,.6,.4,.6] and s['n']==2 and s['ch']==1 and s['evM']==1 and len(s['ev'])==2 and v['bands']==[0,0,0,0]
    a.evaluate("showTab('scanner');document.querySelector('#ana-watch').scrollIntoView()"); a.wait_for_timeout(400); a.screenshot(path='/tmp/before.png'); print(errs); assert not errs; b.close()

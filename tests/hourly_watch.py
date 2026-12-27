from playwright.sync_api import sync_playwright
import json,datetime as D
src=open('./bm/tipsport.js').read(); html=open('./index.html').read()
now=D.datetime.now(D.timezone.utc); iso=lambda h:(now+D.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:00.000Z')
G={3271:('Counter Strike',[(1,'Spirit','Navi','3',5)]),3133:('Dota 2',[(2,'Spirit','Navi','3',5),(3,'Liquid','OG','2',6)]),50:('League of Legends',[(4,'T1','GenG','5',9)]),51:('Valorant',[(5,'Fnatic','LOUD','3',90)]),52:('eFutbal',[(6,'x','y','1',1)]),53:('Honor of Kings',[(7,'AG','Wolves','7',3)])}
BY={m[0]:m for g in G.values() for m in g[1]}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(viewport={'width':1536,'height':1000}); errs=[]; hits=[]; calls=[]
    J=lambda r,o:r.fulfill(status=200,content_type='application/json',body=json.dumps(o))
    def h(r):
        u=r.request.url
        if 'tipsport.sk' in u:
            if '/v6/sports' in u: return J(r,[{'type':'SUPERSPORT','id':188,'title':'Ešporty','children':[{'type':'SPORT','id':k,'title':v[0]} for k,v in G.items()]}])
            if '/offer/v3/offer' in u:
                k=json.loads(r.request.post_data)['id']; return J(r,{'x':[{'id':m[0],'nameFull':m[1]+' - '+m[2],'dateClosed':iso(m[4])} for m in G[k][1]]})
            if '/matches/' in u:
                m=BY[int(u.split('/matches/')[1].split('?')[0])]; hits.append(m[0])
                return J(r,{'match':{'id':m[0],'nameFull':m[1]+' - '+m[2],'homeParticipants':[{'name':m[1]}],'visitingParticipants':[{'name':m[2]}],'bestOf':m[3],'dateClosed':iso(m[4]),'eventTables':[{'name':'Víťaz zápasu','boxes':[{'name':'','cells':[{'name':m[1],'odd':1.5,'oppNumber':1},{'name':m[2],'odd':2.4,'oppNumber':2}]}]}]}})
            if '/rest/' in u: return J(r,{})
            return r.fulfill(status=200,content_type='text/html; charset=utf-8',body='<body><button id=x>x</button></body>')
        if 'palat-veto.palat-tomas' in u:
            if '/odds/' in u:
                calls.append(u.split('/odds/')[1])
                if 'fixtures' in u:
                    sp=int(u.split('sport=')[1]); return J(r,{'fixtures':[{'id':'g%dx%d'%(sp,i),'t1':'Spirit%d'%i,'t2':'Navi%d'%i,'start':iso(-24*8+24*i)} for i in range(6)]})
                if 'history' in u:
                    sp=int(u.split('history/g')[1].split('x')[0]); o=lambda x:{'players':{'0':[{'createdAt':iso(-24*20),'price':x,'active':True}]}}; W=sp*10+1
                    return J(r,{'bookmakers':{'pinnacle':{'markets':{str(W):{'outcomes':{str(W):o(1.4 if sp==16 else 3.0),str(W+1):o(3.0 if sp==16 else 1.4)}}}}}})
                return J(r,{})
            if '/bm/' in u: return r.fulfill(status=200,content_type='text/javascript; charset=utf-8',body=src)
            if u.split('#')[0].endswith('.dev/'): return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=html)
            return r.fulfill(status=404,body='')
        return r.abort()
    c.route('**/*',h)
    a0=c.new_page(); a0.goto('https://palat-veto.palat-tomas.workers.dev/'); a0.evaluate("()=>anaPut(ANA_WATCH_KEY,true)"); a0.close()
    pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.goto('https://www.tipsport.sk/')
    pg.evaluate("()=>{x.onclick=()=>{const A='https://palat-veto.palat-tomas.workers.dev';const w=window.open(A+'/#wait','_blank');window.__pv={A,w,every:6000};const s=document.createElement('script');s.src=A+'/bm/tipsport.js';document.body.appendChild(s)}}")
    with c.expect_page() as q: pg.click('#x')
    a=q.value; a.on('pageerror',lambda e:errs.append('A '+str(e))); pg.wait_for_timeout(9000)
    print(pg.evaluate("document.body.innerText")[2:]); print('details',hits)
    print(a.evaluate("async()=>(await anaWatchAll('obs')).map(o=>[o.g,o.a,o.b,o.bo])"),'main list',a.evaluate("anaGet(ANA_TIP_KEY).m.length"))
    calls.clear()
    print(a.evaluate('''async(H)=>{window.anaSleep=()=>Promise.resolve();const L=[];for(const g of [16,17])H.forEach((t,i)=>L.push({k:g+'q'+i,id:g+'q'+i,g:g===17?undefined:g,at:Date.parse(t)-36e5,a:'Spirit'+i,b:'Navi'+i,t:Date.parse(t),bo:3,w:[1.5,2.4]}));await anaWatchPut('obs',L);const n=await anaWatchPin();const n2=await anaWatchPin();await anaWatchRender();return [n,n2,(await anaWatchAll('pin')).map(x=>[x.id,x.fx,x.S[0][1]]),anaBetTodo([{t:Date.now()-2.2e8*0+0,key:'w:a'}])]}''',[iso(-24*8+24*i) for i in range(6)]))
    print([x for x in calls if 'fixtures' in x],len(calls)); print(errs); a.evaluate("showTab('scanner');document.querySelector('#ana-watch').scrollIntoView()"); a.wait_for_timeout(500); a.screenshot(path='/tmp/ui7.png'); b.close()

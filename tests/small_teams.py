# small teams: VRS counts only when both teams are listed, an academy is not its main team, bo3.gg names that differ
from playwright.sync_api import sync_playwright
import json
html=open('./index.html').read()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(); errs=[]
    def h(r):
        u=r.request.url
        if u.split('#')[0]=='https://palat-veto.palat-tomas.workers.dev/': return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=html)
        return r.fulfill(status=404,body='') if 'palat-veto' in u else r.abort()
    c.route('**/*',h); pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.goto('https://palat-veto.palat-tomas.workers.dev/')
    v=pg.evaluate('''async()=>{const V={teams:{prestige:{points:877},navijunior:{points:500},fnatic:{points:1200},voidesports:{points:1000}}};
      const f=n=>{const x=vrsFind(V,n);return x?x.points:null};const asked=[];window.bo3Get=async(q)=>{asked.push(decodeURIComponent(q));return {results:[{id:1,name:'EAC',slug:'eac'},{id:2,name:'Fortress',slug:'fortress'}]}};
      const a=await bo3FindTeam('EA Copenhagen'),b=await bo3FindTeam('Fortress Gaming');
      return {vrs:['Prestige Academy','Prestige','Fnatic','Void','NAVI Junior'].map(f),asked,ids:[a.id,b.id],same:[sharpSame('EA Copenhagen','EAC'),sharpSame('Esport Academy Copenhagen','EA Copenhagen'),sharpSame('EAC','OldMix')]}}''')
    print(json.dumps(v)); assert v['vrs']==[None,877,1200,1000,500] and v['ids']==[1,2] and v['asked']==['search?name=EAC','search?name=Fortress'] and v['same']==[True,True,False],v
    w=pg.evaluate('''async()=>{
      const E=(o)=>({format:'BO3',team1:'A',team2:'B',prediction:{map1:'Mirage',map2:'Nuke',decider:'Dust2',steps:[]},...o});
      const br={ok:false,pRaw:0.6,nA:3,nB:40,maps:[{map:'Mirage',p:.55},{map:'Nuke',p:.55},{map:'Dust2',p:.55}]},pl=(ka,kb)=>({a:{k:ka,n:5,r:.5},b:{k:kb,n:6,r:-.5}}),v={a:{points:1000},b:{points:600}};
      const f=o=>{const x=smallTeamChance(E(o));return x?[x.src,+x.p.toFixed(3)]:null};
      const model=[f({bo3Rating:br,bo3Players:pl(4,3)}),f({bo3Rating:br,bo3Players:pl(4,2),vrs:v}),f({bo3Rating:{...br,nA:6}}),f({bo3Rating:br}),f({bo3Rating:{...br,ok:true},bo3Players:pl(5,5)}),f({})];
      window._plr={at:Date.now(),d:{p:{7:['x',.4,20],8:['y',-.2,9]}}};window.bo3Get=async()=>({players:[{id:7},{id:8},{id:9}]});
      const sq=await bo3Squad('t',await playersLoad());
      const m={id:'1',a:'A',b:'B',t:new Date(Date.now()+36e5).toISOString(),bo:3,c:'',w:[1.17,4.24],m1:[1.28,3.14]};
      const sh=(n,fl)=>({flip:fl,markets:{winner:{n,p1Median:fl?.25:.75,sharp:{},best1:fl?4:1.28,best2:fl?1.28:4},map1:{n:3,p1Median:.67,sharp:{},best1:1.1,best2:2}}});
      const C=(o,s,src,x)=>{const r=anaCompute(m,E({id:1,bo3Rating:br,snapshot:o}),false,s,src);return x(r)};
      const pick=r=>[r.pModel,r.over,(r.rows.find(q=>q.key==='w:b')||{}).other||null];
      return {model,sq,calc:[C({p1:.53,probSource:'model'},sh(38,false),'bo3',pick),C({p1:.53,probSource:'model'},sh(38,true),'hltv',pick),C({p1:.61,probSource:'bo3-rating+players'},sh(4,false),'bo3',pick)],
        warn:C({p1:.61,probSource:'bo3-rating+players'},sh(38,false),'bo3',r=>r.warn[1])}}''')
    print(json.dumps(w,ensure_ascii=False)); M=w['model']
    import math; lr=math.log(1.5); sg=lambda z:round(1/(1+math.exp(-z)),3)
    assert M[0]==['bo3-rating+players',sg(.28*lr+.98)] and M[1]==['bo3-rating-few+vrs',sg(.58*lr+.26*math.log(10))] and M[2]==['bo3-rating-few',sg(.75*lr)] and M[3:]==[None,None,None],M
    assert w['sq']['k']==2 and w['sq']['n']==3 and w['sq']['r']==.1
    assert w['calc'][0]==[None,['w:b'],4] and w['calc'][1]==[.53,['w:b'],4] and w['calc'][2]==[.61,[],None],w['calc']
    print(errs); assert not errs; b.close()

# veto logic v4.5: ban % and pick % decide the veto, without them the v4.4 rules stay; scenarios come from the same model
from playwright.sync_api import sync_playwright
import json, sys
MAPS=['Ancient','Anubis','Cache','Dust2','Inferno','Mirage','Nuke']
#        played, wr, pick %, ban %
A=[(12,60,40,5),(2,50,5,80),(0,None,0,95),(9,55,30,20),(7,40,20,40),(10,70,45,10),(6,50,15,35)]
B=[(3,33,5,70),(9,66,50,5),(1,0,0,60),(8,50,25,25),(11,55,35,10),(4,50,10,50),(10,60,40,15)]
def block(k,unit):
    c=lambda x:[('-' if x[k] is None else f'{x[k]}%'),f'{x[0] if unit=="maps" else 10} {unit}']
    return '\n'.join(['Map stats',{1:'Match lineup core winrate, past 3 months, min. 3 maps played',2:'Team pick % of possibilities to pick a map, past 3 months',3:'Team ban % of possibilities to ban a map, past 3 months'}[k],'Win %Pick %Ban %','Alfa','Beta']+[l for m,a,b in zip(MAPS,A,B) for l in c(a)+[m]+c(b)])
W=[[-5.47,.47,-3.59,1.73,5.98,-2.68,1.33,.70],[.80,.63,3.35,-3.50,-2.76,1.19,2.90,-2.0],[-1.55,-.80,-2.64,1.34,2.71,-.94,-1.70,.37]]
def rates(T):
    tot=sum(x[0] for x in T); return [[x[0]/tot,((50 if x[1] is None else x[1])/100*x[0]+2)/(x[0]+4),(x[3]/10+.8)/12,(x[2]/10+.4)/12] for x in T]
def expect(a,b):
    R=[rates(a),rates(b)]; left=list(range(7)); out=[]
    for s in range(6):
        t,o=R[s%2],R[1-s%2]; w=W[s//2]
        m=max(left,key=lambda i:sum(w[2*j]*t[i][j]+w[2*j+1]*o[i][j] for j in range(4))); left.remove(m); out.append(MAPS[m])
    return out+[MAPS[left[0]]]
raw='\n\n'.join([block(1,'maps'),block(2,'possibilities'),block(3,'possibilities')])
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.route('**/*',lambda r:r.continue_() if 'localhost' in r.request.url else r.abort())
    pg.goto('http://localhost:8123/index.html'); pg.wait_for_timeout(1000)
    v=pg.evaluate('''raw=>{const vd=parseVetoStats(raw),mx=()=>buildMatrix(vd.maps,{},{},'Alfa','Beta').matrix,run=(m,f)=>{const v=simulateVeto(m,'Alfa','Beta','BO3',f);return {maps:v.steps.map(s=>s.map),teams:v.steps.map(s=>s.team),txt:v.reasons[4].text}};
      const M=mx(),sc=simulateVetoScenarios(M,'Alfa','Beta',4000,'t1'),old=mx();Object.values(old).forEach(d=>{d.t2.fbRaw=null});const so=simulateVetoScenarios(old,'Alfa','Beta',200,'t1');
      return {ready:veto45Ready(M),a:run(M,'t1'),b:run(M,'t2'),oldReady:veto45Ready(old),old:run(old,'t1'),sc,so,sum:Object.values(sc.mapPick).reduce((x,y)=>x+y,0),dsum:Object.values(sc.mapDecider).reduce((x,y)=>x+y,0),cache:M.Cache.t1}}''',raw)
    ea,eb=expect(A,B),expect(B,A)
    print(v['a']['maps'],'expected',ea); print(v['b']['maps'],'expected',eb); print(v['old']['maps'],v['a']['txt']); print(v['sc']['scenarios'],v['sc']['method'],round(v['sum'],2),round(v['dsum'],2))
    def ok(n,c):
        if not c: errs.append(n)
    ok('t1 first',v['ready'] and v['a']['maps']==ea); ok('t2 first',v['b']['maps']==eb and v['b']['teams'][0]=='Beta'); ok('teams',v['a']['teams'][:6]==['Alfa','Beta']*3)
    ok('fallback',not v['oldReady'] and len(set(v['old']['maps']))==7 and 'wr/conf' in v['so']['method']); ok('raw ban rate kept for a map never played',v['cache']['fbRaw']==95 and v['cache']['fb']==0)
    ok('scenarios',abs(v['sum']-2)<.01 and abs(v['dsum']-1)<.01 and v['sc']['method'].startswith('v4.5') and v['sc']['scenarios'][0]['p']<.6)
    pg.screenshot(path='/tmp/veto.png',full_page=True); t=pg.inner_text('#veto-scen'); ok('page note','37' in t); print(t[:300])
    print(errs); b.close()
sys.exit(1 if errs else 0)

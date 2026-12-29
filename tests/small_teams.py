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
    print(errs); assert not errs; b.close()

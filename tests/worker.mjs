import fs from 'fs';fs.writeFileSync('/tmp/w.mjs',fs.readFileSync('worker.js'));
const w=(await import('/tmp/w.mjs')).default;const C=new Map();globalThis.caches={default:{match:async r=>{const v=C.get(r.url);return v?v.clone():undefined},put:async(r,v)=>{C.set(r.url,v.clone())}}};
let used=100,paid=0,accOk=true;globalThis.fetch=async u=>{u=String(u);if(u.includes('/account'))return accOk?new Response(JSON.stringify({subscriptions:[{is_active:true,request_limit:250,request_count:used}]})):new Response('',{status:500});paid++;return new Response(u.includes('fixtures')?'[]':'{"bookmakerOdds":{}}')};
const t=async(n,p,h={})=>{const r=await w.fetch(new Request('https://x.dev'+p,{headers:h}),{OddsPapi:'k',ASSETS:{fetch:()=>new Response('asset')}},{waitUntil:()=>{}});console.log(n,r.status,(await r.text()).slice(0,90),'paid',paid)};
const H={'X-Palat-Veto':'1','Sec-Fetch-Site':'same-origin'},F='/odds/fixtures?from=2026-12-22&to=2026-12-26';
await t('no header',F);await t('cross-site',F,{...H,'Sec-Fetch-Site':'cross-site'});await t('ok',F,H);await t('cached',F,H);await t('range','/odds/fixtures?from=2026-01-01&to=2026-12-26',H);
used=239;C.delete('https://oddspapi.cache/__account');await t('left 11','/odds/fixture/abcde11',H);used=240;C.delete('https://oddspapi.cache/__account');await t('left 10','/odds/fixture/abcde12',H);await t('cached at floor',F,H);await t('account','/odds/account',H);accOk=false;C.delete('https://oddspapi.cache/__account');await t('acc down','/odds/fixture/abcde13',H);await t('static','/');

accOk=true;used=100;C.clear();await t('dota',F+'&sport=16',H);await t('cs again not mixed',F,H);await t('dota cached',F+'&sport=16',H);await t('soccer refused',F+'&sport=10',H);

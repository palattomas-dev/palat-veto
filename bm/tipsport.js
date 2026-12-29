// CS2 Veto Predictor - Tipsport collector (run from the "Veto Predictor" bookmark on tipsport.sk / tipsport.cz).
// Reads the Counter Strike prematch offer through Tipsport's own REST API in the user's browser session
// (read-only: offer list, match detail and the list of the user's own tickets, nothing is placed or changed) and hands
// it to the app. The tickets stay in the user's browser, the app only uses them to work out the CLV of real bets.
(async () => {
  const PV = window.__pv || {};
  const APP = PV.A || 'https://palat-veto.palat-tomas.workers.dev';
  const cz = /tipsport\.cz$/.test(location.hostname);
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;z-index:2147483647;top:14px;right:14px;max-width:360px;background:#0b1020;color:#e8ecf8;border:1px solid #3d6fff;border-radius:10px;padding:12px 14px;font:12px/1.5 monospace;box-shadow:0 6px 24px rgba(0,0,0,.4)';
  const say = (t) => { box.textContent = 'Veto Predictor: ' + t; };
  document.body.appendChild(box);
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const num = (s) => { const m = String(s || '').replace(',', '.').match(/\d+(\.\d+)?/); return m ? parseFloat(m[0]) : null; };
  const b64 = (s) => btoa(unescape(encodeURIComponent(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  try {
    say(cz ? 'hledám nabídku Counter Strike...' : 'hľadám ponuku Counter Strike...');
    let sportId = 3271;
    try {
      const sp = await fetch('/rest/offer/v6/sports?fromResults=false&withLive=false').then(r => r.json());
      let found = null;
      const walk = (o) => { if (found || !o || typeof o !== 'object') return; if (Array.isArray(o)) { o.forEach(walk); return; }
        if (o.type === 'SPORT' && /^counter[- ]?strike$/i.test(String(o.title || '').trim())) { found = o.id; return; }
        for (const k in o) walk(o[k]); };
      walk(sp);
      if (found) sportId = found;
    } catch (e) { /* keep the default id */ }
    const readList = async (sportId) => {
    const now = Date.now();
    const body = { results: false, highlightAnyTime: false, limit: 200, order: 'DATESTART', dateFrom: now - 2 * 3600e3, dateTo: now + 7 * 864e5,
      type: 'SPORT', id: sportId, matchViewFilters: [], withLive: false };
    const off = await fetch('/rest/offer/v3/offer?limit=200', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    if (!off.ok) throw new Error('offer ' + off.status);
    const oj = await off.json();
    const list = [];
    const seen = new Set();
    const walk = (o) => { if (!o || typeof o !== 'object') return; if (Array.isArray(o)) { o.forEach(walk); return; }
      if (o.id && (o.nameFull || o.name) && o.dateClosed !== undefined && !seen.has(o.id)) { seen.add(o.id); list.push(o); return; }
      for (const k in o) walk(o[k]); };
    walk(oj);
    return list;
    };
    const list = await readList(sportId);
    // no CS2 match on offer: the tickets are still read and handed over
    const readMatches = async (list, quiet) => {
    const out = [], miss = [];
    // number of the user's own tickets per match (the grey "1 tiket" label); the star is inMySelection
    let TC = {};
    if (!quiet) try { const r = await fetch('/rest/betting/v1/match-ticket-count'); if (r.ok) TC = (await r.json()).matchTicketCount || {}; } catch (e) { TC = {}; }
    for (let i = 0; i < list.length; i++) {
      const L = list[i];
      if (!quiet) say(`${i + 1}/${list.length}: ${L.nameFull || L.name}`);
      // the detail of every match is read (all markets are only there, not in the list); up to 3 tries, failures are reported
      let M = null;
      for (let k = 0; k < 3 && !M; k++) {
        if (k) await sleep(800 * k);
        try { const r = await fetch(`/rest/offer/v3/matches/${L.id}?fromResults=false`); if (r.ok) M = (await r.json()).match; } catch (e) { M = null; }
      }
      if (!M) { miss.push(String(L.nameFull || L.name || L.id)); continue; }
      const nm = String(M.nameFull || L.nameFull || '').split(' - ');
      const a = (M.homeParticipants && M.homeParticipants[0] && M.homeParticipants[0].name) || nm[0] || '';
      const b = (M.visitingParticipants && M.visitingParticipants[0] && M.visitingParticipants[0].name) || nm.slice(1).join(' - ') || '';
      const bo = num(M.bestOf || L.bestOf) || 3;
      const comp = (M.competition && (M.competition.name || M.competition)) || (L.competition && (L.competition.name || L.competition)) || '';
      const m = { id: M.id || L.id, a, b, t: M.dateClosed || L.dateClosed, bo, c: typeof comp === 'string' ? comp : '',
        bet: { s: !!(M.inMySelection || L.inMySelection), n: +(TC[M.id || L.id] || 0) || 0 } };
      // every market exactly as listed (rounds, handicaps, pistols too), stored by the app for later backtests
      m.raw = (M.eventTables || []).map(t => [String(t.name || '').trim(), (t.boxes || []).map(x => [String(x.name || '').trim(),
        (x.cells || []).filter(c => c.active !== false && c.odd > 1).map(c => [String(c.name || '').trim(), c.odd, c.oppNumber == null ? null : String(c.oppNumber)])]).filter(x => x[1].length)]).filter(t => t[1].length);
      const pair = (t) => { const cs = (t.boxes || []).flatMap(x => x.cells || []).filter(c => c.active !== false && c.odd > 1);
        const c1 = cs.find(c => String(c.oppNumber) === '1'), c2 = cs.find(c => String(c.oppNumber) === '2');
        return (c1 && c2) ? [c1.odd, c2.odd] : (cs.length === 2 ? [cs[0].odd, cs[1].odd] : null); };
      for (const t of (M.eventTables || [])) {
        const n = String(t.name || '').trim();
        let mm;
        if (/^(víťaz|vítěz) zápasu$/i.test(n)) { const p = pair(t); if (p) m.w = p; }
        else if ((mm = n.match(/^(víťaz|vítěz) (\d)\. mapy$/i))) { const p = pair(t); if (p) m['m' + mm[2]] = p; }
        else if (/^počet m[áa]p v zápase$/i.test(n)) {
          const rows = {};
          (t.boxes || []).flatMap(x => x.cells || []).filter(c => c.active !== false && c.odd > 1).forEach(c => {
            const line = num(c.name); if (line == null) return; const k = String(line); rows[k] = rows[k] || [line, null, null];
            if (/menej|méně|under/i.test(c.name)) rows[k][1] = c.odd; else if (/viac|více|over/i.test(c.name)) rows[k][2] = c.odd; });
          m.tot = Object.values(rows).filter(r => r[1] && r[2]).sort((x, y) => x[0] - y[0]);
        } else if (/^počet vyhran[ýy]ch m[áa]p t[íý]mu$/i.test(n)) {
          m.tm = [];
          (t.boxes || []).forEach((x, bi) => {
            const side = bi === 0 ? 'a' : 'b';
            const rows = {};
            (x.cells || []).filter(c => c.active !== false && c.odd > 1).forEach(c => { const line = num(c.name); if (line == null) return; const k = String(line);
              rows[k] = rows[k] || [side, line, null, null]; if (/menej|méně|under/i.test(c.name)) rows[k][2] = c.odd; else if (/viac|více|over/i.test(c.name)) rows[k][3] = c.odd; });
            Object.values(rows).filter(r => r[2] && r[3]).forEach(r => m.tm.push(r));
          });
        } else if (/^(presný výsledok|přesný výsledek) na mapy$/i.test(n)) {
          m.cs = {};
          (t.boxes || []).flatMap(x => x.cells || []).filter(c => c.active !== false && c.odd > 1 && /^\d:\d$/.test(String(c.name).trim())).forEach(c => { m.cs[String(c.name).trim()] = c.odd; });
        }
      }
      if (m.w) out.push(m); else miss.push(`${a} - ${b}`);
      if (!quiet) await sleep(120);                            // a hidden tab gets its timers once a minute, so the hourly round goes one by one without them
    }
    return { out, miss };
    };
    const { out, miss } = await readMatches(list);
    // the user's own single tickets of the last 60 days (pages of 50 from 1, newest first); not signed in = no tickets
    const tk = [];
    try {
      say(cz ? 'čtu tvoje tikety...' : 'čítam tvoje tikety...');
      const old = Date.now() - 60 * 864e5, had = new Set();
      for (let p = 1, more = true; more && p <= 12; p++) {
        const r = await fetch(`/rest/betting/v3/tickets?page=${p}&prepared=false`);
        if (!r.ok) break;
        const L = (await r.json()).tickets || [];
        let fresh = 0;
        for (const t of L) {
          const at = Date.parse(t.dateInserted), n = String(t.firstOpportunityMatchName || ''), id = at + '|' + n + '|' + ((t.oppNote && t.oppNote.message) || '');
          if (!at || had.has(id)) continue;
          had.add(id); fresh++;
          if (at < old) { more = false; continue; }
          if (t.opportunitiesCount !== 1 || !t.oppNote) continue;
          tk.push({ t: at, n, mk: String(t.oppNote.title || ''), sel: String(t.oppNote.message || ''), o: +t.totalOdd, st: +((t.amountPaid || {}).amount), ret: +((t.amountWon || {}).amount) || 0, s: String(t.status || '') });
        }
        if (!fresh || L.length < 50) break;
        await sleep(200);
      }
    } catch (e) { /* the odds are still handed over */ }
    const payload = { v: 1, src: 'tipsport', host: location.hostname, at: new Date().toISOString(), m: out, miss, tk };
    say((cz ? `hotovo: ${out.length} zápasů, posílám do aplikace...` : `hotovo: ${out.length} zápasov, posielam do aplikácie...`));
    // hand over by postMessage (the app may still be loading, so repeat until it confirms); the URL is the fallback
    let acked = false, watch = false;
    if (PV.w && !PV.w.closed) {
      const onMsg = (ev) => { if (ev.origin === APP && ev.data && ev.data.type === 'palat-veto-ack') { acked = true; watch = !!ev.data.watch; } };
      window.addEventListener('message', onMsg);
      for (let k = 0; k < 50 && !acked && !PV.w.closed; k++) { try { PV.w.postMessage({ type: 'palat-veto-tip', payload }, APP); } catch (e) { /* not loaded yet */ } await sleep(300); }
      window.removeEventListener('message', onMsg);
    }
    // hourly watch (switched on in the app): while this tab stays open, the odds of all esports matches starting within 48 h are read
    // once an hour and handed to the app; when the app is closed, they wait in this browser for the next click
    if (window.__pvWatch) window.__pvWatch();
    if (acked && watch) {
      const EVERY = PV.every || 3600e3, BUF = 'vp_watch_buf', hm = (t) => new Date(t).toLocaleTimeString(cz ? 'cs-CZ' : 'sk-SK', { hour: '2-digit', minute: '2-digit' });
      const load = () => { try { return JSON.parse(localStorage.getItem(BUF) || '[]'); } catch (e) { return []; } };
      const save = (b) => { try { if (b.length) localStorage.setItem(BUF, JSON.stringify(b.slice(-200))); else localStorage.removeItem(BUF); } catch (e) { /* full */ } };
      // every esport on offer that OddsPapi knows too: [its sport id there, name at Tipsport]
      const GAMES = [[16, /^dota/i], [17, /^counter[- ]?strike/i], [18, /^(league of legends|lol\b)/i], [56, /^call of duty/i], [57, /^overwatch/i], [58, /^(tom clancy.*)?rainbow (six|6)/i], [59, /^rocket league/i],
        [60, /^star ?craft/i], [61, /^valorant/i], [62, /^arena of valor/i], [65, /^honor of kings/i], [63, /^king of glory/i], [83, /^mobile legends/i]];
      const readGames = async () => {
        const sp = await fetch('/rest/offer/v6/sports?fromResults=false&withLive=false').then(r => r.json()), found = {};
        const walk = (o) => { if (!o || typeof o !== 'object') return; if (Array.isArray(o)) { o.forEach(walk); return; }
          // not "Counter Strike 1v1", a duel of two players
          if (o.type === 'SPORT') { const n = String(o.title || '').trim(), g = /\d\s*(v|vs|x|na)\s*\d|virtu/i.test(n) ? null : GAMES.find(x => x[1].test(n)); if (g && !found[o.id]) found[o.id] = g[0]; }
          for (const k in o) walk(o[k]); };
        walk(sp);
        return Object.entries(found);
      };
      let last = Date.now(), busy = false, on = true, timer = 0;
      // CS2 best of 3: one more reading about 5 minutes before the start, when the veto is known (asked for by Tom, 28.12.2026)
      const plan = {}, PRE = 6 * 60e3;
      // CS2: the winner odds every 5 minutes in the last 12 hours before the start (asked for by Tom, 29.12.2026). One request for the
      // whole list, no match details, and only while a known match is that close
      const QUICK = PV.quick || 5 * 60e3, SOON = 12 * 3600e3, cs = { ids: [], m: {}, last: Date.now() };
      const stop = (txt) => { on = false; clearInterval(timer); window.__pvWatch = null; if (txt) { say(txt); setTimeout(() => box.remove(), 6000); } else box.remove(); };
      window.__pvWatch = () => stop('');
      const show = (extra) => {
        say((cz ? `sleduji kurzy jednou za hodinu (CS2 posledních 12 hodin před začátkem každých 5 minut), tuhle kartu nech otevřenou. Naposledy ${hm(last)}, další ${hm(last + EVERY)}. ` : `sledujem kurzy raz za hodinu (CS2 posledných 12 hodín pred začiatkom každých 5 minút), túto kartu nechaj otvorenú. Naposledy ${hm(last)}, ďalšie ${hm(last + EVERY)}. `) + (extra || ''));
        const b = document.createElement('button'); b.textContent = cz ? 'vypnout' : 'vypnúť';
        b.style.cssText = 'margin-left:6px;background:none;border:1px solid #3d6fff;border-radius:5px;color:#e8ecf8;font:11px monospace;cursor:pointer';
        b.onclick = () => stop(cz ? 'sledování vypnuto.' : 'sledovanie vypnuté.'); box.appendChild(b);
      };
      const hand = async () => {
        const buf = load();
        if (!buf.length || !PV.w || PV.w.closed) return !buf.length;
        let got = null, ring; const heard = new Promise(r => { ring = r; });
        const on1 = (ev) => { if (ev.origin === APP && ev.data && ev.data.type === 'palat-veto-watch-ack') { got = ev.data; ring(); } };
        window.addEventListener('message', on1);
        for (let k = 0; k < 10 && !got && !PV.w.closed; k++) { try { PV.w.postMessage({ type: 'palat-veto-watch', payload: { src: 'tipsport', s: buf } }, APP); } catch (e) { /* closed */ } await Promise.race([sleep(400), heard]); }
        window.removeEventListener('message', on1);
        if (got) { const have = new Set(buf.map(x => x.at)); save(load().filter(x => !have.has(x.at))); if (got.watch === false) stop(cz ? 'sledování je v aplikaci vypnuté.' : 'sledovanie je v aplikácii vypnuté.'); }
        return !!got;
      };
      const near = (L) => L.filter(x => { const t = Date.parse(x.dateClosed) || +x.dateClosed; return !(t < Date.now()) && !(t > Date.now() + 48 * 3600e3); });
      const round = async () => {
        const at = new Date().toISOString(), all = [];
        let bad = 0;
        const games = await readGames();
        cs.ids = games.filter(x => x[1] === 17).map(x => +x[0]);
        for (const [id, g] of games) {
          try {
            const r = await readMatches(near(await readList(+id)), true);
            r.out.filter(m => m.bo !== 2).forEach(({ id, a, b, t, bo, w, m1, m2, m3, tot }) => all.push({ g, id, a, b, t, bo, w, m1, m2, m3, tot }));   // best of 2 can end in a draw
          } catch (e) { bad++; }
        }
        all.forEach(m => { if (m.g === 17) cs.m[m.id] = { a: m.a, b: m.b, bo: m.bo, t: Date.parse(m.t) }; });
        all.forEach(m => { if (m.g === 17 && m.bo === 3) { const t = Date.parse(m.t); if (!plan[m.id] || plan[m.id].t !== t) plan[m.id] = { id: m.id, nameFull: m.a + ' - ' + m.b, t }; } });
        if (on && all.length) save(load().concat([{ at, m: all }]));
        return { n: all.length, bad };
      };
      const before = async () => {
        const now = Date.now(), due = Object.values(plan).filter(x => !x.done && x.t > now && x.t - now <= PRE);
        for (const id in plan) if (plan[id].t < now - 3600e3) delete plan[id];
        if (!due.length) return;
        const at = new Date().toISOString(), r = await readMatches(due, true), got = [];
        r.out.forEach(m => {
          const x = plan[m.id], t = Date.parse(m.t); if (!x) return;
          if (t - now > PRE + 60e3) { x.t = t; return; }        // put off meanwhile: read again before the new start
          x.done = true;
          got.push({ g: 17, pre: 1, id: m.id, a: m.a, b: m.b, t: m.t, bo: m.bo, w: m.w, m1: m.m1, m2: m.m2, m3: m.m3, tot: m.tot });
        });
        if (on && got.length) { save(load().concat([{ at, m: got }])); await hand(); }
      };
      const quick = async () => {
        const now = Date.now(), soon = (t) => t > now && t - now <= SOON;
        for (const id in cs.m) if (cs.m[id].t < now - 3600e3) delete cs.m[id];
        if (now - cs.last < QUICK || !cs.ids.length || !Object.values(cs.m).some(x => soon(x.t))) return;
        cs.last = now;
        const at = new Date(now).toISOString(), got = [];
        for (const sid of cs.ids) for (const L of await readList(sid)) {
          const x = cs.m[L.id], t = Date.parse(L.dateClosed) || +L.dateClosed; if (!x || !soon(t)) continue;   // a new match waits for the hourly round
          x.t = t;
          const c = ((L.oppRows || [])[0] || {}).oppsTab || [], o = (k) => { const y = c.find(z => z && String(z.type) === k); return y && y.bettingEnabled !== false && y.odd > 1 ? y.odd : null; };
          if (o('1') && o('2')) got.push({ g: 17, q: 1, id: L.id, a: x.a, b: x.b, t: new Date(t).toISOString(), bo: x.bo, w: [o('1'), o('2')] });
        }
        if (on && got.length) { save(load().concat([{ at, m: got }])); await hand(); }
      };
      const tick = async (first) => {
        if (busy || !on) return;
        if (!first && Date.now() - last < EVERY) { busy = true; try { await before(); } catch (e) { /* tried again in a minute */ } try { await quick(); } catch (e) { /* the next one in 5 minutes */ } busy = false; return; }
        busy = true; last = cs.last = Date.now();
        let extra = '';
        try {
          const r = await round();
          extra = (cz ? `Zápasů v esportech: ${r.n}. ` : `Zápasov v esportoch: ${r.n}. `) + (r.bad ? (cz ? 'Část her se nenačetla. ' : 'Časť hier sa nenačítala. ') : '');
          if (on && !(await hand()) && on) extra += cz ? 'Aplikace je zavřená, kurzy počkají tady do dalšího kliknutí na záložku. ' : 'Aplikácia je zatvorená, kurzy počkajú tu do ďalšieho kliknutia na záložku. ';
        } catch (e) { extra = cz ? 'Poslední čtení se nepovedlo. ' : 'Posledné čítanie sa nepodarilo. '; }
        busy = false;
        if (on) show(extra);
      };
      show(); timer = setInterval(tick, Math.min(PV.check || 60e3, EVERY));   // the clock is checked every minute, so a slowed-down background tab keeps the hour
      await tick(true);
      return;
    }
    if (acked && !list.length) { say(cz ? `v nabídce teď není žádný zápas Counter Strike, předány jen tikety: ${tk.length}.` : `v ponuke teraz nie je žiadny zápas Counter Strike, odovzdané len tikety: ${tk.length}.`); setTimeout(() => box.remove(), 6000); return; }
    if (acked) { say(cz ? `${out.length} zápasů je v aplikaci. Teď otevři HLTV a klikni na stejnou záložku.` : `${out.length} zápasov je v aplikácii. Teraz otvor HLTV a klikni na rovnakú záložku.`); setTimeout(() => box.remove(), 6000); return; }
    out.forEach(m => { delete m.raw; });
    delete payload.tk;                                          // tickets never go into the address
    const url = APP + '/#tip=' + b64(JSON.stringify(payload));
    if (PV.w && !PV.w.closed) { PV.w.location.href = url; setTimeout(() => box.remove(), 4000); }
    else location.href = url;
  } catch (e) {
    say((cz ? 'chyba: ' : 'chyba: ') + e.message);
    if (PV.w && !PV.w.closed) { try { PV.w.close(); } catch (x) {} }
  }
})();

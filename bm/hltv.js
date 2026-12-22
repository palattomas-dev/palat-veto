// CS2 Veto Predictor - HLTV collector (run from the "Veto Predictor" bookmark on hltv.org).
// Opened from the app, the page URL carries the list of matches to look for (#palat=...). For each match found on
// hltv.org/matches it reads the match page (map stats, head to head) and the betting analytics page, the same text
// a user would copy by hand, and hands it to the app. Read-only.
(async () => {
  const PV = window.__pv || {};
  const APP = PV.A || 'https://palat-veto.palat-tomas.workers.dev';
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;z-index:2147483647;top:14px;right:14px;max-width:380px;background:#0b1020;color:#e8ecf8;border:1px solid #3d6fff;border-radius:10px;padding:12px 14px;font:12px/1.5 monospace;box-shadow:0 6px 24px rgba(0,0,0,.4);white-space:pre-wrap';
  const say = (t) => { box.textContent = 'Veto Predictor: ' + t; };
  document.body.appendChild(box);
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const b64 = (s) => btoa(unescape(encodeURIComponent(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const unb64 = (s) => decodeURIComponent(escape(atob(s.replace(/-/g, '+').replace(/_/g, '/'))));
  const norm = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
    .replace(/\b(esports?|e-sports|gaming|team|fc|club|agency|clan)\b/g, '').replace(/[^a-z0-9]/g, '');
  const ALIAS = { whitebit: 'wbt', natusvincere: 'navi', natusvincerejunior: 'navijunior', ninjasinpyjamas: 'nip', nicetry: 'nt', gamerlegion: 'gl', themongolz: 'mongolz' };
  const initials = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').split(/[^A-Za-z0-9]+/).filter(Boolean)
    .filter(w => !/^(team|esports?|gaming|club|fc)$/i.test(w)).map(w => w[0]).join('').toLowerCase();
  const same = (x, y) => {
    let a = norm(x), b = norm(y); if (!a || !b) return false;
    a = ALIAS[a] || a; b = ALIAS[b] || b;
    if (a === b) return true;
    if (Math.min(a.length, b.length) >= 3 && (a.includes(b) || b.includes(a))) return true;
    const ia = initials(x), ib = initials(y);
    return (ia.length >= 2 && ia === b) || (ib.length >= 2 && ib === a);
  };
  const anySame = (names, y) => (names || []).some(n => same(n, y));
  try {
    // The app window: the tab the bookmark has just opened, or the app that opened this HLTV page.
    // Ask it for the matches loaded from Tipsport (it may still be loading, so repeat); the URL list is the fallback.
    let want = null, peer = null, acked = false;
    const peers = () => [peer, PV.w, window.opener].filter(p => { try { return p && !p.closed; } catch (e) { return false; } });
    const tell = (msg) => { (peer ? [peer] : peers()).forEach(p => { try { p.postMessage(msg, APP); } catch (e) { /* not loaded yet */ } }); };
    window.addEventListener('message', (ev) => {
      if (ev.origin !== APP || !ev.data) return;
      if (ev.data.type === 'palat-veto-want-list' && Array.isArray(ev.data.want)) { want = ev.data.want; peer = ev.source; }
      if (ev.data.type === 'palat-veto-ready' && !peer) { peer = ev.source; tell({ type: 'palat-veto-want' }); }
      if (ev.data.type === 'palat-veto-ack') acked = true;
    });
    const ask = async (n, on) => { for (let k = 0; k < n && !want && on(); k++) { tell({ type: 'palat-veto-want' }); await sleep(300); } };
    const fromHash = () => { const hm = location.hash.match(/palat=([A-Za-z0-9_-]+)/); if (!want && hm) { try { want = JSON.parse(unb64(hm[1])); } catch (e) { want = null; } } };
    say('čekám na seznam zápasů z aplikace...');
    if (PV.w) { await ask(50, () => peers().length); fromHash(); }
    else {
      if (window.opener) await ask(5, () => peers().length);       // HLTV opened from the app: it answers at once
      fromHash();
      if (!want) {
        // Chrome blocks window.open on hltv.org, an ordinary link is allowed. The app then reports to this page itself.
        const link = document.createElement('a');
        link.href = APP + '/#wait'; link.target = '_blank'; link.rel = 'opener';
        link.textContent = 'Otevřít Veto Predictor'; link.style.cssText = 'color:#7aa2ff;text-decoration:underline;display:block;margin-top:8px';
        document.body.appendChild(link); link.click(); link.remove();
        await ask(20, () => true);
        if (!want && !peer) {
          say('aplikace se sama neotevřela, klikni na odkaz (seznam zápasů z Tipsportu je v ní):'); box.appendChild(link);
          await ask(100, () => !peer);
        }
        if (!want && peer) await ask(30, () => true);
      }
    }
    if (want && !want.length) { say('v aplikaci nejsou žádné nadcházející zápasy z Tipsportu. Klikni nejdřív na záložku na tipsport.sk.'); tell({ type: 'palat-veto-progress', text: 'V aplikaci nejsou žádné nadcházející zápasy z Tipsportu, klikni nejdřív na záložku na tipsport.sk.' }); return; }
    say('čtu seznam zápasů na HLTV...');
    let doc = document;
    if (!document.querySelector('.match-wrapper[data-match-id]')) {
      const html = await fetch('/matches').then(r => r.text());
      doc = new DOMParser().parseFromString(html, 'text/html');
    }
    const L = [...doc.querySelectorAll('.match-wrapper[data-match-id]')].map(w => {
      const a = w.querySelector('a[href*="/matches/"]');
      const tu = w.querySelector('[data-unix]');
      return { id: w.getAttribute('data-match-id'), href: a ? a.getAttribute('href') : null, t: tu ? +tu.getAttribute('data-unix') : 0,
        n: [...w.querySelectorAll('.match-teamname')].map(x => x.textContent.trim()), live: w.getAttribute('live') === 'true' };
    }).filter(x => x.href && x.n.length === 2);
    const jobs = [], notFound = [];
    if (want && want.length) {
      for (const w of want) {
        let best = null, bestScore = -1;
        for (const x of L) {
          const dt = w.t ? Math.abs(x.t - w.t) / 3600e3 : 0;
          const s1 = anySame(w.a, x.n[0]) && anySame(w.b, x.n[1]), s2 = anySame(w.a, x.n[1]) && anySame(w.b, x.n[0]);
          const one = anySame(w.a, x.n[0]) || anySame(w.b, x.n[1]) || anySame(w.a, x.n[1]) || anySame(w.b, x.n[0]);
          let score = -1;
          if ((s1 || s2) && dt <= 30) score = 100 - dt;
          else if (one && dt <= 3) score = 50 - dt;
          if (score > bestScore) { bestScore = score; best = { x, flip: s2 || (!s1 && (anySame(w.a, x.n[1]) || anySame(w.b, x.n[0]))) }; }
        }
        if (best) jobs.push({ q: w.q, x: best.x, flip: best.flip }); else notFound.push(w.a[0] + ' - ' + w.b[0]);
      }
    } else {
      const now = Date.now();
      L.filter(x => !x.live && x.t > now && x.t < now + 30 * 3600e3).slice(0, 20).forEach(x => jobs.push({ q: null, x, flip: false }));
    }
    if (!jobs.length && !want) { say('na HLTV jsem nenašel žádný ze zápasů. Otevři HLTV tlačítkem v aplikaci (záložka Tipsport analýza).'); setTimeout(() => box.remove(), 9000); return; }
    const load = (url) => new Promise((res) => {
      const f = document.createElement('iframe');
      f.style.cssText = 'position:fixed;left:-3000px;top:0;width:1300px;height:2000px;visibility:hidden';
      let done = false;
      const fin = () => { if (done) return; done = true; setTimeout(() => res(f), 2500); };
      f.onload = fin; setTimeout(fin, 20000);
      f.src = url; document.body.appendChild(f);
    });
    const leaves = (r) => [...r.querySelectorAll('*')].filter(e => !e.children.length).map(e => e.textContent.trim()).filter(Boolean);
    const out = [];
    let started = 0;
    const one = async (j) => {
      started++;
      const line = `${started}/${jobs.length}: ${j.x.n.join(' vs ')}`;
      say(line); tell({ type: 'palat-veto-progress', text: 'HLTV ' + line });
      try {
        const f = await load(j.x.href);
        const d = f.contentDocument;
        const T = [...d.querySelectorAll('.teamName')].slice(0, 2).map(x => x.innerText.trim());
        const rows = [...d.querySelectorAll('.map-stats-infobox-maps')];
        const n = Math.floor(rows.length / 3);
        const blk = (a, b) => 'Map stats\n' + T[0] + '\n' + T[1] + '\n' + rows.slice(a, b).map(r => leaves(r).join('\n')).join('\n');
        const ms = n ? [blk(0, n), blk(n, 2 * n), blk(2 * n, 3 * n)].join('\n') : '';
        const hh = d.querySelector('.head-to-head'), hl = d.querySelector('.head-to-head-listing');
        const h2h = (hh ? hh.innerText : '') + '\n' + (hl ? hl.innerText : '');
        const unix = +(d.querySelector('.timeAndEvent .time') || { getAttribute: () => 0 }).getAttribute('data-unix') || j.x.t;
        const fmt = ((d.querySelector('.preformatted-text') || {}).innerText || '').slice(0, 200);
        const an = [...d.querySelectorAll('a')].map(a => a.getAttribute('href')).find(h => /^\/betting\/analytics\/\d+/.test(h || ''));
        f.remove();
        let A = '', odds = '';
        if (an) {
          const g = await load(an);
          const t = g.contentDocument.body.innerText;
          const k = t.indexOf('Analytics summary');
          A = k >= 0 ? t.slice(k, k + 4000) : '';
          const o1 = A.indexOf(' odds\n'), o2 = A.indexOf('Head to head');
          if (o1 > 0 && o2 > o1) odds = A.slice(o1, o2);
          g.remove();
        }
        out.push({ q: j.q, hid: j.x.id, flip: !!j.flip, names: j.x.n, T, ms, h2h, A, odds, unix, fmt, rows: rows.length });
      } catch (e) { out.push({ q: j.q, hid: j.x.id, names: j.x.n, err: String(e && e.message || e) }); }
    };
    // two matches at a time: half the waiting, still gentle on HLTV
    const queue = jobs.slice();
    const worker = async () => { while (queue.length) await one(queue.shift()); };
    await Promise.all([worker(), worker()]);
    const payload = { v: 1, src: 'hltv', at: new Date().toISOString(), m: out, notFound };
    say(`hotovo: ${out.filter(x => !x.err).length}/${jobs.length} zápasů, posílám do aplikace...`);
    acked = false;
    for (let k = 0; k < 20 && !acked && peers().length; k++) { tell({ type: 'palat-veto-hltv', payload }); await sleep(300); }
    if (acked) { say('data jsou v aplikaci, záložku HLTV můžeš zavřít.'); if (window.opener) setTimeout(() => { try { window.close(); } catch (e) {} }, 1500); else setTimeout(() => box.remove(), 6000); return; }
    const url = APP + '/#hltv=' + b64(JSON.stringify(payload));
    if (PV.w && !PV.w.closed) { PV.w.location.href = url; say('data posílám do nové záložky aplikace.'); }
    else location.href = url;
  } catch (e) {
    say('chyba: ' + (e && e.message || e));
  }
})();

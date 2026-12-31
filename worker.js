// Cloudflare Worker for palat-veto: serves the static app and a small read-only proxy to the bo3.gg API.
// The browser cannot call api.bo3.gg directly from this domain (CORS), so the app asks /bo3/... here.
// Only three fixed, read-only lookups are allowed and responses are cached for an hour to keep traffic low.
const BASE = 'https://api.bo3.gg/api/v1';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/bo3/')) return handleBo3(request, url, ctx);
    if (url.pathname.startsWith('/odds/')) return handleOdds(request, url, env, ctx);
    return env.ASSETS.fetch(request);
  }
};

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { 'Content-Type': 'application/json' } });
}

async function handleBo3(request, url, ctx) {
  if (request.method !== 'GET') return json({ error: 'method not allowed' }, 405);
  const p = url.pathname.slice(5);
  let target = null, m;
  if (p === 'search') {
    const name = (url.searchParams.get('name') || '').trim().slice(0, 60);
    if (!name) return json({ error: 'missing name' }, 400);
    target = `${BASE}/filters/teams?page%5Blimit%5D=6&filter%5Bteams.discipline_id%5D%5Beq%5D=1&search_text=${encodeURIComponent(name)}`;
  } else if ((m = p.match(/^team\/([a-z0-9-]{1,80})\/map_pool$/))) {
    const from = url.searchParams.get('from') || '';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(from)) return json({ error: 'bad from date' }, 400);
    const to = url.searchParams.get('to') || '';
    if (to && !/^\d{4}-\d{2}-\d{2}$/.test(to)) return json({ error: 'bad to date' }, 400);
    target = `${BASE}/teams/${m[1]}/map_pool?filter%5Bbegin_at_from%5D=${from}` + (to ? `&filter%5Bbegin_at_to%5D=${to}` : '');
  } else if (p === 'feed') {
    // Global feed of finished CS2 matches, compacted here so the browser downloads ~15 KB per page instead of ~250 KB.
    const off = parseInt(url.searchParams.get('offset') || '0', 10);
    if (!(off >= 0 && off <= 50000)) return json({ error: 'bad offset' }, 400);
    return feed(off, ctx);
  } else if ((m = p.match(/^team-matches\/(\d{1,9})$/))) {
    target = `${BASE}/matches?page%5Blimit%5D=100&sort=-start_date&filter%5Bmatches.status%5D%5Bin%5D=finished&filter%5Bmatches.team_ids%5D%5Boverlap%5D=${m[1]}&filter%5Bmatches.discipline_id%5D%5Beq%5D=1&with=teams`;
  } else if ((m = p.match(/^team\/([a-z0-9-]{1,80})$/))) {
    target = `${BASE}/teams/${m[1]}`;
  } else {
    return json({ error: 'not found' }, 404);
  }
  const cache = caches.default;
  const key = new Request(target);
  const hit = await cache.match(key);
  if (hit) return hit;
  let up;
  try {
    up = await fetch(target, { headers: { 'Accept': 'application/json', 'User-Agent': 'palat-veto personal analytics tool' } });
  } catch (e) {
    return json({ error: 'upstream unreachable' }, 502);
  }
  const body = await up.text();
  const res = new Response(body, { status: up.status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=3600' } });
  if (up.ok) ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}

async function feed(off, ctx) {
  const target = `${BASE}/matches?page%5Blimit%5D=100&page%5Boffset%5D=${off}&sort=-start_date&filter%5Bmatches.status%5D%5Bin%5D=finished&filter%5Bmatches.discipline_id%5D%5Beq%5D=1&with=games,teams`;
  const cache = caches.default;
  const key = new Request(target + '&compact=1');
  const hit = await cache.match(key);
  if (hit) return hit;
  let up;
  try { up = await fetch(target, { headers: { 'Accept': 'application/json', 'User-Agent': 'palat-veto personal analytics tool' } }); }
  catch (e) { return json({ error: 'upstream unreachable' }, 502); }
  if (!up.ok) return json({ error: 'upstream ' + up.status }, up.status);
  const j = await up.json();
  const rows = (j.results || []).filter(m => m.start_date).map(m => {
    const t1 = m.team1 || {}, t2 = m.team2 || {};
    const g = (m.games || []).filter(x => x.winner_clan_score != null)
      .map(x => [x.map_name, x.winner_clan_name, x.winner_clan_score, x.loser_clan_score, x.begin_at, x.loser_clan_name]);
    return [m.id, m.start_date, m.team1_id, m.team2_id, m.winner_team_id, m.bo_type, m.tier, t1.name || null, t2.name || null, t1.rank || null, t2.rank || null, g];
  });
  const res = new Response(JSON.stringify({ rows }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=' + (off === 0 ? 300 : 1800) } });
  ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}


// ── OddsPapi (sharp market reference) ─────────────────────────────────────────────────────────────
// The API key lives only in a Worker secret (ODDSPAPI_KEY, or OddsPapi as named in the dashboard) (Cloudflare dashboard > Workers > palat-veto >
// Settings > Variables and Secrets). The plan has a small monthly call quota, so every upstream answer is
// cached: the fixture list for 30 minutes, one fixture's odds for 3 minutes. The browser only ever gets a
// compact summary (vig-free probabilities), never the key.
const OP_BASE = 'https://api.oddspapi.io/v4';
const OP_SPORT_CS2 = 17;
// esports whose match list can be asked for (?sport=), CS2 is the default
const OP_ESPORTS = [16, 17, 18, 56, 57, 58, 59, 60, 61, 62, 63, 65, 83];
// Quota guard (quota is shared with the Dota tool): /odds/ answers only the app itself (same-origin request with the
// X-Palat-Veto header) and refuses paid calls once OP_FLOOR or fewer calls are left this month.
const OP_FLOOR = 10;
const OP_HIST_BOOKS = ['pinnacle', 'bet365', '1xbet', 'stake', 'kalshi', 'polymarket', 'ggbet', 'betway', 'unibet', 'betano', 'thunderpick'];
const OP_SHARP = ['pinnacle', 'polymarket', 'kalshi'];
const OP_MARKETS = { winner: [171, 171, 172], map1: [1747, 1747, 1748], map2: [1749, 1749, 1750], map3: [1751, 1751, 1752], maps25: [173, 173, 174] };

async function opAccount(key) {
  // /v4/account never uses quota; only the two counters leave the Worker (the response also carries the key).
  let up;
  try { up = await fetch(`${OP_BASE}/account?apiKey=${encodeURIComponent(key)}`, { headers: { 'Accept': 'application/json' } }); }
  catch (e) { return { ok: false, status: 502, error: 'upstream unreachable' }; }
  if (!up.ok) return { ok: false, status: up.status, error: 'upstream ' + up.status };
  const d = await up.json();
  const sub = (d.subscriptions || []).find(x => x.is_active) || (d.subscriptions || [])[0] || {};
  return { ok: true, limit: sub.request_limit ?? null, used: sub.request_count ?? null };
}

// /account allows only about one request per few seconds, so its answer is remembered: paid calls use a state up to
// 5 minutes old (own calls are added to it) and, when /account is refused, one up to an hour old.
const OP_ACC_KEY = 'https://oddspapi.cache/__account';
async function opAccSave(a) {
  const v = { limit: a.limit, used: a.used, at: a.at };
  await caches.default.put(new Request(OP_ACC_KEY), new Response(JSON.stringify(v), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=3600' } }));
}
async function opAccountState(key, maxAgeMs) {
  const hit = await caches.default.match(new Request(OP_ACC_KEY));
  const old = hit ? await hit.json() : null;
  if (old && Date.now() - old.at < maxAgeMs) return { ok: true, ...old };
  let a = null;
  for (let k = 0; k < 3; k++) {
    a = await opAccount(key);
    if (a.ok || a.status !== 429 || old) break;
    await new Promise(r => setTimeout(r, 1500));
  }
  if (a.ok) { a.at = Date.now(); await opAccSave(a); return a; }
  return old ? { ok: true, ...old } : a;
}

async function opFetch(key, path, env, ctx, ttl) {
  const cache = caches.default;
  const cacheKey = new Request('https://oddspapi.cache/' + path);
  const hit = await cache.match(cacheKey);
  if (hit) return { ok: true, data: await hit.json(), cached: true };
  const acc = await opAccountState(key, 300e3);   // free call; without a known state nothing paid is sent
  if (!acc.ok) return { ok: false, status: acc.status, error: 'quota unknown' };
  if (acc.limit != null && acc.used != null && acc.limit - acc.used <= OP_FLOOR) return { ok: false, status: 429, error: 'quota floor' };
  const sep = path.includes('?') ? '&' : '?';
  let up;
  try {
    up = await fetch(`${OP_BASE}/${path}${sep}apiKey=${encodeURIComponent(key)}`, { headers: { 'Accept': 'application/json', 'User-Agent': 'palat-veto personal analytics tool' } });
  } catch (e) {
    return { ok: false, status: 502, error: 'upstream unreachable' };
  }
  if (acc.used != null) await opAccSave({ ...acc, used: acc.used + 1 });
  const text = await up.text();
  if (!up.ok) return { ok: false, status: up.status, error: 'upstream ' + up.status };
  let data;
  try { data = JSON.parse(text); } catch (e) { return { ok: false, status: 502, error: 'upstream sent no JSON' }; }   // never cached
  const res = new Response(text, { headers: { 'Content-Type': 'application/json', 'Cache-Control': `public, max-age=${ttl}` } });
  ctx.waitUntil(cache.put(cacheKey, res));
  return { ok: true, data, cached: false };
}

function opPrice(book, mid, oid) {
  const m = book && book.markets && book.markets[String(mid)];
  const o = m && m.outcomes && m.outcomes[String(oid)];
  const pl = o && o.players && o.players['0'];
  if (!pl || pl.active === false) return null;
  const v = Number(pl.price);
  return v > 1 ? v : null;
}

function opSummary(d) {
  const books = d.bookmakerOdds || {};
  const out = { fixtureId: d.fixtureId, startTime: d.startTime, statusId: d.statusId, markets: {} };
  for (const [key, [mid, o1, o2]] of Object.entries(OP_MARKETS)) {
    const rows = [];
    for (const [name, b] of Object.entries(books)) {
      if (!b || b.suspended) continue;
      const a = opPrice(b, mid, o1), c = opPrice(b, mid, o2);
      if (!a || !c) continue;
      const over = 1 / a + 1 / c;
      if (over < 0.98 || over > 1.25) continue;
      rows.push({ name, a, c, p1: (1 / a) / over });
    }
    if (!rows.length) continue;
    const ps = rows.map(r => r.p1).sort((x, y) => x - y);
    const mid2 = Math.floor(ps.length / 2);
    const median = ps.length % 2 ? ps[mid2] : (ps[mid2 - 1] + ps[mid2]) / 2;
    const sharp = {};
    rows.filter(r => OP_SHARP.includes(r.name)).forEach(r => { sharp[r.name] = { p1: r.p1, odds1: r.a, odds2: r.c }; });
    out.markets[key] = { n: rows.length, p1Median: median, sharp,
      best1: Math.max(...rows.map(r => r.a)), best2: Math.max(...rows.map(r => r.c)) };
  }
  return out;
}

async function handleOdds(request, url, env, ctx) {
  if (request.method !== 'GET') return json({ error: 'method not allowed' }, 405);
  const site = request.headers.get('Sec-Fetch-Site');
  if (request.headers.get('X-Palat-Veto') !== '1' || (site && site !== 'same-origin')) return json({ error: 'forbidden' }, 403);
  const key = env.ODDSPAPI_KEY || env.OddsPapi || env.ODDSPAPI;
  if (!key) return json({ error: 'no key', hint: 'set the ODDSPAPI_KEY secret on the palat-veto Worker' }, 503);
  const p = url.pathname.slice(6);
  let m;
  if (p === 'account') {
    const a = await opAccountState(key, 30e3);
    if (!a.ok) return json({ error: a.error }, a.status);
    return json({ limit: a.limit, used: a.used, floor: OP_FLOOR });
  }
  if (p === 'fixtures') {
    const from = url.searchParams.get('from') || '', to = url.searchParams.get('to') || '';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(from) || !/^\d{4}-\d{2}-\d{2}$/.test(to)) return json({ error: 'bad dates' }, 400);
    const days = (Date.parse(to) - Date.parse(from)) / 864e5;
    if (!(days >= 0 && days <= 14)) return json({ error: 'bad date range' }, 400);
    const sport = url.searchParams.has('sport') ? +url.searchParams.get('sport') : OP_SPORT_CS2;
    if (!OP_ESPORTS.includes(sport)) return json({ error: 'bad sport' }, 400);
    const r = await opFetch(key, `fixtures?sportId=${sport}&from=${from}&to=${to}`, env, ctx, 1800);
    if (!r.ok) return json({ error: r.error }, r.status);
    const list = (Array.isArray(r.data) ? r.data : []).map(f => ({ id: f.fixtureId, start: f.startTime, status: f.statusName,
      hasOdds: f.hasOdds, pinnacle: !!(f.externalProviders && f.externalProviders.pinnacleId), t1: f.participant1Name, t2: f.participant2Name, tour: f.tournamentName }));
    return json({ cached: r.cached, fixtures: list });
  }
  // Price history of a finished fixture: free (never uses the quota), at most 3 bookmakers per call, a few seconds
  // between calls. The body is passed through unparsed (10 ms CPU limit), the app takes the last price before the start.
  if ((m = p.match(/^history\/([A-Za-z0-9]{5,40})$/))) {
    const b = (url.searchParams.get('b') || '').split(',').filter(Boolean);
    if (!b.length || b.length > 3 || b.some(x => !OP_HIST_BOOKS.includes(x))) return json({ error: 'bad bookmakers' }, 400);
    const path = `historical-odds?fixtureId=${m[1]}&bookmakers=${b.join(',')}`, ck = new Request('https://oddspapi.cache/' + path);
    const hit = await caches.default.match(ck);
    if (hit) return new Response(hit.body, { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'X-Cached': '1' } });
    let up;
    try { up = await fetch(`${OP_BASE}/${path}&apiKey=${encodeURIComponent(key)}`, { headers: { 'Accept': 'application/json', 'User-Agent': 'palat-veto personal analytics tool' } }); }
    catch (e) { return json({ error: 'upstream unreachable' }, 502); }
    if (!up.ok) return json({ error: 'upstream ' + up.status }, up.status);
    if (/html/i.test(up.headers.get('Content-Type') || '')) return json({ error: 'upstream sent no JSON' }, 502);
    const [x1, x2] = up.body.tee();
    ctx.waitUntil(caches.default.put(ck, new Response(x2, { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=86400' } })));
    return new Response(x1, { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
  }
  if ((m = p.match(/^fixture\/([A-Za-z0-9]{5,40})$/))) {
    const r = await opFetch(key, `odds?fixtureId=${m[1]}`, env, ctx, 180);
    if (!r.ok) return json({ error: r.error }, r.status);
    return json({ cached: r.cached, ...opSummary(r.data) });
  }
  return json({ error: 'not found' }, 404);
}

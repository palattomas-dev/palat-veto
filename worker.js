// Cloudflare Worker for palat-veto: serves the static app and a small read-only proxy to the bo3.gg API.
// The browser cannot call api.bo3.gg directly from this domain (CORS), so the app asks /bo3/... here.
// Only three fixed, read-only lookups are allowed and responses are cached for an hour to keep traffic low.
const BASE = 'https://api.bo3.gg/api/v1';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/bo3/')) return handleBo3(request, url, ctx);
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

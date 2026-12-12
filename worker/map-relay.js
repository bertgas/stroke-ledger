// Stroke Ledger map relay: a Cloudflare Worker that fetches OpenStreetMap golf data for the app.
// Why: the phone could not get answers from the public Overpass servers directly. This runs on Cloudflare's network instead,
// waits longer, and tries three servers. It only answers the Stroke Ledger site (ALLOW), never stores anything, and passes
// OpenStreetMap data (© OpenStreetMap contributors, ODbL 1.0) through unchanged.
//
// Routes:
//   GET /map?lat=26.077&lon=-80.262   golf holes, greens, fairways, tees, bunkers, water hazards and pond outlines within 2 km
//   GET /geo?q=Pebble%20Beach         the golf course with that name on Nominatim: {"lat":..,"lon":..,"name":..} or 404
//
// Deploy (free plan, once): Cloudflare dashboard -> Workers & Pages -> Create -> Start with Hello World -> Deploy ->
// Edit code -> replace everything with this file -> Deploy. The URL (https://<name>.<you>.workers.dev) goes in MAP_RELAY in index.html.

const ALLOW = ['https://bertgas.github.io'];
const OVPS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter'];
const UA = 'StrokeLedger/1.0 (golf stat tracker; strokeledger@gmail.com)';
const R = 2000;

function query(lat, lon) {
  const c0 = [+lat.toFixed(3), +lon.toFixed(3)], dl = R / 111195, dn = dl / Math.cos(c0[0] * Math.PI / 180);
  const A = `(around:${R},${c0[0].toFixed(3)},${c0[1].toFixed(3)})`;
  const bb = [c0[0] - dl, c0[1] - dn, c0[0] + dl, c0[1] + dn].map(x => x.toFixed(4)).join(',');
  return `[out:json][timeout:60];(way["golf"~"^(hole|green|bunker|fairway|tee|water_hazard|lateral_water_hazard)$"]${A};way["natural"="water"]${A};);out geom(${bb});`;
}

export default {
  async fetch(req) {
    const url = new URL(req.url), origin = req.headers.get('Origin') || '';
    if (!ALLOW.includes(origin)) return new Response('Not allowed', { status: 403 });
    const cors = { 'Access-Control-Allow-Origin': origin, 'Vary': 'Origin' };
    if (req.method === 'OPTIONS') return new Response(null, { headers: { ...cors, 'Access-Control-Allow-Methods': 'GET', 'Access-Control-Max-Age': '86400' } });
    if (req.method !== 'GET') return new Response('GET only', { status: 405, headers: cors });
    const json = (o, status = 200, extra = {}) => new Response(JSON.stringify(o), { status, headers: { ...cors, 'Content-Type': 'application/json', ...extra } });

    if (url.pathname === '/map') {
      const lat = +url.searchParams.get('lat'), lon = +url.searchParams.get('lon');
      if (!(Math.abs(lat) <= 85 && Math.abs(lon) <= 180) || !url.searchParams.get('lat') || !url.searchParams.get('lon')) return json({ error: 'lat and lon needed' }, 400);
      const body = 'data=' + encodeURIComponent(query(lat, lon)), tried = [];
      for (const s of OVPS) {
        const host = new URL(s).host;
        try {
          const r = await fetch(s, { method: 'POST', body, headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': UA }, signal: AbortSignal.timeout(45000) });
          // Only JSON counts: a broken server can answer 200 with an HTML error page. Streamed straight through, unparsed,
          // so it stays far under the free plan's 10 ms CPU limit.
          const ct = r.headers.get('Content-Type') || '';
          if (r.ok && ct.includes('json')) return new Response(r.body, { headers: { ...cors, 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=86400', 'X-Map-Source': host, 'Access-Control-Expose-Headers': 'X-Map-Source' } });
          tried.push(`${host}: ${r.ok ? 'error page' : 'error ' + r.status}`);
        } catch (e) { tried.push(`${host}: ${e && e.name === 'TimeoutError' ? 'no answer in 45 s' : 'unreachable'}`); }
      }
      return json({ error: 'all map servers failed', tried }, 502);
    }

    if (url.pathname === '/geo') {
      const q = (url.searchParams.get('q') || '').slice(0, 120).trim();
      if (!q) return json({ error: 'q needed' }, 400);
      for (const qq of /golf/i.test(q) ? [q] : [q, q + ' golf']) {
        try {
          const r = await fetch('https://nominatim.openstreetmap.org/search?format=jsonv2&limit=8&q=' + encodeURIComponent(qq), { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(10000) });
          if (!r.ok) continue;
          const g = (await r.json()).find(e => e.type === 'golf_course' || (e.category === 'leisure' && /golf/i.test(e.display_name || '')));
          if (g) return json({ lat: +(+g.lat).toFixed(5), lon: +(+g.lon).toFixed(5), name: g.display_name }, 200, { 'Cache-Control': 'public, max-age=2592000' });
        } catch (e) { continue; } // try the next form of the name
      }
      return json({ error: 'not found' }, 404);
    }
    return new Response('Stroke Ledger map relay', { status: 404, headers: cors });
  }
};

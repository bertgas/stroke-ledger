"""Satellite imagery under the hole map: Google Map Tiles API (mocked), only with a key, georeferenced to the OSM outlines.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/gps/run_tests.py ."""
import subprocess, sys, time, pathlib, json, math
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8741', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
LAT0, LON0, M = 26.30, -80.20, 111195.0
def at(n_m, e_m=0.0): return (LAT0 + n_m / M, LON0 + e_m / (M * math.cos(math.radians(LAT0))))
YD = 0.9144
G1 = 400 * YD  # course A hole 1: tee at origin, green center 400 yds north, 30 m square green
def sq(cn, ce, half=15): return [at(cn - half, ce - half), at(cn - half, ce + half), at(cn + half, ce + half), at(cn + half, ce - half), at(cn - half, ce - half)]
def way(i, tags, pts): return {'type': 'way', 'id': i, 'tags': tags, 'geometry': [{'lat': a, 'lon': b} for a, b in pts]}
# Course B 600 m east also has a hole 1 (green 300 yds north of its tee); course A has hole 2 with no green area (line end used).
FIX = {'elements': [way(1, {'golf': 'hole', 'ref': '1'}, [at(0), at(G1)]), way(2, {'golf': 'green'}, sq(G1, 0)),
                    way(3, {'golf': 'hole', 'ref': '1'}, [at(0, 600), at(300 * YD, 600)]), way(4, {'golf': 'green'}, sq(300 * YD, 600)),
                    way(5, {'golf': 'hole', 'ref': '2'}, [at(G1 + 40, 0), at(G1 + 40 + 180 * YD, 0)]),
                    # Map features on hole 1: fairway, tee box, a bunker right at 230-250 yds, water across the line at 340-355 yds
                    way(6, {'golf': 'fairway'}, [at(150 * YD, -18), at(150 * YD, 18), at(G1 - 20, 18), at(G1 - 20, -18), at(150 * YD, -18)]),
                    way(7, {'golf': 'tee'}, sq(0, 0, 6)),
                    way(8, {'golf': 'bunker'}, [at(230 * YD, 20), at(230 * YD, 32), at(250 * YD, 32), at(250 * YD, 20), at(230 * YD, 20)]),
                    {'type': 'relation', 'id': 9, 'tags': {'natural': 'water', 'type': 'multipolygon'}, 'members': [{'type': 'way', 'role': 'outer', 'geometry': [{'lat': a, 'lon': b} for a, b in [at(340 * YD, -150), at(340 * YD, 150), at(355 * YD, 150), at(355 * YD, -150), at(340 * YD, -150)]]}]},
                    way(10, {'golf': 'bunker'}, sq(G1 + 25, 400, 5))]}  # far-off bunker: not on hole 1
calls = []
import base64, re
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
def run(key, sess_status=200):
    tiles, sess, vps = [], [], []
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], service_workers='block',
                         geolocation={'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    J = lambda route, body, st=200: route.fulfill(status=st, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})
    pg.route('https://overpass-api.de/**', lambda r: J(r, FIX))
    pg.route('https://nominatim.openstreetmap.org/**', lambda r: J(r, [{'lat': str(LAT0 + 0.001), 'lon': str(LON0), 'category': 'leisure', 'type': 'golf_course', 'display_name': 'Test GC, Davie, Florida'}]))
    pg.route('**/maps-config.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=f'window.SL_GMAPS_KEY = {json.dumps(key)};'))
    def cs(r):
        if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'content-type', 'Access-Control-Allow-Methods': 'POST'})
        sess.append(json.loads(r.request.post_data or '{}')); J(r, {'session': 'S1', 'expiry': str(int(time.time()) + 14 * 86400)} if sess_status == 200 else {'error': {}}, sess_status)
    pg.route('https://tile.googleapis.com/v1/createSession**', cs)
    pg.route('https://tile.googleapis.com/tile/v1/viewport**', lambda r: (vps.append(r.request.url), J(r, {'copyright': 'Imagery ©2026 TestSat', 'maxZoomRects': [{'maxZoom': 18, 'north': 90, 'south': -90, 'east': 180, 'west': -180}]})))
    pg.route('https://tile.googleapis.com/v1/2dtiles/**', lambda r: (tiles.append(r.request.url), r.fulfill(status=200, content_type='image/png', body=PNG)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8741/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.click('button[data-a=nav][data-v=play]'); pg.fill('#f-course', 'Test GC'); pg.click('button[data-a=start]')
    pg.click('button[data-a=optpanel]'); pg.click('button[data-a=gpson][data-v="1"]'); pg.click('button[data-a=optpanel]')
    pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=10000); pg.wait_for_timeout(600)
    return ctx, pg, errs, tiles, sess, vps

with sync_playwright() as pw:
    br = pw.chromium.launch()
    # ---- No key: the map is unchanged ----
    ctx, pg, errs, tiles, sess, vps = run(None)
    check('No key: outline map only (no imagery, no Satellite button, no Google calls)', pg.locator('.hm-img').count() == 0 and pg.locator('button[data-a=hmsat]').count() == 0 and not sess and not tiles and pg.locator('.hmap .hm-gr').count() >= 1)
    check('No key: no uncaught errors', not errs, '; '.join(errs)); ctx.close()
    # ---- With a key ----
    ctx, pg, errs, tiles, sess, vps = run('TESTKEY')
    n_img = pg.locator('.hmap .hm-img').count(); z = pg.get_attribute('.hm-satg', 'data-z')
    check('Key: satellite tiles drawn under the outlines, at the deepest zoom available (18), 1-90 tiles', 0 < n_img <= 90 and z == '18' and pg.locator('svg.hmap.hm-sat').count() == 1, (n_img, z))
    check('Session asked for satellite, en-US, once; viewport info fetched', len(sess) == 1 and sess[0].get('mapType') == 'satellite' and len(vps) >= 1, (sess, len(vps)))
    order = pg.evaluate("[...document.querySelector('svg.hmap').children].map(e => e.getAttribute('class'))")
    check('Imagery is the bottom layer (outlines and marks on top)', order[0] == 'hm-satg', order[:3])
    t = pg.inner_text('.hmattr')
    check('Google Maps credit and data attribution shown on the map', 'Google Maps' in t and 'Imagery ©2026 TestSat' in t, t)
    pg.wait_for_timeout(300)
    check('Tiles requested with session and key', tiles and all('session=S1' in u and 'key=TESTKEY' in u for u in tiles), tiles[:1])
    # Georeference: the green center's spot inside its tile, run through that tile's transform, lands on the pin.
    geo = pg.evaluate("""(() => { const s = window.__SL_TEST.state, h = s.map.d.h.find(x => x.n === 1), c = h.c, pin = document.querySelector('.hm-pin');
      const z = +document.querySelector('.hm-satg').dataset.z, n = 2 ** z, X = (c[1] + 180) / 360 * n, sn = Math.sin(c[0] * Math.PI / 180), Y = (.5 - Math.log((1 + sn) / (1 - sn)) / (4 * Math.PI)) * n;
      const im = [...document.querySelectorAll('.hm-img')].find(i => i.getAttribute('href').includes('/' + z + '/' + Math.floor(X) + '/' + Math.floor(Y) + '?'));
      if (!im) return null; const m = im.getAttribute('transform').match(/[-\\d.]+/g).map(Number), u = X - Math.floor(X), v = Y - Math.floor(Y);
      return [m[0] * u + m[2] * v + m[4] - +pin.getAttribute('cx'), m[1] * u + m[3] * v + m[5] - +pin.getAttribute('cy')] })()""")
    check('Imagery lines up with the outlines: green center within 0.5 m of the pin', geo is not None and math.hypot(*geo) < 0.5, geo)
    box = pg.locator('svg.hmap').bounding_box(); pg.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); pg.wait_for_timeout(200)
    check('Tap for yardage still works over the imagery', pg.locator('.hmap text.hm-tl').count() == 1 and re.search(r'\d+ yds', pg.inner_text('.hmtap')) is not None)
    pg.click('button[data-a=hmsat]')
    check('Satellite button turns imagery off (outline styling back)', pg.locator('.hm-img').count() == 0 and pg.locator('svg.hmap.hm-sat').count() == 0 and pg.locator('.hmattr').count() == 0)
    pg.reload(); pg.wait_for_timeout(300)
    check('Off choice is kept on the device', pg.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k => (localStorage.getItem(k) || '').includes('satOff'))) || '{}').satOff") is True)
    pg.evaluate("(() => { const s = window.__SL_TEST.state; s.satOff = false; s.mapOpen = false; window.__SL_TEST.render() })()")
    pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap'); pg.wait_for_timeout(600)
    check('Back on after a reload: imagery again, session token reused (no second createSession)', pg.locator('.hm-img').count() > 0 and len(sess) == 1, len(sess))
    check('Key: no uncaught errors', not errs, '; '.join(errs)); ctx.close()
    # ---- Refused key ----
    ctx, pg, errs, tiles, sess, vps = run('BADKEY', 403)
    t = pg.inner_text('.hmpanel')
    check('Refused key: says so, outline map still drawn, no tiles', 'refused the satellite key' in t and pg.locator('.hmap .hm-gr').count() >= 1 and not tiles and pg.locator('.hm-img').count() == 0, t[-300:])
    check('Refused key: no uncaught errors', not errs, '; '.join(errs)); ctx.close()
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

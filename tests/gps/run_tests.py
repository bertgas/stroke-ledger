"""GPS distances: off by default, OpenStreetMap greens (mocked Overpass), ±3-5 yd guard rails, GPS/manual tag per field.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/gps/run_tests.py ."""
import subprocess, sys, time, pathlib, json, math
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8731', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
                    way(5, {'golf': 'hole', 'ref': '2'}, [at(G1 + 40, 0), at(G1 + 40 + 180 * YD, 0)])]}
calls = []
with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    def ovp(route):
        calls.append(route.request.post_data or ''); route.fulfill(status=200, content_type='application/json', body=json.dumps(FIX), headers={'Access-Control-Allow-Origin': '*'})
    pg.route('https://overpass-api.de/**', ovp)
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8731/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); return r.holes[r.cur] })()")
    S = lambda: pg.evaluate('window.__SL_TEST.state')
    def pos(n_m, e_m=0.0, acc=3): a, b = at(n_m, e_m); ctx.set_geolocation({'latitude': a, 'longitude': b, 'accuracy': acc})
    def gps(f):
        pg.click(f'button[data-a=gps][data-v={f}]'); pg.wait_for_function('!window.__SL_TEST.state.gpsBusy && !!window.__SL_TEST.state.gpsMsg', timeout=10000)
        return pg.inner_text('body')

    pg.click('button[data-a=nav][data-v=play]')
    check('GPS distances is off by default on the New round screen', pg.locator('button[data-a=gpson][data-v="0"].on, button[data-a=gpson][data-v="0"][aria-pressed=true]').count() == 1 and not S().get('gpsOn'))
    pg.fill('#f-course', 'Test GC'); pg.click('button[data-a=start]')
    check('Off: no GPS buttons on the hole', pg.locator('button[data-a=gps]').count() == 0)
    pg.click('button[data-a=optpanel]'); pg.click('button[data-a=gpson][data-v="1"]')
    check('Turned on from the hole\'s Optional details picker, with the ±3-5 yd note', S()['gpsOn'] is True and '±3–5 yds' in pg.inner_text('body'))
    pg.click('button[data-a=optpanel]')
    check('On: GPS button on approach distance (par 4), with the ±3-5 yds label', pg.locator('button[data-a=gps][data-v=ap]').count() == 1)

    # Par 4, fairway hit, standing 150 yds short of the green center on the hole line
    pg.click('button[data-a=fw][data-v=H]'); pos(G1 - 150 * YD)
    t = gps('ap'); h = H()
    check('Approach GPS on a par 4 (2nd shot): yards left 150, approach bucket 150-200, both tagged GPS',
          h.get('dl') == 150 and h['ap'] == 'd' and h.get('src') == {'dl': 'g', 'ap': 'g'}, (h.get('dl'), h['ap'], h.get('src')))
    check('...message shows center, front and back (135/165), your accuracy and OSM attribution',
          '150 yds' in t and ('front 133' in t or 'front 134' in t) and ('back 166' in t or 'back 167' in t) and '© OpenStreetMap contributors' in t, t[t.find('to center') - 20:t.find('to center') + 120])
    import re, urllib.parse
    q = urllib.parse.unquote(calls[0]) if calls else ''
    check('...one Overpass request, sending the position rounded to 3 decimals (~100 m)', len(calls) == 1 and re.search(r'around:2500,26\.\d{3},-80\.\d{3}\)', q), q)
    check('...course B\'s hole 1 (600 m east) is ignored: your hole line is the closest', h.get('dl') == 150)
    # Manual tap clears the tag on that field only
    pg.click('button[data-a=ap][data-v=c]'); h = H()
    check('Tapping approach distance by hand clears its GPS tag, keeps yards left tagged', h['ap'] == 'c' and h.get('src') == {'dl': 'g'}, h.get('src'))

    # Guard rails
    pos(G1 - 20 * YD); t = gps('ap'); h = H()
    check('Inside 30 yds: refused with a hand-entry message, nothing changed', 'inside 30 yds' in t and h['ap'] == 'c' and h.get('dl') == 150, (h['ap'], h.get('dl')))
    pos(G1 - 150 * YD, 0, acc=30); t = gps('ap')
    check('Weak fix (±33 yds): refused', 'GPS signal is weak' in t and H()['ap'] == 'c')
    check('Still one Overpass request (map cached on the device)', len(calls) == 1, len(calls))

    # Missed green: chip distance from 45 yds -> 35-55 bucket
    pg.click('button[data-a=gir][data-v=S]'); pos(G1 - 45 * YD); gps('gd'); h = H()
    check('Chip distance GPS: 45 yds -> 35-55 bucket, tagged', h['gd'] == 'd' and h['src'].get('gd') == 'g', (h['gd'], h.get('src')))
    pg.click('button[data-a=gd][data-v=c]')
    check('Manual chip distance clears its tag', 'gd' not in (H().get('src') or {}))

    # Hole 2 has a line but no green area: the line end is used. Hole 3 is not mapped.
    pg.click('button[data-a=gl][data-v=R]'); pg.click('button[data-a=pd][data-v="0:c"]'); pg.click('button[data-a=save]')
    pg.click('button[data-a=fw][data-v=H]'); pos(G1 + 40 + 30 * YD); t = gps('ap')
    check('Hole 2 (no green outline): 150 yds to the end of the hole line, no front/back', H().get('dl') == 150 and 'front' not in t.split('to center')[1][:30], H().get('dl'))
    pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); r.cur = 2; window.__SL_TEST.render() })()")
    pg.click('button[data-a=fw][data-v=H]'); t = gps('ap')
    check('Unmapped hole 3: says so and lists the mapped holes', 'no hole 3 near you' in t and '1, 2' in t, t[:0])
    check('GPS state is not saved to storage (busy/message transient)', 'gpsMsg' not in pg.evaluate("localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith('stroke')) || '') || ''"))
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

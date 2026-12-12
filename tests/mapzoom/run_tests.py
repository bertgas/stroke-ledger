"""Map zoom: two-finger pinch zooms around the fingers, one finger pans once zoomed, a tap still measures at the right spot,
zoom is kept across redraws and reset by "Fit hole" or a new hole; wheel zooms on desktop.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/gps/run_tests.py ."""
import subprocess, sys, time, pathlib, json, math
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8742', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, permissions=['geolocation'], geolocation={'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    def ovp(route):
        calls.append(route.request.post_data or ''); route.fulfill(status=200, content_type='application/json', body=json.dumps(FIX), headers={'Access-Control-Allow-Origin': '*'})
    pg.route('https://overpass-api.de/**', ovp)
    noms = []
    def nom(route):
        noms.append(route.request.url); route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
            body=json.dumps([{'lat': str(LAT0 + 0.001), 'lon': str(LON0), 'category': 'leisure', 'type': 'golf_course', 'display_name': 'Test GC, Davie, Florida'}]))
    pg.route('https://nominatim.openstreetmap.org/**', nom)
    pg.add_init_script("window.__SL_TEST=true;window.__SL_SECS_OPEN=true;window.__SL_RELAY=''"); pg.goto('http://127.0.0.1:8742/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); return r.holes[r.cur] })()")
    S = lambda: pg.evaluate('window.__SL_TEST.state')
    def pos(n_m, e_m=0.0, acc=3): a, b = at(n_m, e_m); ctx.set_geolocation({'latitude': a, 'longitude': b, 'accuracy': acc})
    def gps(f):
        pg.click(f'button[data-a=gps][data-v={f}]'); pg.wait_for_function('!window.__SL_TEST.state.gpsBusy && !!window.__SL_TEST.state.gpsMsg', timeout=10000)
        return pg.inner_text('body')


    pg.click('button[data-a=nav][data-v=play]'); pg.fill('#f-course', 'Test GC'); pg.click('button[data-a=start]')
    pg.click('button[data-a=optpanel]'); pg.click('button[data-a=gpson][data-v="1"]'); pg.click('button[data-a=optpanel]')
    pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=10000); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    pg.wait_for_selector('svg.hmap[viewBox]'); pg.wait_for_timeout(300)
    cdp = ctx.new_cdp_session(pg)
    VB = lambda: [float(v) for v in pg.get_attribute('svg.hmap', 'viewBox').split()]
    box = pg.locator('svg.hmap').bounding_box(); cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    def touch(t, pts): cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})
    v0 = VB()
    check('Map opens unzoomed, no Fit button', pg.locator('button[data-a=hmfit]').count() == 0)
    # Pinch out 2x around a point above centre
    px, py = cx, cy - 80
    touch('touchStart', [(px - 40, py), (px + 40, py)])
    for k in range(1, 9): touch('touchMove', [(px - 40 - 5 * k, py), (px + 40 + 5 * k, py)])
    p_before = None
    touch('touchEnd', []); pg.wait_for_timeout(100); v1 = VB()
    check('Pinch zooms in ~2x', abs(v0[2] / v1[2] - 2) < 0.15, (v0, v1))
    check('Fit hole button shows once zoomed', pg.locator('button[data-a=hmfit]').count() == 1)
    pick0 = (S().get('map') or {}).get('pick')
    check('Pinch is not read as a tap', not pick0, pick0)
    # One finger pan
    touch('touchStart', [(cx, cy)]); [touch('touchMove', [(cx + 6 * k, cy + 4 * k)]) for k in range(1, 11)]; touch('touchEnd', []); pg.wait_for_timeout(100); v2 = VB()
    check('One-finger drag pans when zoomed', abs(v2[0] - v1[0]) > 1 and abs(v2[2] - v1[2]) < 0.01 and not (S().get('map') or {}).get('pick'), (v1, v2))
    # Tap measures at the point under the finger in the zoomed view
    touch('touchStart', [(cx, cy)]); touch('touchEnd', []); pg.wait_for_timeout(200)
    check('Tap still measures when zoomed', bool((S().get('map') or {}).get('pick')))
    v3 = VB(); check('Zoom kept after the tap redraws the map', abs(v3[2] - v2[2]) < 0.01, (v2, v3))
    ctr = pg.evaluate("(()=>{const c=document.querySelector('svg.hmap .hm-tapdot');if(!c)return null;const b=c.getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()")
    # (the map box resizes when the yardage bar appears; tapped at the box centre, so the marker should sit at the new box centre)
    nb = pg.locator('svg.hmap').bounding_box(); ncx, ncy = nb['x'] + nb['width'] / 2, nb['y'] + nb['height'] / 2
    check('Tap marker lands under the finger', ctr is None or (abs(ctr[0] - ncx) < 4 and abs(ctr[1] - ncy) < 4), ctr)
    pg.screenshot(path='/tmp/mapzoom.png')
    pg.click('button[data-a=hmfit]'); v4 = VB()
    check('Fit hole resets the view', abs(v4[2] - v0[2]) < 0.1 and pg.locator('button[data-a=hmfit]').count() == 0, (v0, v4))
    # Can't zoom out past the whole hole, or past 8x
    touch('touchStart', [(cx - 100, cy), (cx + 100, cy)]); touch('touchMove', [(cx - 20, cy), (cx + 20, cy)]); touch('touchEnd', [])
    check('Pinch in at full view stays at full view', abs(VB()[2] - v0[2]) < 0.1)
    touch('touchStart', [(cx - 10, cy), (cx + 10, cy)]); touch('touchMove', [(cx - 180, cy), (cx + 180, cy)]); touch('touchEnd', [])
    pg.wait_for_timeout(300); pg.screenshot(path='/tmp/mapzoom8.png')
    fs = pg.evaluate("(()=>{const t=document.querySelector('svg.hmap text');return t?t.getBoundingClientRect().height:null})()")
    check('Labels keep their on-screen size when zoomed', fs is None or fs < 30, fs)
    check('Zoom capped at 8x', abs(v0[2] / VB()[2] - 8) < 0.05, VB())
    check('View box stays inside the hole', VB()[0] >= -0.01 and VB()[1] >= -0.01 and VB()[0] + VB()[2] <= v0[2] + 0.01 and VB()[1] + VB()[3] <= v0[3] + 0.01, VB())
    check('no uncaught errors', not errs, '; '.join(errs))
    pg.close(); ctx.close()
    # Desktop wheel
    pg = br.new_page(viewport={'width': 1440, 'height': 900}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('https://overpass-api.de/**', ovp); pg.route('https://nominatim.openstreetmap.org/**', nom)
    pg.context.grant_permissions(['geolocation']); pg.context.set_geolocation({'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    pg.add_init_script("window.__SL_TEST=true;window.__SL_RELAY=''"); pg.goto('http://127.0.0.1:8742/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.click('button[data-a=nav][data-v=play]'); pg.fill('#f-course', 'Test GC'); pg.click('button[data-a=start]')
    pg.click('button[data-a=optpanel]'); pg.click('button[data-a=gpson][data-v="1"]'); pg.click('button[data-a=optpanel]')
    pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=10000); pg.wait_for_function('!window.__SL_TEST.state.map.busy'); pg.wait_for_timeout(300)
    w0 = VB(); b = pg.locator('svg.hmap').bounding_box(); pg.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); pg.mouse.wheel(0, -300); pg.wait_for_timeout(300)
    check('Desktop: wheel zooms in', VB()[2] < w0[2] * 0.8, (w0, VB()))
    check('no uncaught errors (desktop)', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

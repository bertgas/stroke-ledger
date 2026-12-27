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
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    def ovp(route):
        calls.append(route.request.post_data or ''); route.fulfill(status=200, content_type='application/json', body=json.dumps(FIX), headers={'Access-Control-Allow-Origin': '*'})
    pg.route('https://overpass-api.de/**', ovp)
    noms = []
    def nom(route):
        noms.append(route.request.url); route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
            body=json.dumps([{'lat': str(LAT0 + 0.001), 'lon': str(LON0), 'category': 'leisure', 'type': 'golf_course', 'display_name': 'Test GC, Davie, Florida'}]))
    pg.route('https://nominatim.openstreetmap.org/**', nom)
    pg.add_init_script("window.__SL_TEST=true;window.__SL_SECS_OPEN=true;window.__SL_RELAY=''"); pg.goto('http://127.0.0.1:8731/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); return r.holes[r.cur] })()")
    S = lambda: pg.evaluate('window.__SL_TEST.state')
    def pos(n_m, e_m=0.0, acc=3): a, b = at(n_m, e_m); ctx.set_geolocation({'latitude': a, 'longitude': b, 'accuracy': acc})
    def gps(f):
        pg.click(f'button[data-a=gps][data-v={f}]'); pg.wait_for_function('!window.__SL_TEST.state.gpsBusy && !!window.__SL_TEST.state.gpsMsg', timeout=10000)
        return pg.inner_text('body')

    pg.click('button[data-a=nav][data-v=play]')
    check('No GPS on/off option on the New round screen', pg.locator('button[data-a=gpson]').count() == 0 and 'GPS distances' not in pg.inner_text('body'))
    pg.fill('#f-course', 'Test GC'); pg.click('button[data-a=start]')
    check('GPS button shows on the hole without turning anything on', pg.locator('button[data-a=gps]').count() >= 1)
    check('GPS always available on the hole: map button and ±3-5 yd note, no toggle', pg.locator('button[data-a=hmap]').count() == 1 and '±3–5 yds' in pg.inner_text('body') and pg.locator('button[data-a=gpson]').count() == 0)
    pg.click('button[data-a=optpanel]'); pg.click('.optsheet .optdone')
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
    check('...one Overpass request, sending the position rounded to 3 decimals (~100 m)', len(calls) == 1 and re.search(r'around:2000,26\.\d{3},-80\.\d{3}\)', q) and '26.302,-80.200' in q and re.search(r'out geom\(26\.2840,-80\.2201,26\.3200,-80\.1799\)', q), q)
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
    # ---- Hole map ----
    pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); r.cur = 0; s.map = null; window.__SL_TEST.render() })()")
    pos(0); pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=10000); t = pg.inner_text('.hmpanel')
    check('Map button opens the hole 1 map: 400 center, front 384, back 416 from the tee', 'Center\n400' in t and ('Front\n383' in t or 'Front\n384' in t) and ('Back\n416' in t or 'Back\n417' in t), t[:200])
    rows = pg.evaluate("[...document.querySelectorAll('.hmhz tbody tr')].map(r => [...r.cells].map(c => c.textContent.trim()))")
    check('Hazards ahead: bunker right 231/252 (along the line to it), water in line 340/355; far bunker not listed',
          rows == [['Bunker', 'right', '231', '252'], ['Water', 'in line', '340', '355']], rows)
    check('Map draws fairway, tee, bunker, water and green', all(pg.locator(c).count() >= 1 for c in ['.hmap .hm-fw', '.hmap .hm-tee', '.hmap .hm-bk', '.hmap .hm-wt', '.hmap .hm-gr', '.hmap .hm-you']))
    box = pg.locator('svg.hmap').bounding_box(); pg.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    tt = pg.inner_text('.hmtap'); import re as _re; nums = [int(x) for x in _re.findall(r'(\d+) yds', tt)]
    check('Tap on the map: yards from you to that spot and from there to the green, adding up to about the hole', len(nums) == 2 and 380 <= nums[0] + nums[1] <= 430 and pg.locator('.hm-tapdot').count() == 1, tt)
    def tap_on(sel):
        pg.evaluate(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})"); bb = pg.locator(sel).bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2)
        return [int(x) for x in _re.findall(r'(\d+) yds', pg.inner_text('.hmtap'))]
    on_pin = tap_on('.hm-pin'); on_tee = tap_on('.hm-tee')
    def wp(): return pg.evaluate("[...document.querySelectorAll('.hmwp b')].map(b => +b.textContent)")
    tap_on('polygon.hm-bk'); w1 = wp(); gb = pg.inner_text('.hmgbar:not(.hmwp)')
    check('Waypoint bar: spot ~240 from the tee, then green front < center < back from the spot (~160 center); top bar stays from the tee', len(w1) == 4 and 230 <= w1[0] <= 255 and w1[1] < w1[2] < w1[3] and 145 <= w1[2] <= 175 and ('Front\n383' in gb or 'Front\n384' in gb), (w1, gb))
    tap_on('.hm-pin'); w2 = wp()
    check('Map label at the tapped spot shows only the distance to it (no "to go")', pg.text_content('.hmap text.hm-tl').strip().isdigit(), pg.text_content('.hmap text.hm-tl'))
    check('...updates on the next tap: on the pin = 400 to the spot, front 0, center 0', len(w2) == 4 and abs(w2[0] - 400) <= 3 and w2[1] == 0 and w2[2] <= 3, w2)
    cols = pg.evaluate("['Front','Center','Back'].map((_, i) => [...document.querySelectorAll('.hmgbar')].map(r => { const b = r.querySelectorAll('.hmc')[i + 1].getBoundingClientRect(); return Math.round(b.left + b.width / 2) }))")
    check('...whole-hole and spot rows line up: Front, Center and Back sit in the same columns (±2 px)', all(len(c) == 2 and abs(c[0] - c[1]) <= 2 for c in cols), cols)
    pg.click('.hmwp button[data-a=hmclear]')
    check('...✕ clears the waypoint bar and the tap marker', pg.locator('.hmwp').count() == 0 and pg.locator('.hm-tapdot').count() == 0)
    check('Tap lands where you tap: on the green center pin = 400 then 0; on the tee box = 0 then 400 (±3)', len(on_pin) == 2 and abs(on_pin[0] - 400) <= 3 and on_pin[1] <= 3 and len(on_tee) == 2 and on_tee[0] <= 3 and abs(on_tee[1] - 400) <= 3, (on_pin, on_tee))
    pg.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); pg.evaluate('scrollTo(0,0)')
    pos(G1 - 150 * YD); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    rows = pg.evaluate("[...document.querySelectorAll('.hmhz tbody tr')].map(r => [...r.cells].map(c => c.textContent.trim()))")
    check('Update my position at 150 out: bunker behind you drops off, water front 90 / carry 105', rows == [['Water', 'in line', '90', '105']], rows)
    pos(0, 3000); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    check('Away from the course (3 km): opens the course anyway, says you are away, measures from the tee', 'away from Test GC' in pg.inner_text('.hmpanel') and pg.locator('.hm-you').count() == 0 and pg.locator('.hm-gr').count() >= 1)
    check('Course location looked up once by name (Nominatim) and saved on the course', len(noms) == 1 and 'Test%20GC' in noms[0] and pg.evaluate("window.__SL_TEST.state.courses[Object.keys(window.__SL_TEST.state.courses).find(k => k.includes('test'))].geo") == [round(LAT0 + 0.001, 5), LON0], (noms, ))
    ctx.set_geolocation({'latitude': 40.715, 'longitude': -74.016, 'accuracy': 5}); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    check('From Manhattan: still opens the course (from the tee), no new lookup', 'away from Test GC' in pg.inner_text('.hmpanel') and len(noms) == 1 and pg.locator('svg.hmap').count() == 1)
    pg.wait_for_timeout(200); mp = tap_on('.hm-pin')
    check('From Manhattan, with another course\'s hole 1 nearby: tapping the pin reads 400 then 0 (tap uses the hole the map draws)', len(mp) == 2 and abs(mp[0] - 400) <= 3 and mp[1] <= 3, mp)
    # ---- Dispersion zone ----
    pos(0); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    dc = pg.evaluate("window.__SL_TEST.hmSpread('D').carry")
    pg.select_option('select[data-hmc]', 'D'); t = pg.inner_text('.hmpanel')
    a = int(_re.search(r'(\d+) yds from (?:you|the tee) to your aim', t).group(1))
    check('Driver zone from the tee: aim placed at the driver carry along the hole', abs(a - dc) <= 1 and pg.locator('.hm-cone ellipse').count() == 2, (a, dc))
    pcs = [int(x) for x in _re.findall(r'(\d+)%', pg.inner_text('.hmpc'))]
    check('...landing split shown and adds to ~100%; estimate source explained', 98 <= sum(pcs) <= 102 and 'Estimate for a' in pg.text_content('.hmpanel') and 'after 8' in pg.text_content('.hmpanel'), (pcs, t[-300:]))
    z0 = pg.evaluate('JSON.stringify(window.__SL_TEST.state.map.cone)')
    on_pin = tap_on('.hm-pin'); t = pg.inner_text('.hmtap'); g_pct = int((_re.search(r'Green (\d+)%', pg.inner_text('.hmpc')) or [0, 0])[1])
    check('Zone on: tapping the green moves the aim there (≈400 from you, ≈0 to go), no separate tap marker, landing split follows',
          len(on_pin) == 2 and abs(on_pin[0] - 400) <= 3 and on_pin[1] <= 3 and 'to your aim' in t and pg.locator('.hm-tapdot').count() == 0 and pg.evaluate('window.__SL_TEST.state.map.cone.moved') and g_pct > 10, (on_pin, t, g_pct))
    zw = pg.evaluate("[...document.querySelectorAll('.hmwp b')].map(b => +b.textContent)")
    check('Zone on: waypoint bar reads Aim from the aim point (≈400, center ≈0), no ✕', len(zw) == 4 and abs(zw[0] - 400) <= 3 and zw[2] <= 3 and 'Aim' in pg.inner_text('.hmwp') and pg.locator('.hmwp button').count() == 0, zw)
    pg.click('button[data-a=hmzreset]')
    w0 = pg.evaluate('window.__SL_TEST.state.map.cone.w')
    check('Club default zone sits on the 2.5-yd grid', w0 % 2.5 == 0, w0)
    pg.click('button[data-a=hmzst][data-v="w:1"]'); pg.click('button[data-a=hmzst][data-v="w:1"]'); pg.click('button[data-a=hmzst][data-v="d:-1"]')
    z = pg.evaluate('window.__SL_TEST.state.map.cone')
    check('+ / − steppers move width and depth in 2.5-yd steps, offer Reset; no sliders', z['w'] == w0 + 5 and z['man'] and pg.locator('button[data-a=hmzreset]').count() == 1 and pg.locator('.hmpanel input[type=range]').count() == 0 and ('±%g' % (w0 + 5)) in pg.inner_text('.hmpanel'), (w0, z))
    pg.click('button[data-a=hmzreset]')
    check('Reset returns to the club spread', pg.evaluate('JSON.stringify(window.__SL_TEST.state.map.cone)') == z0 and pg.locator('button[data-a=hmzreset]').count() == 0)
    pg.evaluate("document.querySelector('.hm-cone ellipse.hm-z1').scrollIntoView({block: 'center'})"); pg.wait_for_timeout(150)
    b = pg.locator('.hm-cone ellipse.hm-z1').bounding_box(); cx, cy = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
    x_before = pg.evaluate("(() => { const m = window.__SL_TEST.state.map, r = window.__SL_TEST.state.rounds.find(r => r.id === window.__SL_TEST.state.activeId), T = window.__SL_TEST, h = T.hmHole(r, m); return T.hmFrame(h).to(m.cone.aim)[0] })()")
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 25, cy - 10, steps=6); pg.mouse.move(cx + 50, cy - 20, steps=6); pg.mouse.up(); pg.wait_for_timeout(150)
    x_after = pg.evaluate("(() => { const m = window.__SL_TEST.state.map, r = window.__SL_TEST.state.rounds.find(r => r.id === window.__SL_TEST.state.activeId), T = window.__SL_TEST, h = T.hmHole(r, m); return T.hmFrame(h).to(m.cone.aim)[0] })()")
    check('Dragging the zone right moves the aim right of the hole line; no stray tap yardage', x_after > x_before + 10 and pg.locator('.hm-tapdot').count() == 0, (x_before, x_after))
    # From 150 out: aim in the water vs at the green
    pos(G1 - 150 * YD); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    pg.select_option('select[data-hmc]', '8i')
    def aim_at(n_m): pg.evaluate(f"(() => {{ window.__SL_TEST.state.map.cone.aim = [{at(n_m)[0]}, {at(n_m)[1]}]; window.__SL_TEST.render() }})()")
    aim_at(347 * YD); w = int((_re.search(r'Water (\d+)%', pg.inner_text('.hmpc')) or [0, 0])[1])
    aim_at(G1); t2 = pg.inner_text('.hmpc'); g = int((_re.search(r'Green (\d+)%', t2) or [0, 0])[1]); w2 = int((_re.search(r'Water (\d+)%', t2) or [0, 0])[1])
    check('Aiming into the pond shows mostly water; aiming at the green shows more green and less water', w > 50 and g > 20 and w2 < w, (w, g, w2, t2))
    # Logged dispersion: 8 approach shots with the 8-iron, average 6 R and 4 short
    pg.evaluate("""(() => { const T = window.__SL_TEST, s = T.state; const old = { id: 'old', date: '2026-11-01', course: 'Old', nHoles: 18, cur: 0, finished: true,
      holes: [-3, 1, 9, 12, 4, 8, 6, 11].map((x, i) => Object.assign(T.newHole(4), { done: true, ac: '8i', xA: x, yA: [-8, -2, -6, 0, -4, -7, -1, -4][i] })).concat(Array.from({ length: 10 }, () => T.newHole(4))) };
      s.rounds.push(old); s.map.cone = null; T.render() })()""")
    pg.select_option('select[data-hmc]', '8i'); t = pg.inner_text('.hmpanel'); cz = pg.evaluate('window.__SL_TEST.state.map.cone')
    t = pg.text_content('.hmpanel')
    check('8 logged 8-iron shots: zone uses them, centered on the aim; average miss in words', 'From your 8 logged shots' in t and 'average miss is 6 yds right, 4 yds short' in t and 'aim 6 yds left' in t and cz['w'] == 10 and cz['d'] == 5, (t[-400:], cz))
    # Every club in the bag, with a strong left miss logged for each: the zone's center is the aim point on screen
    pg.evaluate("""(() => { const T = window.__SL_TEST, s = T.state, ks = [...document.querySelectorAll('select[data-hmc] option')].map(o => o.value).filter(Boolean);
      ks.forEach((k, j) => s.rounds.push({ id: 'z' + j, date: '2026-11-02', course: 'Z', nHoles: 18, cur: 0, finished: true, holes: Array.from({ length: 18 }, (_, i) => Object.assign(T.newHole(4), i < 9 ? (j < 3 ? { done: true, tc: k, xT: -20 + i % 3 * 5 } : { done: true, ac: k, xA: -20 + i % 3 * 5, yA: -9 }) : {})) })) })()""")
    off = pg.evaluate("""(() => { const sel = () => document.querySelector('select[data-hmc]'), out = []; [...sel().options].map(o => o.value).filter(Boolean).forEach(k => { const s = sel(); s.value = k; s.dispatchEvent(new Event('change', { bubbles: true }));
      const c = q => { const b = document.querySelector(q).getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2] }, z = c('.hm-z2'), a = c('.hm-aimpt'); out.push([k, Math.hypot(z[0] - a[0], z[1] - a[1])]) }); return out })()""")
    check('Every club: zone centered on the aim point', len(off) >= 10 and all(d < 0.6 for _, d in off), off)
    pg.evaluate("window.__SL_TEST.state.rounds = window.__SL_TEST.state.rounds.filter(r => !/^z/.test(r.id))"); pg.select_option('select[data-hmc]', '8i')
    check('Map is full screen: fixed overlay covering the viewport, page scroll locked', pg.evaluate("(() => { const e = document.querySelector('.hmfull'), b = e && e.getBoundingClientRect(); return !!e && getComputedStyle(e).position === 'fixed' && b.top <= 0 && b.height >= innerHeight - 1 && document.body.classList.contains('hmlock') })()"))
    pg.click('button[data-a=hmhole][data-v="1"]')
    check('Next-hole arrow in the map moves to hole 2 and keeps the map open', pg.evaluate("window.__SL_TEST.state.rounds.find(r => r.id === window.__SL_TEST.state.activeId).cur") == 1 and 'Hole 2' in pg.inner_text('.hmtop') and pg.locator('svg.hmap').count() == 1)
    pg.click('button[data-a=hmhole][data-v="-1"]')
    pg.click('.hmx')
    check('Back to the hole closes the map', pg.locator('svg.hmap').count() == 0 and pg.locator('button[data-a=gps][data-v=ap]').count() == 1)
    pg.click('button[data-a=optpanel]')
    check('No GPS toggle in Optional details; Map button stays', pg.locator('button[data-a=gpson]').count() == 0 and pg.locator('button[data-a=hmap]').count() == 1)
    pg.click('button[data-a=optpanel]')
    check('GPS state is not saved to storage (busy/message transient)', 'gpsMsg' not in pg.evaluate("localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith('stroke')) || '') || ''"))
    # Main Overpass server busy: the first mirror answers
    mir = []
    pg.route('https://overpass-api.de/**', lambda r: r.fulfill(status=504, body='busy', headers={'Access-Control-Allow-Origin': '*'}))
    pg.route('https://maps.mail.ru/**', lambda r: (mir.append(1), r.fulfill(status=200, content_type='application/json', body=json.dumps(FIX), headers={'Access-Control-Allow-Origin': '*'})))
    pg.evaluate("localStorage.removeItem('sl-osm-v2'); window.__SL_TEST.state.map = null; window.__SL_TEST.state.mapOpen = false; window.__SL_TEST.render()")
    pos(0); pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=15000)
    check('Main map server returns 504: the mirror is used and the map opens', len(mir) == 1)
    # Every Overpass server failing: the error names each one
    for u in ['https://overpass-api.de/**', 'https://maps.mail.ru/**', 'https://maps.mail.ru/**']:
        pg.unroute(u); pg.route(u, lambda r: r.abort())
    pg.evaluate("localStorage.removeItem('sl-osm-v2'); window.__SL_TEST.state.map = null; window.__SL_TEST.state.mapOpen = false; window.__SL_TEST.render()")
    pg.click('button[data-a=hmap]'); pg.wait_for_function('window.__SL_TEST.state.map && !window.__SL_TEST.state.map.busy', timeout=15000); t = pg.inner_text('.hmpanel')
    check('All map servers down: error lists each server and suggests the published list', all(h in t for h in ['overpass-api.de', 'maps.mail.ru']) and 'published list' in t, t)
    # Published copy (maps/index.json) covers the course: opens with every server down
    pg.route('http://127.0.0.1:8731/maps/index.json*', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps([{'slug': 'test', 'name': 'Test', 'lat': LAT0, 'lon': LON0, 'file': 'test.json', 'holes': [1, 2], 'features': 9, 't': '2026-12-11'}])))
    pg.route('http://127.0.0.1:8731/maps/test.json', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(FIX)))
    pg.click('.hmx'); pg.reload(); pg.wait_for_timeout(300)
    if pg.locator('button[data-a=hmap]').count() == 0: pg.click('button[data-a=nav][data-v=play]')
    n0 = len(noms); pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=15000)
    check('Published map for "Test GC" (name match): opens with all servers down, no name lookup', pg.locator('.hm-gr').count() >= 1 and len(noms) == n0)
    # Touch phone: a finger tap (touch + pointer events) with a zone on moves the aim; a tap with no zone measures
    # Yards left by GPS as the last open answer: Driving folds like a typed number (no __SL_SECS_OPEN here, so sections really fold)
    fctx = br.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'latitude': at(G1 - 150 * YD)[0], 'longitude': at(G1 - 150 * YD)[1], 'accuracy': 3})
    fp = fctx.new_page(); fp.route('https://overpass-api.de/**', ovp); fp.add_init_script('window.__SL_TEST=true'); fp.goto('http://127.0.0.1:8731/')
    fp.evaluate("""() => { const T = window.__SL_TEST, s = T.state; s.view = 'play'; s.entryMode = 'all'; s.entryHide = null; s.rounds = [{id: 'gf', date: '2026-12-27', course: 'C', nHoles: 18, yds: Array(18).fill(400), holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}]; s.activeId = 'gf'; T.render() }""")
    fp.click('.hsec[data-sec=drv] .sech'); fp.click('.hsec [data-a=fw][data-v=H]'); fp.click('.optfo[data-v=drv]'); fp.click('.hsec [data-a=stk][data-v="T:S"]'); fp.click('.hsec [data-a=gps][data-v=dl]')
    fp.wait_for_function('!window.__SL_TEST.state.gpsBusy && !!window.__SL_TEST.state.gpsMsg', timeout=10000); fp.wait_for_timeout(2600)
    fo = fp.evaluate("[...document.querySelectorAll('.hsec:not(.shut)')].map(e => e.dataset.sec)"); fd = fp.evaluate("window.__SL_TEST.state.rounds[0].holes[0].dl")
    check('Yards left by GPS finishes Driving: it folds and Approach opens', fd == 150 and fo == ['app'], (fd, fo)); fctx.close()
    mctx = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, permissions=['geolocation'], geolocation={'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    mp_ = mctx.new_page(); mp_.on('pageerror', lambda e: errs.append(str(e)))
    mp_.route('https://overpass-api.de/**', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(FIX), headers={'Access-Control-Allow-Origin': '*'}))
    mp_.route('https://nominatim.openstreetmap.org/**', lambda r: r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps([{'lat': str(LAT0), 'lon': str(LON0), 'category': 'leisure', 'type': 'golf_course', 'display_name': 'Test GC'}])))
    mp_.add_init_script("window.__SL_TEST=true;window.__SL_SECS_OPEN=true;window.__SL_RELAY=''"); mp_.goto('http://127.0.0.1:8731/'); mp_.evaluate('localStorage.clear()'); mp_.reload()
    mp_.tap('button[data-a=nav][data-v=play]'); mp_.fill('#f-course', 'Test GC'); mp_.tap('button[data-a=start]')
    mp_.tap('button[data-a=hmap]'); mp_.wait_for_selector('svg.hmap', timeout=10000); mp_.wait_for_function('!window.__SL_TEST.state.map.busy'); mp_.wait_for_timeout(200)
    bb = mp_.locator('.hm-pin').bounding_box(); mp_.touchscreen.tap(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); mp_.wait_for_timeout(200)
    tt = mp_.inner_text('.hmtap'); nn = [int(x) for x in _re.findall(r'(\d+) yds', tt)]
    check('Touch: finger tap on the green with no zone measures 400 then 0', len(nn) == 2 and abs(nn[0] - 400) <= 3 and nn[1] <= 3, tt)
    mp_.select_option('select[data-hmc]', '7i'); a0 = mp_.evaluate('window.__SL_TEST.state.map.cone.aim')
    bb = mp_.locator('.hm-pin').bounding_box(); mp_.touchscreen.tap(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); mp_.wait_for_timeout(200)
    tt = mp_.inner_text('.hmtap'); nn = [int(x) for x in _re.findall(r'(\d+) yds', tt)]
    check('Touch: zone starts at the 7-iron carry, then a finger tap on the green moves the aim there', a0 != mp_.evaluate('window.__SL_TEST.state.map.cone.aim') and 'to your aim' in tt and len(nn) == 2 and abs(nn[0] - 400) <= 3 and nn[1] <= 3, (tt, a0))
    mctx.close()
    # Map relay set: used first, public servers not needed
    rctx = br.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], geolocation={'latitude': 40.715, 'longitude': -74.016, 'accuracy': 5})
    rp = rctx.new_page(); rp.on('pageerror', lambda e: errs.append(str(e))); rel = []
    for u in ['https://overpass-api.de/**', 'https://maps.mail.ru/**', 'https://maps.mail.ru/**', 'https://nominatim.openstreetmap.org/**']: rp.route(u, lambda r: r.abort())
    def relay(route):
        rel.append(route.request.url); u = route.request.url
        body = json.dumps({'lat': LAT0, 'lon': LON0, 'name': 'Relay GC'}) if '/geo?' in u else json.dumps(FIX)
        route.fulfill(status=200, content_type='application/json', body=body, headers={'Access-Control-Allow-Origin': '*'})
    rp.route('https://relay.test/**', relay)
    rp.add_init_script("window.__SL_TEST=true;window.__SL_SECS_OPEN=true;window.__SL_RELAY='https://relay.test'"); rp.goto('http://127.0.0.1:8731/'); rp.evaluate('localStorage.clear()'); rp.reload()
    rp.click('button[data-a=nav][data-v=play]'); rp.fill('#f-course', 'Relay GC'); rp.click('button[data-a=start]')
    rp.click('button[data-a=hmap]'); rp.wait_for_selector('svg.hmap', timeout=15000)
    check('Relay set, public servers down: course found and map loaded through the relay (position rounded)', any('/geo?q=Relay%20GC' in u for u in rel) and any(_re.search(r'/map\?lat=26\.300&lon=-80\.200$', u) for u in rel) and rp.locator('.hm-gr').count() >= 1, rel)
    rctx.close()
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

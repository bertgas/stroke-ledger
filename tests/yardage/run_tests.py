"""Hole yardage correction on the hole screen, and the hole map placing its tee from that yardage (moved, never scaled).
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/gps/run_tests.py ."""
import subprocess, sys, time, pathlib, json, math
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8751', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
import re
with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, permissions=['geolocation'], service_workers='block', geolocation={'latitude': LAT0, 'longitude': LON0, 'accuracy': 3})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    J = lambda route, body: route.fulfill(status=200, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})
    pg.route('https://overpass-api.de/**', lambda r: J(r, FIX))
    pg.route('https://nominatim.openstreetmap.org/**', lambda r: J(r, [{'lat': str(LAT0 + 0.001), 'lon': str(LON0), 'category': 'leisure', 'type': 'golf_course', 'display_name': 'Test GC, Davie, Florida'}]))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8751/'); pg.evaluate('localStorage.clear()'); pg.reload()
    def pos(n_m, e_m=0.0): a, b = at(n_m, e_m); ctx.set_geolocation({'latitude': a, 'longitude': b, 'accuracy': 3})
    S = lambda js: pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); return " + js + " })()")
    pg.click('button[data-a=nav][data-v=play]'); pg.fill('#f-course', 'Test GC'); pg.click('button[data-a=start]')
    # A scorecard pulled in at 400 for hole 1 (White tees), saved on the course too.
    pg.evaluate("""(() => { const s = window.__SL_TEST.state, r = s.rounds.find(r => r.id === s.activeId); r.yds = Array(18).fill(380); r.yds[0] = 400; r.tee = 'White';
      const k = Object.keys(s.courses).find(k => s.courses[k].name === 'Test GC') || 'test gc'; s.courses[k] = Object.assign(s.courses[k] || {name: 'Test GC', pars: []}, {tees: {White: {rating: 70, slope: 120, yds: r.yds.slice()}}}); window.__SL_TEST.render() })()""")
    check('Hole header shows the card yardage as a tappable correction', pg.locator('button.ydbtn').count() == 1 and '400 yds' in pg.inner_text('button.ydbtn'))
    def setyd(v):
        pg.click('button.ydbtn'); pg.fill('[data-yded]', str(v)); pg.press('[data-yded]', 'Enter'); pg.wait_for_timeout(150)
    setyd(380)
    check('Corrected to 380: round yardage, original kept, marked edited', S('[r.yds[0], r.ydsOrig[0]]') == [380, 400] and 'edited' in pg.inner_text('button.ydbtn'), S('[r.yds[0], r.ydsOrig && r.ydsOrig[0]]'))
    check('Saved course scorecard for that tee updated (next round starts right)', S("Object.values(s.courses).find(c => c.name === 'Test GC').tees.White.yds[0]") == 380)
    check('Not marked as a typed hole length (still card yardage)', not S('r.ydsMan && r.ydsMan[0]'))
    pg.click('button.ydbtn'); pg.fill('[data-yded]', '9999'); pg.click('.ydedit button[data-a=ydedit]'); pg.wait_for_timeout(150)
    check('Out-of-range entry ignored; Done closes the editor without reopening it', S('r.yds[0]') == 380 and pg.locator('[data-yded]').count() == 0 and pg.locator('button.ydbtn').count() == 1)
    # Map: open at the tee to load, then step off the course so distances are from the tee.
    pg.click('button[data-a=optpanel]'); pg.click('button[data-a=gpson][data-v="1"]'); pg.click('button[data-a=optpanel]')
    pos(0); pg.click('button[data-a=hmap]'); pg.wait_for_selector('svg.hmap', timeout=10000)
    pos(0, 3000); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    cen = lambda: int(re.search(r'Center\n(\d+)', pg.inner_text('.hmgbar')).group(1))
    t = pg.inner_text('.hmpanel')
    check('Card 380 vs mapped 400: tee moved up 20, center from the tee reads 380', abs(cen() - 380) <= 1 and 'tee moved up 20' in t and pg.locator('.hm-ctee').count() == 1, (cen(), t[-400:]))
    def card(v): S(f'(r.yds[0] = {v}, window.__SL_TEST.render())'); pg.wait_for_timeout(100)
    card(430); t = pg.inner_text('.hmpanel')
    check('Card 430: tee moved back 30 along the first segment, center reads 430', abs(cen() - 430) <= 1 and 'tee moved back 30' in t, cen())
    card(600); t = pg.inner_text('.hmpanel')
    check('Card 600 (200 off): treated as a mapping problem, mapped tee kept (400), says so', abs(cen() - 400) <= 1 and 'may be off' in t and pg.locator('.hm-ctee').count() == 0, cen())
    card(400)
    check('Card matches the map: no note, no moved tee', abs(cen() - 400) <= 1 and 'Tee placed' not in pg.inner_text('.hmpanel') and pg.locator('.hm-ctee').count() == 0)
    card(380); pos(G1 - 150 * YD); pg.click('button[data-a=hmapgo]'); pg.wait_for_function('!window.__SL_TEST.state.map.busy')
    check('On the hole: distance from you stays measured (150), not adjusted by the card', abs(cen() - 150) <= 1, cen())
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

"""Shot shape / dispersion that contradict the fairway or approach result are flagged (never blocking).
Usage from the repo root: python3 tests/conflicts/run_tests.py ."""
import subprocess, sys, time, pathlib, json
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8751', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8751/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state; s.entryMode = 'all'; s.entryHide = null; s.hand = 'R';
      s.rounds = [{id: 'c', date: '2026-12-09', course: 'Conflict CC', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
      s.activeId = 'c'; T.act('opthide', '*all'); T.act('nav', 'play') }""")
    def cf(u, h):
        return pg.evaluate("(a) => { const T = window.__SL_TEST, h = Object.assign(T.newHole(4), a[1]); return T.shotConflicts(h, a[0]).length }", [u, h])
    # Tee shot
    check('Missed right, started left and curved left (straight intent): flag', cf('T', {'fw': 'R', 'iT': 'st', 'lT': 'L', 'oT': 'CL'}) == 1)
    check('Missed right, started right, as intended: no flag', cf('T', {'fw': 'R', 'iT': 'st', 'lT': 'R', 'oT': 'Y'}) == 0)
    check('Missed right, on line and as intended: flag (says on target)', cf('T', {'fw': 'R', 'iT': 'st', 'lT': 'O', 'oT': 'Y'}) == 1)
    check('Start and curve opposite ways: net unknown, no flag', cf('T', {'fw': 'R', 'iT': 'st', 'lT': 'L', 'oT': 'CR'}) == 0)
    check('Righty over-draw from on line = finishes left: flag vs missed right', cf('T', {'fw': 'R', 'iT': 'dr', 'lT': 'O', 'oT': 'O'}) == 1)
    check('Righty double-cross draw = finishes right: no flag vs missed right', cf('T', {'fw': 'R', 'iT': 'dr', 'lT': 'O', 'oT': 'X'}) == 0)
    check('Fairway hit never conflicts', cf('T', {'fw': 'H', 'iT': 'st', 'lT': 'L', 'oT': 'CL', 'xT': -20}) == 0)
    check('Missed left, dispersion 15 right: flag', cf('T', {'fw': 'L', 'xT': 15}) == 1)
    check('Missed left, dispersion side Left (no yards yet): no flag', cf('T', {'fw': 'L', 'dside': {'xT': 'L'}}) == 0)
    check('Missed left, dispersion on target: flag', cf('T', {'fw': 'L', 'xT': 0}) == 1)
    check('Shape left vs dispersion right: flag even with the fairway hit', cf('T', {'fw': 'H', 'iT': 'st', 'lT': 'L', 'oT': 'Y', 'xT': 10}) == 1)
    # Approach
    check('Approach short-right, dispersion long: flag', cf('A', {'gir': 'SR', 'yA': 12, 'xA': 8}) == 1)
    check('Approach short-right, dispersion short and right: no flag', cf('A', {'gir': 'SR', 'yA': -12, 'xA': 8}) == 0)
    check('Approach left, shape finishes right: flag', cf('A', {'gir': 'L', 'iA': 'st', 'lA': 'R', 'oA': 'Y'}) == 1)
    check('Approach on the green: no flags', cf('A', {'gir': 'Y', 'iA': 'st', 'lA': 'R', 'oA': 'CR', 'xA': 20, 'yA': -15}) == 0)
    check('Approach long (centre), dispersion left: not a conflict', cf('A', {'gir': 'O', 'xA': -8}) == 0)
    # Lefty mirrors draw/fade
    pg.evaluate("() => { window.__SL_TEST.state.hand = 'L' }")
    check('Lefty over-draw finishes right: no flag vs missed right', cf('T', {'fw': 'R', 'iT': 'dr', 'lT': 'O', 'oT': 'O'}) == 0)
    check('Lefty over-draw vs missed left: flag', cf('T', {'fw': 'L', 'iT': 'dr', 'lT': 'O', 'oT': 'O'}) == 1)
    pg.evaluate("() => { window.__SL_TEST.state.hand = 'R' }")
    # UI: All at once
    click = lambda a, v: pg.click(f'button[data-a={a}][data-v="{v}"]')
    click('fw', 'R'); click('shp', 'T:l:L'); click('shp', 'T:o:CL')
    check('All at once: flag shows in Driving', 'Shot shape says the tee shot finished left, but the fairway was missed right. Check which is right.' in pg.inner_text('.hsec[data-sec=drv]'))
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.secOpen = {key: 'c:0', list: []}; window.__SL_SECS_OPEN = false; T.render() }")
    check('Collapsed Driving header says it needs a check', 'needs a check (shape or dispersion vs result)' in pg.inner_text('.hsec[data-sec=drv] .sech'))
    pg.evaluate("() => { window.__SL_SECS_OPEN = true; window.__SL_TEST.render() }")
    click('shp', 'T:l:R'); click('shp', 'T:o:Y')
    check('Fixing the shape clears the flag', pg.locator('.hsec[data-sec=drv] .conflict').count() == 0)
    click('gir', 'SL'); click('dsd', 'A:y:G')
    check('Approach: flag next to the approach result', 'Dispersion says long of your aim, but the approach finished short-left.' in pg.inner_text('.hsec[data-sec=app]'))
    check('Flags never block Save', 'check' not in json.dumps(pg.evaluate("(() => { const T = window.__SL_TEST; return T.saveMissing(T.state.rounds[0].holes[0]) })()")))
    # Guided
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.entryMode = 'guided'; s.gPos = null; T.act('jump', 1) }")
    pg.click('.hsec[data-sec=drv] .sech'); pg.click('.gcard button[data-a=fw][data-v=L]')
    pg.evaluate("() => { const h = window.__SL_TEST.state.rounds[0].holes[1]; h.xT = 12; window.__SL_TEST.render() }")
    check('Guided: flag on the fairway card', 'Dispersion says right of your aim, but the fairway was missed left.' in pg.inner_text('.gcard'))
    pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds[0]; T.state.gPos = {key: 'c:1', id: 'xT.disp', sec: 'drv'}; T.render() }")
    check('Guided: same flag on the dispersion card', 'Dispersion says right' in pg.inner_text('.gcard'))
    check('No uncaught errors', not errs, errs)
    br.close()
srv.kill()
print(f'\n{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)

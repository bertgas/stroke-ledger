"""Analysis, SG Calc and Caddy keep their controls pinned while the page scrolls, on phones and wide screens.
Usage from the repo root: python3 tests/freeze/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8754', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
SEED = """() => { const T = window.__SL_TEST, s = T.state; s.rounds = [{id: 'a', date: '2026-12-01', course: 'Demo', nHoles: 18,
  holes: Array.from({length: 18}, () => Object.assign(T.newHole(4), {fw: 'H', gir: 'Y', pd: ['c', null], done: true, t: 1})), cur: 17, finished: true}]; s.tier = '25'; s.scope = 'all' }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for name, vp in [('Phone', {'width': 390, 'height': 844}), ('Desktop', {'width': 1280, 'height': 800})]:
        pg = br.new_page(viewport=vp); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8754/'); pg.evaluate('localStorage.clear()'); pg.reload(); pg.evaluate(SEED)
        def pinned(view):
            pg.evaluate(f"() => window.__SL_TEST.act('nav', '{view}')"); pg.wait_for_timeout(200)
            pg.evaluate("window.scrollTo(0, 900)"); pg.wait_for_timeout(200)
            return pg.evaluate("(() => { const f = document.querySelector('main .freeze'); if (!f) return null; const r = f.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height), window.scrollY] })()")
        a = pinned('summary')
        check(f'{name}: Analysis controls pinned at the top after scrolling', a and a[0] == 0 and a[2] > 0, a)
        check(f'{name}: Analysis bar stays compact (≤ 140px)', a and a[1] <= 140, a)
        vis = lambda sel: pg.evaluate(f"(() => {{ const e = document.querySelector('{sel}'), row = e.parentElement.parentElement, r = e.getBoundingClientRect(), p = row.getBoundingClientRect(); return r.left >= p.left - 1 && r.right <= p.right + 1 }})()")
        check(f'{name}: chosen rounds and benchmark are in view', vis('.tfz button[data-a=scope].on') and vis('.tfz button[data-a=tier].on'))
        pg.click('.tfz button[data-a=tier][data-v="10"]'); pg.click('.tfz button[data-a=sub][data-v=over]')
        check(f'{name}: benchmark and view switch from the pinned bar', pg.evaluate("[window.__SL_TEST.state.tier, window.__SL_TEST.state.sub]") == ['10', 'over'])
        pg.set_viewport_size({'width': vp['width'], 'height': 360})  # SG Calc and Caddy fit on a full-height screen: make them scroll
        sc = pinned('shot')
        check(f'{name}: SG Calc title and Reset pinned', sc and sc[0] == 0 and pg.locator('.freeze button[data-a=ssreset]').is_visible(), sc)
        pg.evaluate("() => { window.__SL_TEST.state.shot.sd = 150 }"); pg.click('.freeze button[data-a=ssreset]')
        check(f'{name}: Reset works from the pinned bar', pg.evaluate("window.__SL_TEST.state.shot.sd") in ('', None))
        if sc and pg.evaluate("document.documentElement.scrollHeight > innerHeight + 50"):
            check(f'{name}: SG Calc title on one line', sc[1] <= 60, sc)
        c = pinned('caddy')
        check(f'{name}: Caddy This shot / My yardages / Shot types pinned', c and c[0] == 0 and pg.locator('.freeze button[data-a=cdsub]').count() == 3, c)
        pg.click('.freeze button[data-a=cdsub][data-v=bag]')
        check(f'{name}: switches Caddy view from the pinned bar', pg.evaluate("window.__SL_TEST.state.cdSub") == 'bag')
        pg.close()
    check('No uncaught errors', not errs, errs)
    br.close()
srv.kill()
print(f'\n{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)

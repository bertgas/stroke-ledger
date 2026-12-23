"""iPhone: the light/dark toggle reopens the page (so iOS re-reads the strip behind the clock) and puts everything back.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/themereopen/run_tests.py ."""
import subprocess, sys, time, pathlib, json
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8777', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
U = 'http://127.0.0.1:8777/'
IOS = "window.__SL_TEST=true;Object.defineProperty(Navigator.prototype,'standalone',{get:()=>true,configurable:true});Object.defineProperty(Navigator.prototype,'maxTouchPoints',{get:()=>5,configurable:true});"
with sync_playwright() as pw:
    br = pw.chromium.launch(); cx = br.new_context(viewport={'width': 390, 'height': 844}, color_scheme='light'); pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(IOS); pg.goto(U)
    bg = lambda: pg.evaluate("getComputedStyle(document.body).backgroundColor"); B, W = 'rgb(0, 0, 0)', 'rgb(255, 255, 255)'
    snap = lambda: pg.evaluate("""() => ({v: __SL_TEST.state.view, y: Math.round(scrollY), txt: document.getElementById('app').innerText, on: [...document.querySelectorAll('#app .on,#app .nxt,#app .snext')].map(e => e.className + '|' + e.textContent), f: [...document.querySelectorAll('#app input,#app textarea,#app select')].map(e => e.type === 'checkbox' ? e.checked : e.value), d: [...document.querySelectorAll('#app details')].map(e => e.open), url: location.href})""")
    def flip(sel='nav [data-theme-toggle]'):
        pg.evaluate("window.__old = 1"); pg.click(sel); pg.wait_for_function("!window.__old && document.readyState === 'complete' && window.__SL_TEST && __SL_TEST.state", timeout=8000); pg.wait_for_timeout(700)
    def same(name):
        a = snap(); c = bg(); flip(); b = snap(); diff = [k for k in a if a[k] != b[k]]
        check(f'{name}: reopened in the other theme, all as it was', bg() != c and not diff, [(k, str(a[k])[:200], str(b[k])[:200]) for k in diff])
    same('Start screen')
    pg.fill('#f-course', 'Half typed Links'); same('Start screen with a typed course'); check('Typed course still there', pg.input_value('#f-course') == 'Half typed Links')
    pg.evaluate("""() => { const T = __SL_TEST, s = T.state; s.entryMode = 'all'; const mk = (id, fin) => ({id, date: '2026-12-01', course: 'C', nHoles: 18, yds: Array(18).fill(400), cur: 0, finished: fin, holes: Array.from({length: 18}, (_, i) => Object.assign(T.newHole(4), fin ? {fw: 'LHR'[i % 3], lie: i % 3 == 1 ? 'F' : 'R', ap: 'd', at: 1, gir: 'Y', putts: 2, pt: 1, pd: ['e', 'a'], score: 4, done: true} : {}))});
      s.rounds = [mk('a', true), mk('b', true), mk('c', false)]; s.activeId = 'c'; s.view = 'play'; T.act('nav', 'play') }""")
    pg.click('.hsec[data-sec=drv] .sech'); pg.wait_for_timeout(500); pg.evaluate('scrollTo(0, 160)'); pg.wait_for_timeout(200); same('Mid-hole, Driving open, scrolled')
    for v in ('shot', 'caddy', 'hist', 'bench'):
        pg.click(f'nav button[data-v={v}]'); pg.evaluate('scrollTo(0, 220)'); pg.wait_for_timeout(150); same(v)
    pg.click('nav button[data-v=hist]'); pg.wait_for_timeout(600); pg.evaluate('scrollTo(0, 9999)'); pg.wait_for_timeout(200); y0 = pg.evaluate('scrollY'); flip(); pg.wait_for_timeout(1500); check('History, scrolled to the end: back at the end', y0 > 300 and abs(pg.evaluate('scrollY') - y0) < 2, (y0, pg.evaluate('scrollY')))
    pg.click('nav button[data-v=summary]')
    for t in ('dash', 'work', 'over', 'break'):
        pg.evaluate("t => { const b = document.querySelector(`#app [data-v=${t}]`); if (b) b.click() }", t); pg.evaluate('scrollTo(0, 300)'); pg.wait_for_timeout(150); same('Analysis ' + t)
    pg.click('nav button[data-v=caddy]'); pg.locator('#app input[data-cs=d]').first.click(); pg.keyboard.type('147'); same('Caddy, number typed'); check('Typed number still there', pg.input_value('#app input[data-cs=d]') == '147')
    pg.evaluate("document.querySelectorAll('#app details').forEach((d, i) => { if (!d.matches('details.how:not([id])')) d.open = true })"); same('Caddy, every section opened')
    n = pg.evaluate("JSON.stringify(__SL_TEST.state.rounds)"); flip(); check('Rounds untouched', pg.evaluate("JSON.stringify(__SL_TEST.state.rounds)") == n)
    check('Address clean, place not kept for later', 'sl-theme' not in pg.url and pg.evaluate("sessionStorage.getItem('sl-back')") is None)
    pg.click('nav button[data-v=play]'); pg.evaluate("__SL_TEST.act('hmap')"); pg.wait_for_timeout(800)
    if pg.locator('.hmtop [data-theme-toggle]').count():
        pg.wait_for_function("!(__SL_TEST.state.map || {}).busy", timeout=30000); flip('.hmtop [data-theme-toggle]'); check('Full-screen map comes back open', pg.locator('.hmtop').count() == 1)
        pg.wait_for_function("!(__SL_TEST.state.map || {}).busy", timeout=30000); pg.evaluate("__SL_TEST.act('hmap')")
    pg.evaluate("window.__old = 1; __SL_TEST.state.gpsBusy = true"); c = bg(); pg.click('nav [data-theme-toggle]'); pg.wait_for_timeout(900); check('While GPS is working: colors switch, no reopening', pg.evaluate('window.__old') == 1 and bg() != c)
    pg.goto(U + 'privacy.html'); pg.evaluate('scrollTo(0, 400)'); c = bg(); pg.evaluate('window.__old = 1'); pg.click('[data-theme-toggle]') if pg.locator('[data-theme-toggle]').first.is_visible() else None; pg.wait_for_function('!window.__old', timeout=8000); pg.wait_for_timeout(300)
    check('Legal page reopens too', bg() != c)
    # served from the device: works with no signal
    pg.goto(U); pg.evaluate("navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready)"); pg.wait_for_timeout(1500); pg.reload(); pg.wait_for_timeout(500)
    check('Service worker in charge', pg.evaluate('!!navigator.serviceWorker.controller')); srv.terminate(); srv.wait(); c = bg(); t0 = time.time(); flip(); check('No signal: still reopens, fast', bg() != c and time.time() - t0 < 2.5, time.time() - t0)
    check('No page errors', not errs, errs)
    cx2 = br.new_context(viewport={'width': 390, 'height': 844}); br.close()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

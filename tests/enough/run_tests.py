"""Enough data switch (Analysis): hides rows, tiles and sections too uncertain to use, keeps clear gaps and clear "about level", names what went.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/enough/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8775', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
# n rounds of 18: steady, mixed golf; 3 = a 3-hole round
SET = """(nr) => { const T = window.__SL_TEST, s = T.state; let q = 11; const r = () => (q = q * 16807 % 2147483647) / 2147483647, P = a => a[Math.floor(r() * a.length)];
  const h = () => { const g = r() < .45, pt = r() < .15 ? 3 : r() < .3 ? 1 : 2; return Object.assign(T.newHole(4), {done: true, fw: P(['H', 'H', 'L', 'R']), lie: P(['F', 'R']), lt: 1, at: 1, ap: P(['b', 'c', 'd']), gir: g ? 'Y' : P(['S', 'L', 'R']), gd: g ? null : P(['a', 'b']), gl: g ? null : P(['F', 'R']), putts: pt, pt: 1, pd: [P(['c', 'd', 'e']), 'a', 'a'].slice(0, pt), dl: 150, dd: 250, score: P([4, 4, 5, 5, 6]), tc: P(['D', '3W']), ac: P(['7i', 'PW']), sT: P(['S', 'M']), sA: 'S'}) };
  s.rounds = Array.from({length: nr || 1}, (_, k) => ({id: 'q' + k, date: '2026-0' + (1 + k % 9) + '-10', course: 'C', nHoles: 18, rating: 72, slope: 120, yds: Array(18).fill(400), cur: 18, finished: true, holes: Array.from({length: 18}, (_, i) => nr || i < 3 ? h() : T.newHole(4))}));
  s.activeId = null; s.viewId = 'q0'; s.view = 'summary'; s.scope = 'all'; s.tier = '10'; s.dash = null; s.solid = false; s.sub = 'dash'; T.render() }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8775/'); T = lambda js: pg.evaluate(js)
    go = lambda sub: T(f"() => {{ const T = window.__SL_TEST; T.state.sub = '{sub}'; T.render() }}")
    few = lambda: T("[...document.querySelectorAll('main tr')].filter(r => r.offsetHeight && [...r.cells].some(c => /few/.test(c.className)) && ![...r.cells].some(c => /good|bad/.test(c.className) || /^nz( up| dn)?$/.test(c.className))).map(r => r.closest('[data-wid]').dataset.wid + ': ' + r.textContent)")
    msg = lambda: pg.inner_text('.solidn') if pg.locator('.solidn').count() else ''
    pg.evaluate(SET, 6)
    check('Off by default, nothing hidden', pg.locator('button.solid.on').count() == 0 and not msg())
    for sub in ('dash', 'work', 'over', 'break'): go(sub); check(f'{sub}: switch is there', pg.locator('button.solid').count() == 1)
    for sub in ('expl', 'holes'): go(sub); check(f'{sub}: no switch, always shows everything', pg.locator('button.solid').count() == 0)
    go('break'); n0 = T("[...document.querySelectorAll('.wcell tbody tr')].filter(r => r.offsetHeight).length"); some = few(); pg.click('button.solid')
    n1 = T("[...document.querySelectorAll('.wcell tbody tr')].filter(r => r.offsetHeight).length"); col = T("[...document.querySelectorAll('.wcell td.good,.wcell td.bad')].filter(c => c.closest('[hidden]')).map(c => c.closest('[data-wid]').dataset.wid + ' ' + c.parentElement.textContent)")
    check('On: uncertain rows go, others stay', some and not [x for x in few() if not x.startswith(('drive', 'appclub'))] and 0 < n1 < n0, (n0, n1, few()[:4]))
    check('No clear (green / red) number is ever hidden', not col, col[:4])
    check('Some "about level" rows stay: precise enough', T("[...document.querySelectorAll('.wcell td')].some(c => /^nz( up| dn)?$/.test(c.className) && c.offsetHeight)"))
    check('Says how much was hidden', 'hidden' in msg(), msg())
    check('No heading without content', not T("[...document.querySelectorAll('.wcell h3')].filter(h => h.offsetHeight && !(() => { for (let q = h.nextElementSibling; q && !q.matches('h3'); q = q.nextElementSibling) if (q.offsetHeight) return true })()).map(h => h.textContent)"))
    check('No table group heading without rows', not T("[...document.querySelectorAll('.wcell tr.grp')].filter(r => r.offsetHeight && !(() => { for (let q = r.nextElementSibling; q && !q.matches('.grp'); q = q.nextElementSibling) if (q.offsetHeight) return true })()).map(r => r.textContent)"))
    for sub in ('dash', 'work', 'over'):
        go(sub); f = [x for x in few() if not x.startswith(('drive', 'appclub'))]; check(f'{sub}: nothing uncertain left', not f and T("![...document.querySelectorAll('.fewr,.dtv.few')].some(e => e.offsetHeight)"), f[:4])
    for w in (360, 375, 390, 430):
        pg.set_viewport_size({'width': w, 'height': 844}); go('over'); ov = T("(() => { const a = [...document.querySelectorAll('.ascope button')].map(b => b.getBoundingClientRect()); return a.every((r, i) => !i || r.left >= a[i - 1].right - .5) && a.at(-1).right <= innerWidth })()"); check(f'{w}px: switch fits beside the round buttons', ov)
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.reload(); check('Remembered', T('window.__SL_TEST.state.solid') is True)
    # 3 holes: nothing qualifies
    pg.evaluate(SET, 0); T("() => { window.__SL_TEST.state.solid = true }")
    for sub in ('work', 'over', 'break'):
        go(sub); v = T("[...document.querySelectorAll('.wcell')].filter(e => e.offsetHeight).map(e => e.dataset.wid)"); check(f'3 holes, {sub}: empty with an explanation', not v and 'Nothing here has enough data yet' in msg(), (v, msg()[:100]))
    check('Headline strokes gained says not enough data', 'not enough data yet' in pg.inner_text('.head .gap'))
    pg.click('button.solid'); check('Turning it off brings everything back', pg.locator('.wcell table').count() > 5 and not msg())
    # Many rounds: more becomes usable
    pg.evaluate(SET, 40); go('break'); pg.click('button.solid'); a = T("[...document.querySelectorAll('.wcell tbody tr')].filter(r => r.offsetHeight).length"); check('40 rounds: more rows qualify than with 6', a > n1, (n1, a))
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

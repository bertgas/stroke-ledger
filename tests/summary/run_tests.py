"""Analysis header: average score and average to par across several rounds, totals collapsed; one round unchanged.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/summary/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8723', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
# Rounds of 80 (+8), 85 (+13), 84 (+12) on par 72: average 83.0, +11.0; total 249, +33.
SETUP = """(nine) => { const T = window.__SL_TEST, s = T.state;
  const R = (id, extra, n) => ({id, date: '2026-11-0' + id.length, course: 'C', nHoles: n, cur: n, finished: true,
    holes: Array.from({length: n}, (_, i) => Object.assign(T.newHole(4), {done: true, putts: 2, score: 4 + (i < extra ? 1 : 0)}))});
  s.rounds = [R('a', 8, 18), R('bb', 13, 18), R('ccc', 12, 18)];
  if (nine) s.rounds.push(R('dddd', 3, 9));
  s.activeId = null; s.view = 'summary'; s.sub = 'over'; s.scope = 'all'; s.tier = 'tour'; T.render(); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8723/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.evaluate(SETUP, False)
    head = pg.inner_text('.head')
    check('Several rounds: average score and average to par lead', '83.0' in pg.inner_text('.head .score') and '+11.0' in pg.inner_text('.head .score'), head)
    check('Label says per round when every round is a complete 18', '3 rounds · 54 holes · avg per round' in head, head)
    dbg = (pg.locator('details.tots').count(), pg.locator('details.tots').evaluate('d => d.open'), pg.locator('details.tots').evaluate('d => d.textContent'))
    check('Totals are collapsed by default', dbg[0] == 1 and not dbg[1], dbg)
    pg.click('details.tots summary')
    check('Opening Totals shows total strokes and total to par', pg.locator('text=249 strokes, +33 to par, over 54 holes in 3 rounds').is_visible())
    pg.evaluate(SETUP, True)
    head = pg.inner_text('.head')
    # 249 + 39 = 288 over 63 holes -> 82.3 per 18; to par 36 over 63 -> +10.3 per 18
    check('With a 9-hole round: averaged per 18 holes, labelled so', 'avg per 18' in head and '82.3' in head and '+10.3' in head, head)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.scope = 'round'; T.state.viewId = 'a'; T.render() }")
    head = pg.inner_text('.head')
    check('One round: score and to par as before, no averages or Totals', '80' in pg.inner_text('.head .score') and '+8' in pg.inner_text('.head .score') and pg.locator('details.tots').count() == 0, head)
    # Green miss matrix (phones and desktop)
    pg.evaluate("""() => { const T = window.__SL_TEST; const G = ['Y','Y','Y','Y','L','R','S','S','O','SL','SR','OL','OR','Y','Y','Y','Y','Y'];
        T.state.rounds.forEach(r => r.holes.forEach((h, i) => { h.gir = G[i % 18] })); T.state.scope = 'all'; T.state.sub = 'break'; T.render() }""")
    cells = pg.evaluate("[...document.querySelectorAll('.gmx .gmc span')].map(e => e.textContent)")
    check('Greens: 3x3 grid, long on top, hit in the middle, short at the bottom',
          cells == ['Long-left', 'Long', 'Long-right', 'Left', 'Hit', 'Right', 'Short-left', 'Short', 'Short-right'], cells)
    vals = pg.evaluate("[...document.querySelectorAll('.gmx .gmc')].map(e => [e.querySelector('b').textContent, e.querySelector('i').textContent])")
    n = pg.evaluate("window.__SL_TEST.state.rounds.reduce((a, r) => a + r.holes.length, 0)")
    hit = pg.evaluate("window.__SL_TEST.state.rounds.reduce((a, r) => a + r.holes.filter(h => h.gir === 'Y').length, 0)")
    check('Greens: hit cell shows count and share of approaches', vals[4] == [f'{round(hit / n * 100)}%', str(hit)], (vals[4], hit, n))
    check('Greens: counts add up to all approaches', sum(int(v[1]) for v in vals) == n, vals)
    check('Greens: the old stacked bar is gone', pg.locator('.mblk:has(.gmx) .stack').count() == 0)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

"""Sand benchmarks: scaled by sand save rate, not scrambling; chips and Tour unchanged; totals unchanged.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/sandbench/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8780', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
ONE = """([t, g, l]) => { const T = __SL_TEST, c = T.calc([{id: 'x', date: '2026-01-01', course: 'C', nHoles: 1, yds: [400], cur: 0, finished: true, holes: [Object.assign(T.newHole(4), {fw: 'H', lie: 'F', ap: 'c', gir: 'S', gd: g, gl: l, gc: 1, putts: 1, pt: 1, pd: ['a'], score: 4, done: true})]}], t);
  return {sg: c.sh.find(x => x.c === 'arg').sg, ud: c.gb[g].exp, tot: c.sg.tot, app: c.sg.app} }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8780/'); X = lambda *a: pg.evaluate(ONE, list(a)); TI = ['tour', '0', '5', '10', '15', '20', '25']
    near = [round((X(t, 'a', 'S')['ud'] + X(t, 'b', 'S')['ud']) / 2, 1) for t in TI]
    check('Sand up and down to 25 yds = the benchmark at every level', near == pg.evaluate('__SL_TEST.DEF.snd'), near)
    check('Falls with handicap', all(a > b for a, b in zip(near, near[1:])), near)
    check('Chips from fairway and rough unchanged (10 handicap)', [round(X('10', g, l)['ud'], 1) for g in 'ab' for l in 'FR'] == [44.9, 37.6, 35.8, 26.7], [round(X('10', g, l)['ud'], 1) for g in 'ab' for l in 'FR'])
    gap = [X('10', g, 'S')['sg'] - X('10', g, 'R')['sg'] for g in 'ab']
    check('10 handicap, 15 yds: bunker costs 0.05-0.3 more than rough (Arccos 0.25)', .05 <= sum(gap) / 2 <= .3, gap)
    check('Sand is never easier than rough for handicaps', all(X(t, g, 'S')['sg'] >= X(t, g, 'R')['sg'] - .005 for t in TI[1:] for g in 'abcde'), [(t, g, round(X(t, g, 'S')['sg'] - X(t, g, 'R')['sg'], 3)) for t in TI[1:] for g in 'abcde' if X(t, g, 'S')['sg'] < X(t, g, 'R')['sg'] - .005])
    pg.evaluate("() => { const T = __SL_TEST; T.state.benchTier = '10'; T.act('nav', 'bench') }"); t = pg.inner_text('#app'); check('Listed and editable in Benchmarks', 'Sand save %' in t and '18.5' in pg.evaluate("[...document.querySelectorAll('#app input')].map(i => i.value).join(' ')") + t)
    check('No page errors', not errs, errs); br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

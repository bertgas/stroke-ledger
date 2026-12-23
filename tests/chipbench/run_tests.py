"""Around-the-green strokes: the gap between levels follows Shot Scope strokes to finish; Tour, up-and-down rates and totals unchanged.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/chipbench/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8782', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
TI = ['tour', '0', '5', '10', '15', '20', '25']
TABLE = "t => { const T = __SL_TEST, B = T.bench(t), Q = T.bench('tour'); return [0,1,2,3,4].map(b => [0,1,2].map(l => [T.argE(B, Q, b, l), T.argU(B, Q, b, l)])) }"
HOLE = """t => { const T = __SL_TEST, c = T.calc([{id: 'x', date: '2026-01-01', course: 'C', nHoles: 1, yds: [400], cur: 0, finished: true, holes: [Object.assign(T.newHole(4), {fw: 'H', lie: 'F', ap: 'c', gir: 'S', gd: 'b', gl: 'R', gc: 1, dl: 140, putts: 2, pt: 1, pd: ['e', 'a'], score: 5, done: true})]}], t);
  const g = c.sg; return {tot: g.tot, sum: g.ott + g.app + g.appArg + g.arg + g.putt + g.pen + g.lay + g.other + g.crs, arg: g.arg} }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8782/')
    X = {t: pg.evaluate(TABLE, t) for t in TI}
    check('Tour table is exactly the published one', [[c[0] for c in r] for r in X['tour']] == pg.evaluate('__SL_TEST.ARG.E'))
    W, M = [.33, .32, .21, .14], [.3, .6, .1]   # typical mix inside 50 yds: distance, then fairway / rough / sand
    avg = {t: sum(W[b] * M[l] * X[t][b][l][0] for b in range(4) for l in range(3)) for t in TI}
    pub = dict(zip(TI[1:], [2.45, 2.55, 2.68, 2.78, 2.86, 3.01]))
    for t in TI[2:]:
        a, p = avg[t] - avg['0'], pub[t] - pub['0']
        check(f'{t} handicap: gap to scratch per chip within 0.03 of published', abs(a - p) <= .03, (round(a, 3), round(p, 3)))
    check('Every distance and lie gets harder with handicap', all(X[a][b][l][0] < X[c][b][l][0] for a, c in zip(TI, TI[1:]) for b in range(5) for l in range(3)))
    check('Strokes are never below 3 minus the up-and-down rate by more than 0.1', all(X[t][b][l][0] >= 3 - X[t][b][l][1] / 100 - .1 for t in TI for b in range(5) for l in range(3)))
    near = [X['10'][b][l][1] for b in (0, 1) for l in (0, 1)]
    check('Up-and-down rates unchanged (10 handicap)', [round(x, 1) for x in near] == [44.9, 37.6, 35.8, 26.7], near)
    for t in TI:
        h = pg.evaluate(HOLE, t); check(f'{t}: categories still add up to the total', abs(h['tot'] - h['sum']) < 1e-9, h)
    args = [pg.evaluate(HOLE, t)['arg'] for t in TI[1:]]
    check('A chip to the same spot is worth more against a higher handicap', all(a < b for a, b in zip(args, args[1:])), args)
    # Edited scrambling still drives the table: better scrambling, fewer strokes.
    lo = pg.evaluate("() => { const T = __SL_TEST; T.state.bench['15'] = {scr: 40}; const v = T.argE(T.bench('15'), T.bench('tour'), 1, 1); delete T.state.bench['15']; return v }")
    check('Editing Scrambling still moves it', lo < X['15'][1][1][0], lo)
    for t, want in (('tour', False), ('0', False), ('15', True)):
        pg.evaluate("t => { const T = __SL_TEST; T.state.benchTier = t; T.act('nav', 'bench') }", t); txt = pg.inner_text('#app')
        check(f'Benchmarks page note, {t}', ('duffed chips' in txt) == want and 'undefined' not in txt and 'NaN' not in txt)
    check('No page errors', not errs, errs); br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

"""Driving, scoring, greens-hit and penalty benchmarks by handicap: a typical golfer lands near zero off the tee; tables in order; Tour untouched.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/teebench/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8781', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8781/'); TI = ['0', '5', '10', '15', '20', '25']
    E = lambda t, p, y: pg.evaluate("([t, p, y]) => __SL_TEST.eTee(__SL_TEST.bench(t), p, y)", [t, p, y]); A = lambda t, l, y: pg.evaluate("([t, l, y]) => __SL_TEST.eApp(__SL_TEST.bench(t), l, y)", [t, l, y]); D = pg.evaluate('__SL_TEST.DEF')
    p4 = [round(E(t, 4, 365) - D['s4'][i + 1], 2) for i, t in enumerate(TI)]; check('A 365 yd par 4 plays to the published par 4 average (within 0.12)', all(abs(x) <= .12 for x in p4), p4)
    p5 = [round(E(t, 5, 490) - D['s5'][i + 1], 2) for i, t in enumerate(TI)]; check('A 490 yd par 5 plays to the published par 5 average (within 0.25)', all(abs(x) <= .25 for x in p5), p5)
    check('Longer holes are harder, at every level', all(E(t, 4, y) < E(t, 4, y + 20) for t in TI for y in range(260, 480, 20)))
    check('Higher handicaps take more strokes from everywhere', all(A(a, l, y) < A(b, l, y) for a, b in zip(['tour'] + TI, TI) for l in 'FR' for y in (30, 75, 125, 175, 225, 262, 300)))
    down = [(t, y, round(A(t, 'F', y + 10) - A(t, 'F', y), 3)) for t in TI for y in range(20, 400, 10) if A(t, 'F', y + 10) - A(t, 'F', y) < -.02]; check('Being further away never helps', not down, down)
    par3 = {130: [3.08, 3.29, 3.41, 3.62, 3.75, 4.02], 172: [3.18, 3.52, 3.68, 3.83, 3.98, 4.31], 212: [3.55, 3.89, 4.01, 4.39, 4.78, 5.07]}
    off = [(y, t, round(A(t, 'T', y) - v, 2)) for y, r in par3.items() for t, v in zip(TI, r)]; check('Approach strokes within 0.22 of the published par 3 figures', all(abs(x[2]) <= .22 for x in off), off)
    rd = [round(4 * D['s3'][i] + 10 * D['s4'][i] + 4 * D['s5'][i] - 72, 1) for i in range(1, 7)]; check('Average round is 2-7 over the handicap itself', all(2 <= r - int(t) <= 7 for r, t in zip(rd, TI)), rd)
    G = [D['ap' + k] for k in 'bcde']; check('Greens hit fall with distance and with handicap', all(G[i][t] > G[i + 1][t] for i in range(3) for t in range(7)) and all(r[t] > r[t + 1] for r in G for t in range(6)), G)
    check('Tour columns untouched', [D[k][0] for k in ('s3', 's4', 's5', 'pen18', 'apb', 'apc', 'apd', 'ape')] == [3.05, 4.05, 4.60, .3, 85, 72, 58, 40] and abs(E('tour', 4, 430) - 4.05) < .01, [D[k][0] for k in ('s3', 's4', 's5', 'pen18', 'apb', 'apc', 'apd', 'ape')])
    # A typical 10 handicap: 228 yd drives, fairways and rough in the published shares, on 365 yd par 4s
    v = pg.evaluate("""() => { const T = __SL_TEST, H = i => { const f = i % 20 < 10 ? 'H' : 'L', x = i % 20 >= 17; return Object.assign(T.newHole(4), {fw: f, lie: x ? 'X' : f === 'H' ? 'F' : 'R', lt: 1, ap: 'c', at: 1, dl: 137, gir: 'Y', putts: 2, pt: 1, pd: ['f', 'a'], score: 4 + (i % 2), done: true}) };
      const c = T.calc([0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(k => ({id: 'r' + k, date: '2026-01-10', course: 'C', nHoles: 18, cur: 0, finished: true, yds: Array(18).fill(365), holes: Array.from({length: 18}, (_, i) => H(k * 18 + i))})), '10'); return c.sg.ott / 18 }""")
    check('Typical 10 handicap drive is worth about zero (without penalties: up to +0.12)', -.03 <= v <= .13, v)
    pg.evaluate("() => { const T = __SL_TEST; T.state.bench['10'] = {s4: 5.0} }"); check('An edited par 4 average still moves the tee benchmark', abs(E('10', 4, 365) - (4.8 + p4[2] + .2)) < .02, E('10', 4, 365))
    check('No page errors', not errs, errs); br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

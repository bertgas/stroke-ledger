"""Make % benchmarks by putt distance: plausible, in order by distance and by handicap, matching the published Shot Scope chart.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/puttbench/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8778', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8778/')
    M = [pg.evaluate(f"__SL_TEST.DEF.mk{c}") for c in 'abcdefghi']
    check('Inside 2 ft: every level makes at least 90%', min(M[0]) >= 90, M[0])
    check('Longer putts are made less often, at every level', all(M[i][t] > M[i + 1][t] for i in range(8) for t in range(7)), M)
    check('A higher handicap never makes more; Tour makes the most', all(r[t] >= r[t + 1] for r in M for t in range(6)), M)
    check('6–9, 9–12 and 30+ ft as published (scratch to 25)', [M[3][1:], M[4][1:], M[8][1:]] == [[49, 44, 39, 36, 33, 30], [34, 34, 26, 22, 18, 17], [4, 3, 3, 2, 2, 2]])
    pub = {1: 98, 2: 96, 3: 96, 4: 93, 5: 90, 6: 88}
    check('≤2 ft sits at or above the published 0–3 ft rate, 2–4 ft below it', all(M[0][t] >= v > M[1][t] for t, v in pub.items()))
    E = [pg.evaluate(f"__SL_TEST.DEF.ep{c}") for c in 'abcdefghi']; tp = [[round((E[i][t] - 2 + M[i][t] / 100) * 100, 1) for t in range(7)] for i in range(9)]
    check('Expected putts agree with make rates: three-putt rate never negative', all(x >= -.05 for r in tp[1:] for x in r) and min(tp[0]) >= -.1, tp)
    check('Expected putts rise with distance and with handicap', all(E[i][t] < E[i + 1][t] for i in range(8) for t in range(7)) and all(r[t] <= r[t + 1] for r in E for t in range(6)), E)
    check('Three-putt rates near the published ones (22-30 ft, 10 handicap 14-18%; 30+ ft 18-32%)', 14 <= tp[7][3] <= 18 and 18 <= tp[8][3] <= 32 and all(tp[i][t] < 10 for i in range(5) for t in range(1, 6)), (tp[7], tp[8]))
    check('Tour row untouched (Broadie)', [r[0] for r in E] == [1.003, 1.055, 1.233, 1.457, 1.624, 1.744, 1.85, 1.936, 2.079])
    Q, O, W = (pg.evaluate(f"__SL_TEST.DEF.{k}") for k in ('putts18', 'one', 'three'))
    check('Putts per round, one-putt and three-putt benchmarks agree with each other (within 0.6 a round)', all(abs(18 * (2 - O[t] / 100 + W[t] / 100) - Q[t]) <= .6 for t in range(1, 7)), [round(18 * (2 - O[t] / 100 + W[t] / 100), 1) for t in range(7)])
    # The three-putt benchmark is the round average of this app's own three-putt rate by first-putt distance (see the comment on DEF.three)
    import math
    mid = [1.5, 3, 5, 7.5, 10.5, 14, 19, 26, 40]
    def at(tab, t, d, three):
        x, X = math.log(d), [math.log(m) for m in mid]
        if x <= X[0]: return tab[0][t]
        for i in range(8):
            if x <= X[i + 1]: f = (x - X[i]) / (X[i + 1] - X[i]); return tab[i][t] * (1 - f) + tab[i + 1][t] * f
        if not three: return tab[8][t] * 40 / d
        p = tab[8][t] / 100; return 100 / (1 + math.exp(-(math.log(p / (1 - p)) + 1.33 * math.log(d / 40))))
    raw = [[(E[i][t] - 2 + M[i][t] / 100) * 100 for t in range(7)] for i in range(9)]
    def avg(tab, t, mu, three):
        zs = [k / 20 for k in range(-60, 61)]; w = [math.exp(-z * z / 2) for z in zs]
        return sum(a * at(tab, t, min(100, max(.5, math.exp(mu + .87 * z))), three) for a, z in zip(w, zs)) / sum(w)
    fit = []
    for t in range(1, 7):
        lo, hi = 0, 5
        for _ in range(40):
            m = (lo + hi) / 2
            if avg(M, t, m, False) > O[t]: lo = m
            else: hi = m
        fit.append(avg(raw, t, lo, True))
    check('Three-putt benchmark is what expected putts imply over a round (within 0.15 points)', all(abs(a - b) <= .15 for a, b in zip(fit, W[1:])), ([round(x, 2) for x in fit], W))
    check('Scratch: rounds without a three-putt within 5 points of the 36% Stagner (Arccos) reports', abs((1 - W[1] / 100) ** 18 * 100 - 36) <= 5)
    check('...and never improve with a higher handicap', all(Q[t] < Q[t + 1] and O[t] >= O[t + 1] and W[t] <= W[t + 1] for t in range(6)), (Q, O, W))
    # 85 of 100 from 2-4 ft is level with a 10 handicap (84.5%): not green, not red
    pg.evaluate("""() => { const T = __SL_TEST, s = T.state; s.rounds = Array.from({length: 6}, (_, k) => ({id: 'p' + k, date: '2026-10-0' + (k + 1), course: 'C', nHoles: 18, cur: 0, finished: true, yds: Array(18).fill(400), holes: Array.from({length: 18}, (_, i) => { const miss = i % 7 === 0; return Object.assign(T.newHole(4), {fw: 'H', lie: 'F', lt: 1, ap: 'c', at: 1, gir: 'Y', putts: miss ? 2 : 1, pt: 1, pd: miss ? ['b', 'a'] : ['b'], score: miss ? 4 : 3, done: true}) })}));
      s.view = 'summary'; s.scope = 'all'; s.tier = '10'; s.sub = 'break'; T.render() }""")
    row = pg.evaluate("[...document.querySelectorAll('#app table.dense tr')].filter(r => /^2–4 ft/.test(r.textContent)).map(r => [r.className, [...r.cells].map(c => c.textContent + '|' + c.className)])[0]")
    check('Table shows the new benchmark, and level is not colored', row and row[1][3].startswith('85%') or row and row[1][3].startswith('84%'), row); check('Level with a 10 handicap: Make % plain', row and not any(x in row[1][2] for x in ('good', 'bad')), row)
    pg.evaluate("() => { const T = __SL_TEST; T.act('nav', 'about') }"); t = pg.evaluate("document.getElementById('app').textContent"); check('Chart is listed in Sources', 'Putting Make Percentage By Handicap' in t)
    check('No page errors', not errs, errs); br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

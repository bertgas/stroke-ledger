"""Wide-screen layout (1100px+) and its isolation from the phone layout. Needs: pip install playwright && playwright install chromium.
Usage from the repo root: python3 tests/desktop/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8722', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = o => Object.assign(T.newHole(4), {done: true, putts: 2, pd: ['d', 'a'], fw: 'H', lie: 'F', pen: 0, gir: 'Y', tc: 'D', dl: 150, ap: 'd', score: 4}, o);
  s.rounds = ['a', 'b', 'c'].map((id, k) => ({id, date: '2026-11-0' + (k + 1), course: 'C' + k, nHoles: 18, rating: 72, slope: 113, yds: Array(18).fill(400),
    holes: Array.from({length: 18}, (_, i) => mk({score: 4 + (i % 4 === k ? 1 : 0)})), cur: 18, finished: true}));
  s.activeId = null; s.view = 'summary'; s.sub = 'dash'; s.scope = 'all'; s.tier = '10'; T.render(); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for W, H in [(1440, 900), (390, 844)]:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8722/'); pg.evaluate('localStorage.clear()'); pg.reload(); pg.evaluate(SETUP)
        nav = pg.evaluate("(() => { const r = document.querySelector('nav').getBoundingClientRect(); return [r.x, r.y, r.width, r.height] })()")
        if W > 1100:
            check('Wide: navigation is a left sidebar', nav[0] == 0 and nav[1] == 0 and nav[2] < 200 and nav[3] == H, nav)
            cells = pg.evaluate("[...document.querySelectorAll('.dgrid .dcell')].map(c => Math.round(c.getBoundingClientRect().left))")
            check('Wide: dashboard puts several items side by side', len(set(cells)) >= 3, cells)
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'break'; T.render() }")
            lefts = pg.evaluate("[...document.querySelectorAll('.wgrid .wcell')].map(c => Math.round(c.getBoundingClientRect().left))")
            check('Wide: Breakdown sections flow into 3 columns', len(set(lefts)) >= 3, sorted(set(lefts)))
            g = pg.evaluate("[...document.querySelectorAll('.cmpgrid .cmpg')].map(c => Math.round(c.getBoundingClientRect().left))")
            check('Wide: comparison split into one table per group, side by side', len(g) >= 4 and len(set(g)) >= 3 and not pg.locator('.w-compare .m-only').is_visible(), g)
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.showCnt = true; T.state.rounds[0].holes.forEach(h => { h.gir = 'Y'; h.score = 4; h.putts = 2 }); T.state.scope = 'round'; T.state.viewId = 'a'; T.render() }")
            hs = pg.evaluate("[...document.querySelectorAll('.cmpg tbody tr')].map(r => Math.round(r.getBoundingClientRect().height))")
            check('Wide, counts on: every comparison row the same height (incl. scrambling with no missed greens)', len(set(hs)) == 1 and len(hs) >= 20, sorted(set(hs)))
            check('Scrambling with no missed greens shows an empty-state count', 'no missed greens yet' in pg.inner_text('.cmpgrid'))
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.showCnt = false; T.state.scope = 'all'; T.render() }")
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'expl'; T.state.q = {c: 'app', d: '*', l: '*', s: 'all'}; T.render() }")
            q = pg.evaluate("[document.querySelector('.qf').getBoundingClientRect().left, document.querySelector('.qr').getBoundingClientRect().left]")
            check('Wide: Explorer filters on the left, results on the right', q[1] > q[0] + 250, q)
            pg.evaluate("() => window.__SL_TEST.act('nav', 'hist')")
            check('Wide: History shows the rounds table, not the phone list', pg.locator('table.htab').is_visible() and not pg.locator('.m-only').is_visible())
            check('Wide: rounds table has SG by category and differential', all(x in pg.inner_text('table.htab') for x in ['Off tee', 'Approach', 'Short game', 'Putting', 'Diff.']))
            pg.locator('table.htab button[data-a=view]').first.click()
            check('Wide: View in the table opens the round', pg.evaluate("window.__SL_TEST.state.view") == 'summary' and pg.evaluate("window.__SL_TEST.state.scope") == 'round')
            pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
            w = pg.evaluate("document.getElementById('app').getBoundingClientRect().width")
            check('Wide: entry screens stay phone width', w <= 640, w)
        else:
            check('Phone: navigation stays at the bottom', nav[1] > H - 80 and nav[2] == W, nav)
            pg.evaluate("() => window.__SL_TEST.act('nav', 'hist')")
            check('Phone: History keeps the list; the wide table is hidden', pg.locator('.m-only').is_visible() and not pg.locator('table.htab').is_visible())
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.view = 'summary'; T.state.sub = 'dash'; T.render() }")
            spans = pg.evaluate("[...document.querySelectorAll('.dgrid .dcell')].map(c => c.style.gridRowEnd)")
            check('Phone: dashboard packs on the same 120px module (30 x 4px rows per tile)', spans and all(x.startswith('span ') and int(x[5:]) % 30 == 0 for x in spans), spans)
        pg.close()
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

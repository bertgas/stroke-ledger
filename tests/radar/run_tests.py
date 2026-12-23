"""Analysis -> Overview: strokes gained profile (radar). Same four numbers as the bars, 0 ring dashed, Pers outline on one round,
selectable on the dashboard. Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/radar/run_tests.py ."""
import subprocess, sys, time, pathlib, re
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8804', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = o => Object.assign(T.newHole(o.par || 4), {done: true, putts: 2, pd: ['c', 'a'], fw: 'H', lie: 'F', pen: 0, gir: 'Y', ap: 'c'}, o);
  const R = (id, date, off) => ({id, date, course: 'C', nHoles: 18, rating: 71.5, slope: 128, cond: {w: off % 2 ? 'W' : 'C', f: 'N'},
    si: [...Array(18).keys()].map(i => i + 1), yds: Array.from({length: 18}, (_, i) => i % 6 === 2 ? 165 : i % 6 === 5 ? 520 : 390),
    holes: Array.from({length: 18}, (_, i) => { const par = i % 6 === 2 ? 3 : i % 6 === 5 ? 5 : 4, bad = (i + off) % 5 === 0;
      return mk({par, score: par + (bad ? 2 : (i + off) % 3 === 0 ? 1 : 0), putts: bad ? 3 : 2, pd: bad ? ['f', 'c', 'a'] : ['d', 'a'], fw: par === 3 ? null : (i % 2 ? 'H' : 'L'),
        dl: par === 4 ? 150 : par === 5 ? 250 : undefined, an: par === 5 ? 3 : undefined, ap: par === 3 ? 'd' : par === 5 ? 'b' : 'd', gir: bad ? 'L' : 'Y', gd: 'b', gl: 'R', gc: 1,
        pen: (i + off) % 7 === 0 ? 1 : 0, ps: (i + off) % 14 === 0 ? 'T' : null, tc: 'D', ac: '7i', ss: bad ? 1 : null}) }), cur: 18, finished: true});
  s.rounds = [R('a', '2026-11-01', 0), R('b', '2026-11-08', 1), R('c', '2026-11-15', 2), R('d', '2026-11-22', 3)];
  s.activeId = null; s.viewId = 'd'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'over'; T.render(); }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for scheme in ['light', 'dark']:
        pg = br.new_page(viewport={'width': 390, 'height': 844}, color_scheme=scheme); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8804/'); pg.evaluate('localStorage.clear()'); pg.reload()
        pg.evaluate(SETUP)
        check(scheme + ': radar renders on Overview', pg.locator('svg.sgradar').count() == 1)
        labs = pg.evaluate("[...document.querySelectorAll('svg.sgradar .rdlab')].map(e => e.textContent)")
        check(scheme + ': four skill axes', labs == ['Off the tee', 'Approach', 'Around green', 'Putting'], labs)
        rv = pg.evaluate("[...document.querySelectorAll('svg.sgradar .rdval')].map(e => e.textContent)")
        bars = pg.evaluate("""Object.fromEntries([...document.querySelectorAll('.w-sgbars .sebrow')].map(r => [r.children[0].textContent.replace(' details ›', ''), r.children[2].childNodes[0].textContent]))""")
        want = [bars.get('Off the tee'), bars.get('Approach'), bars.get('Around the green'), bars.get('Putting')]
        check(scheme + ': radar values equal the bar values', rv == want, (rv, want))
        check(scheme + ': radar sits above the bars', pg.evaluate("[...document.querySelectorAll('.wcell')].findIndex(e => e.classList.contains('w-sgradar')) + 1 === [...document.querySelectorAll('.wcell')].findIndex(e => e.classList.contains('w-sgbars'))"))
        check(scheme + ': zero ring is dashed', pg.locator('svg.sgradar circle[stroke-dasharray]').count() == 1)
        box = pg.locator('svg.sgradar').bounding_box()
        inside = pg.evaluate("""() => { const s = document.querySelector('svg.sgradar').getBoundingClientRect();
          return [...document.querySelectorAll('svg.sgradar text')].every(t => { const b = t.getBoundingClientRect(); return b.left >= s.left - 0.5 && b.right <= s.right + 0.5 && b.top >= s.top - 0.5 && b.bottom <= s.bottom + 0.5 }) }""")
        check(scheme + ': labels stay inside the chart at phone width', inside)
        if OUT: pg.locator('.w-sgradar').screenshot(path=str(OUT / f'radar_{scheme}_all.png'))
        pg.evaluate("() => { const T = window.__SL_TEST; T.state.scope = 'round'; T.state.viewId = 'd'; T.render() }")
        check(scheme + ': one round with earlier rounds shows the Pers outline', pg.locator('svg.sgradar polygon').count() == 2 and 'earlier rounds' in pg.inner_text('.w-sgradar'))
        if OUT: pg.locator('.w-sgradar').screenshot(path=str(OUT / f'radar_{scheme}_round.png'))
        pg.evaluate("() => { const T = window.__SL_TEST; T.state.scope = 'all'; T.state.sub = 'dash'; T.state.dash = [{id: 'sgradar', w: 'h'}]; T.render() }")
        check(scheme + ': available as a dashboard section', pg.locator('.dgrid svg.sgradar').count() == 1)
        check(scheme + ': no uncaught errors', not errs, '; '.join(errs))
        pg.close()
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

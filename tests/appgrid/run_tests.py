"""Approach by distance x lie grid in Breakdown (SG/shot, GIR, proximity, good/poor rates).
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/appgrid/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8736', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
# Per round: 9 par 3s (tee, 150-200 'd', GIR, 1st putt 'b' ~3 ft, 2 putts) and 9 par 4s (rough, 100-150 'c', holes 9-13 miss
# the green with a chip, holes 14-17 hit it). One par 4 has no lie logged.
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const p3 = () => Object.assign(T.newHole(3), {done: true, pen: 0, ap: 'd', gir: 'Y', putts: 2, pd: ['b', 'a'], score: 3});
  const p4 = (i) => Object.assign(T.newHole(4), {done: true, fw: 'R', lie: i === 17 ? null : 'R', pen: 0, dl: 130, ap: 'c',
    gir: i < 14 ? 'S' : 'Y', gd: i < 14 ? 'b' : null, gl: i < 14 ? 'a' : null, gc: 1, putts: i < 14 ? 2 : 2, pd: i < 14 ? ['c', 'a'] : ['e', 'a'], score: i < 14 ? 5 : 4});
  const R = (id, date) => ({id, date, course: 'C', nHoles: 18, rating: 72, slope: 113, yds: Array.from({length: 18}, (_, i) => i < 9 ? 170 : 400), cur: 18, finished: true,
    holes: Array.from({length: 18}, (_, i) => i < 9 ? p3() : p4(i))});
  s.rounds = [R('a', '2026-11-01'), R('b', '2026-11-08')];
  s.activeId = null; s.viewId = 'b'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'break'; T.render(); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8736/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.evaluate(SETUP)
    body = pg.inner_text('body')
    check('Grid renders', 'Approach by distance and lie: strokes gained per shot vs Tour' in body, body[:300])
    rows = pg.evaluate("""() => { const h = [...document.querySelectorAll('h3')].find(x => x.textContent.startsWith('Approach by distance and lie:'));
      const t = h.nextElementSibling; return [...t.querySelectorAll('tbody tr')].map(r => [...r.children].map(td => td.innerText.trim())) }""")
    grp = [r[0] for r in rows if len(r) == 1]
    check('Distance groups in order', len(grp) == 2 and grp[0].startswith('100–150 yds') and grp[1].startswith('150–200 yds'), grp)
    lie = {(r[0]): r for r in rows if len(r) == 7}
    check('Rough row counts 16 shots (lie-less hole left out)', lie.get('Rough', [None, ''])[1].startswith('16'), rows)
    check('Tee row counts 18 shots', lie.get('Tee', [None, ''])[1].startswith('18'), rows)
    check('GIR %: rough 6/16, tee 18/18', lie['Rough'][3].startswith('38%') and lie['Tee'][3].startswith('100%'), rows)
    check('Proximity on greens hit: tee 3 ft, rough 11 ft', lie['Tee'][4] == '3 ft' and lie['Rough'][4] == '11 ft', rows)
    check('Tee shots to 3 ft are good shots', lie['Tee'][5].startswith('100%') and lie['Tee'][6].startswith('0%'), rows)
    how = pg.evaluate("""() => { const h = [...document.querySelectorAll('h3')].find(x => x.textContent.startsWith('Approach by distance and lie:'));
      return h.querySelector('details').textContent }""")
    check('Left-out note counts the lie-less approaches', '2 approaches without a logged distance or lie are left out' in how, how[-200:])
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

"""Course conditions in Analysis: shown only when logged, as data with a Revise button; rounds without conditions are left
out of Scoring by conditions; conditions never change the numbers. Needs: pip install playwright && playwright install
chromium. Usage from the repo root: python3 tests/conditions/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8732', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
SETUP = """(conds) => { const T = window.__SL_TEST, s = T.state;
  const mk = (i, k) => Object.assign(T.newHole(4), {done: true, putts: 2, pd: ['d', 'a'], fw: 'H', lie: 'F', gir: 'Y', ap: 'd', dl: 150, score: 4 + ((i + k) % 3 === 0 ? 1 : 0)});
  s.rounds = conds.map((c, k) => ({id: 'r' + k, date: '2026-11-0' + (k + 1), course: 'C', nHoles: 18, rating: 72, slope: 113, yds: Array(18).fill(400), cond: c,
    holes: Array.from({length: 18}, (_, i) => mk(i, k)), cur: 18, finished: true}));
  s.activeId = null; s.view = 'summary'; s.sub = 'over'; s.tier = 'tour'; T.render() }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8732/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.evaluate(SETUP, [None, {'w': 'W', 'f': 'F'}, {'w': 'C', 'f': None}])
    view = lambda scope, vid=None: pg.evaluate(f"() => {{ const T = window.__SL_TEST; T.state.scope = '{scope}'; {'T.state.viewId = ' + repr(vid) + ';' if vid else ''} T.render() }}") or pg.inner_text('main')
    b = view('round', 'r0')
    check('Round without conditions: no Conditions section at all', 'Conditions' not in b and pg.locator('button[data-a=rcond]').count() == 0)
    b = view('round', 'r1')
    rows = pg.evaluate("(() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent.startsWith('Conditions')); return h ? [...h.nextElementSibling.querySelectorAll('tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()) : null })()")
    check('Round with conditions: shown as data rows (Wind Windy, Course Firm), no toggles', rows == ['Wind Windy', 'Course Firm'] and pg.locator('button[data-a=rcond]').count() == 0, rows)
    b = view('round', 'r2')
    rows = pg.evaluate("(() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent.startsWith('Conditions')); return [...h.nextElementSibling.querySelectorAll('tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()) })()")
    check('Only the conditions that were logged are listed (wind only)', rows == ['Wind Calm'], rows)
    pg.click('button[data-a=condedit]')
    check('Revise opens the Wind / Course choices', pg.locator('button[data-a=rcond]').count() == 6)
    pg.click('button[data-a=rcond][data-v="r2|f|S"]'); pg.click('button[data-a=condedit][data-v=""]')
    rows = pg.evaluate("(() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent.startsWith('Conditions')); return [...h.nextElementSibling.querySelectorAll('tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()) })()")
    check('Revise -> add Soft -> Done: shown as data again', rows == ['Wind Calm', 'Course Soft'] and pg.locator('button[data-a=rcond]').count() == 0, rows)
    pg.click('button[data-a=condedit]'); pg.click('button[data-a=rcond][data-v="r2|w|C"]'); pg.click('button[data-a=rcond][data-v="r2|f|S"]'); pg.click('button[data-a=condedit][data-v=""]')
    check('Clearing both removes the section', 'Conditions' not in pg.inner_text('main') and pg.evaluate("window.__SL_TEST.state.rounds.find(r => r.id === 'r2').cond") is None)
    # Several rounds
    pg.evaluate(SETUP, [None, {'w': 'W', 'f': 'F'}, {'w': 'C', 'f': None}])
    b = view('all')
    check('All rounds: Scoring by conditions has no "Not logged" rows', 'Scoring by conditions' in b and 'Not logged' not in b)
    tr = pg.evaluate("(() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent.startsWith('Scoring by conditions')); return [...h.nextElementSibling.querySelectorAll('tbody tr')].map(r => [r.children[0].textContent, r.children[1].textContent]) })()")
    check('...rows only for logged conditions, counting only rounds that logged them', tr == [['Wind: Calm', '1'], ['Wind: Windy', '1'], ['Course: Firm', '1']], tr)
    pg.evaluate(SETUP, [None, None, None]); b = view('all')
    check('No round has conditions: no Scoring by conditions section', 'Scoring by conditions' not in b and 'Conditions' not in b)
    # Conditions never change the numbers
    sg = lambda: pg.evaluate("(() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'); return [c.sg.tot, c.sg.ott, c.sg.app, c.sg.putt] })()")
    a = sg(); pg.evaluate("() => window.__SL_TEST.state.rounds.forEach(r => { r.cond = {w: 'W', f: 'F'} })"); b2 = sg()
    check('Conditions do not change strokes gained', a == b2, (a, b2))
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

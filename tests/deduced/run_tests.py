"""Deduced answers (filled in from earlier answers) are outlined, not filled, with a "Deduced from ... · tap to confirm" note.
Tapping one confirms it (never clears it). Guided Next / Done confirms what the card showed. Saved holes show no outlines.
A missed fairway or green suggests the dispersion side(s), stored only when tapped.
Usage from the repo root: python3 tests/deduced/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8749', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
START = """(a) => { const [mode, par] = a, T = window.__SL_TEST, s = T.state; s.entryMode = mode; s.entryHide = null;
  s.rounds = [{id: 'd', date: '2026-12-09', course: 'Deduce Downs', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(par)), cur: 0, finished: false}];
  s.activeId = 'd'; s.gPos = null; T.act('opthide', '*all'); T.act('nav', 'play') }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8749/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0]")
    act = lambda a, v: pg.evaluate(f"() => window.__SL_TEST.act('{a}', '{v}')")
    sug = lambda a: pg.evaluate(f"[...document.querySelectorAll('button[data-a={a}].sug')].map(b => b.dataset.v)")
    on = lambda a: pg.evaluate(f"[...document.querySelectorAll('button[data-a={a}].on')].map(b => b.dataset.v)")
    click = lambda a, v: pg.click(f'button[data-a={a}][data-v="{v}"]')

    # ---- All at once, par 4
    pg.evaluate(START, ['all', 4])
    check('Fresh hole: putts deduced from score (outlined 2), not filled', sug('putts') == ['2'] and on('putts') == [])
    check('Intended shapes outlined (not stored)', sug('shp') == ['T:i:st', 'A:i:st'] and H().get('iT') is None)
    check('Deduced buttons have a thick outline and no fill', pg.evaluate("(() => { const c = getComputedStyle(document.querySelector('button[data-a=putts].sug')); return [parseFloat(c.borderTopWidth) >= 2, c.backgroundColor === 'rgba(0, 0, 0, 0)' || c.backgroundColor === 'transparent'] })()") == [True, True])
    check('...with a "Deduced from … · tap to confirm" note', 'Deduced from your score · tap to confirm' in pg.inner_text('main'))
    click('fw', 'L')
    check('Missed left: lie deduced Rough (outlined)', sug('lie') == ['R'] and H()['lt'] == 0)
    check('Approach was: 2nd shot outlined', sug('an') == ['2'])
    check('Missed left: tee-shot dispersion suggests Left (nothing stored)', 'T:x:L' in sug('dsd') and H().get('xT') is None and not (H().get('dside') or {}).get('xT'))
    click('lie', 'R')
    check('Tapping the deduced lie confirms it (kept, now filled)', H()['lie'] == 'R' and H()['lt'] == 1 and on('lie') == ['R'] and sug('lie') == [])
    click('lie', 'R')
    check('Tapping it again (now confirmed) clears it as before', H()['lie'] is None)
    click('dsd', 'T:x:L')
    check('Tapping the suggested dispersion side stores it', (H().get('dside') or {}).get('xT') == 'L' and 'T:x:L' in on('dsd'))
    click('an', '2')
    check('Tapping the deduced "2nd shot" confirms it (stays 2nd, filled)', H().get('an') in (None, 2) and (H().get('cf') or {}).get('an') == 2 and on('an') == ['2'])
    click('putts', '2')
    check('Tapping deduced putts confirms them', H()['pt'] == 1 and on('putts') == ['2'] and sug('putts') == [])
    click('gir', 'SL')
    check('Approach short-left: dispersion suggests Left and Short', sorted(x for x in sug('dsd') if x.startswith('A:')) == ['A:x:L', 'A:y:S'])
    click('gir', 'OR')
    check('Approach long-right: Right and Long', sorted(x for x in sug('dsd') if x.startswith('A:')) == ['A:x:R', 'A:y:G'])
    click('gir', 'Y')
    check('Approach on the green: no dispersion suggestion', [x for x in sug('dsd') if x.startswith('A:')] == [])
    click('gir', 'S'); act('step', '1')
    check('Missed green: shots before the first putt deduced (outlined)', len(sug('gc')) == 1 and 'Deduced from score − putts' in pg.inner_text('main'))
    click('fw', 'H')
    check('Fairway hit: no tee dispersion suggestion beyond what was tapped', [x for x in sug('dsd') if x.startswith('T:')] == [])

    # ---- Par 5: approach distance from yards left
    pg.evaluate(START, ['all', 5])
    pg.evaluate("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; h.fw = 'H'; h.dl = 230; T.act('an', '2') }")
    hh = H()
    check('Par 5, went for it with yards left: approach distance deduced (outlined)', hh['ap'] is not None and sug('ap') == [hh['ap']], (hh['ap'], sug('ap')))
    click('ap', hh['ap'])
    check('Tapping it confirms (kept)', H()['ap'] == hh['ap'] and on('ap') == [hh['ap']])

    # ---- Saved holes show no outlines
    pg.evaluate("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; h.gir = 'Y'; h.pd = ['c', null]; T.act('save'); T.act('jump', 0) }")
    check('...putts and approach-was not outlined', sug('putts') == [] and sug('an') == [] and sug('gc') == [])

    # ---- Guided: Next confirms what the card showed
    pg.evaluate(START, ['guided', 4]); act('opthide', '*min')
    pg.click('.hsec[data-sec=drv] .sech'); pg.click('.gcard button[data-a=fw][data-v=R]'); pg.click('.gcard button[data-a=gnext]')
    pg.click('.hsec[data-sec=app] .sech'); pg.click('.gcard button[data-a=ap][data-v=c]')
    check('Guided approach card: 2nd shot outlined', sug('an') == ['2'])
    pg.click('.gcard button[data-a=gnext]')
    check('Next confirms approach-was', (H().get('cf') or {}).get('an') == 2)
    check('Lie card: Rough outlined', sug('lie') == ['R']); pg.click('.gcard button[data-a=gnext]')
    check('Next confirms the lie', H()['lt'] == 1 and H()['lie'] == 'R')
    pg.click('.gcard button[data-a=gir][data-v=Y]'); pg.click('.gcard button[data-a=gnext]')
    pg.click('.hsec[data-sec=put] .sech')
    check('Putts card: deduced 2 outlined (the only possible count)', sug('putts') == ['2'] and 'the only possible count' in pg.inner_text('.gcard'))
    pg.click('.gcard button[data-a=pd][data-v="0:c"]'); pg.click('.gcard button[data-a=gnext]')
    check('Done confirms putts', H()['pt'] == 1)

    check('No uncaught errors', not errs, errs)
    br.close()
srv.kill()
print(f'\n{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)

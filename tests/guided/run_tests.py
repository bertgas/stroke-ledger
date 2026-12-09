"""Guided hole entry: one question per card in shot order, auto-advance on tap, pre-selected answers confirmed by tapping them,
answers fixed by earlier ones skipped, optional details after, review card saves. Entry style switch on the hole and New round.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/guided/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8744', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
START = """(pars) => { const T = window.__SL_TEST, s = T.state;
  s.rounds = [{id: 'g', date: '2026-12-09', course: 'Guided Glen', nHoles: 18, holes: pars.map(p => Object.assign(T.newHole(p), p === 3 ? {lie: 'T'} : {})), cur: 0, finished: false}];
  s.activeId = 'g'; s.gPos = null; T.act('nav', 'play') }"""
PARS = [4, 4, 3] + [4] * 15
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8744/'); pg.evaluate('localStorage.clear()'); pg.reload()
    q = lambda: pg.evaluate("(document.querySelector('.gcard') || {}).dataset ? document.querySelector('.gcard').dataset.q : null")
    H = lambda i: pg.evaluate(f"window.__SL_TEST.state.rounds[0].holes[{i}]")
    tap = lambda a, v: pg.click(f'.gcard button[data-a={a}][data-v="{v}"]')
    pg.click('button[data-a=nav][data-v=play]')
    check('New round offers Entry style: All at once (default) / Guided', pg.locator('button[data-a=emode][data-v=all].on').count() == 1 and pg.locator('button[data-a=emode][data-v=guided]').count() == 1)
    pg.evaluate(START, PARS); pg.evaluate("() => window.__SL_TEST.act('opthide', '*min')")
    check('All at once: no guided card, sections and Score bar shown', q() is None and pg.locator('.hsec').count() == 4 and pg.locator('.scorebar').count() == 1)
    pg.click('.optbar button[data-a=emode][data-v=guided]')
    check('Switch on the hole: Guided shows one card, no sections or Score bar', q() == 'fw' and pg.locator('.hsec').count() == 0 and pg.locator('.scorebar').count() == 0)
    # Routine par 4, essentials only: fairway hit, approach, on the green, par, first putt, save
    n0 = 0
    tap('fw', 'H'); n0 += 1
    check('Fairway tap moves to approach distance', q() == 'ap')
    tap('ap', 'c'); n0 += 1
    check('Hit fairway on a 2nd-shot approach: fairway lie is fixed, lie card skipped', q() == 'gir' and H(0)['lie'] == 'F')
    tap('gir', 'Y'); n0 += 1
    check('Approach result moves to Score (separate entry)', q() == 'score' and pg.locator('.gcard .stepper').count() == 1)
    pg.click('.gcard button[data-a=gnext]'); n0 += 1
    check('Par + green hit fixes putts at 2: putts card skipped, lands on first putt', q() == 'pd' and H(0)['putts'] == 2 and H(0)['t'] == 1)
    tap('pd', '0:c'); n0 += 1
    check('First putt moves to review (no optional details on)', q() == 'end' and pg.locator('.gcard .hsec.shut').count() == 4)
    pg.click('.gcard button.cta[data-a=save]'); n0 += 1
    h0 = H(0)
    check(f'Routine par 4 saved in {n0} taps with fairway, approach, result, score, putts, putt distance', n0 == 6 and h0['done'] and h0['fw'] == 'H' and h0['ap'] == 'c' and h0['gir'] == 'Y' and h0['score'] == 4 and h0['putts'] == 2 and h0['pd'][0] == 'c', h0)
    check('Save lands on the next hole at its first question', pg.evaluate("window.__SL_TEST.state.rounds[0].cur") == 1 and q() == 'fw')
    # Missed fairway, missed green
    tap('fw', 'L'); tap('ap', 'd')
    check('Missed fairway: lie card shows Rough pre-selected, waiting for a confirm', q() == 'lie' and pg.locator('.gcard button[data-a=lie][data-v=R].on').count() == 1 and 'Pre-selected' in pg.inner_text('.gcard'))
    tap('lie', 'R')
    check('Tapping the pre-selected lie confirms it (kept, marked as yours) and moves on', q() == 'gir' and H(1)['lie'] == 'R' and H(1)['lt'] == 1)
    tap('gir', 'S')
    check('Missed green asks chip distance, then chip lie', q() == 'gd'); tap('gd', 'b'); check('...chip lie', q() == 'gl'); tap('gl', 'R')
    pg.click('.gcard button[data-a=step][data-v="1"]'); pg.click('.gcard button[data-a=gnext]')
    check('Bogey after a missed green: putts card offers a range', q() == 'putts' and pg.locator('.gcard button[data-a=putts]').count() >= 2)
    tap('putts', '1')
    check('Putts tap moves to first putt', q() == 'pd' and H(1)['putts'] == 1 and H(1)['gc'] == 2)
    pg.click('.gcard button[data-a=gback]')
    check('Back returns to the previous card with its answer shown', q() == 'putts' and pg.locator('.gcard button[data-a=putts][data-v="1"].on').count() == 1)
    tap('putts', '1')
    check('Re-tapping the shown answer just moves on', q() == 'pd' and H(1)['putts'] == 1)
    pg.click('.gdot[data-v=fw]')
    check('Progress dots jump to any question', q() == 'fw' and pg.locator('.gdot.done').count() >= 6)
    # Penalty: asks which shot
    pg.click('.gdot[data-v=score]'); pg.click('.gcard button[data-a=pen][data-v="1"]'); pg.click('.gcard button[data-a=gnext]')
    check('Penalty on the score card adds a which-shot question', q() == 'ps'); tap('ps', 'T')
    check('...then on to the open questions', q() in ('pd', 'putts', 'end'), q())
    # Top Save with gaps goes to the first missing question
    pg.evaluate("() => window.__SL_TEST.act('jump', 3)"); pg.click('.top button[data-a=save]')
    check('Top Save with gaps stays on the hole at the first missing question', pg.evaluate("window.__SL_TEST.state.rounds[0].cur") == 3 and q() == 'fw')
    # Par 3: tee lie fixed
    pg.evaluate("() => window.__SL_TEST.act('jump', 2)")
    check('Par 3: lands on approach distance (no fairway), tee lie fixed', q() == 'ap'); tap('ap', 'c')
    check('...and skips the lie card', q() == 'gir')
    # Optional details come after the required questions
    pg.evaluate("() => window.__SL_TEST.act('opthide', '*all')"); pg.evaluate("() => window.__SL_TEST.act('jump', 4)")
    tap('fw', 'H'); tap('ap', 'c'); tap('gir', 'Y'); pg.click('.gcard button[data-a=gnext]'); tap('pd', '0:c')
    seen = []
    for _ in range(6):
        if q() == 'end': break
        seen.append(q()); pg.click('.gcard button[data-a=gnext]')
    check('Optional details: one card per shot after the required ones, then review', seen == ['xT', 'xA', 'xP'] and q() == 'end', seen)
    pg.click('.gdot[data-v=xT]')
    check('Tee shot details card holds tee club, strike and shape', pg.locator('.gcard select[data-sel=tc]').count() == 1 and pg.locator('.gcard button[data-a=stk]').count() >= 2 and pg.locator('.gcard button[data-a=shg]').count() > 0)
    # Mode is remembered
    pg.reload(); pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
    check('Guided is remembered after reopening the app', pg.locator('.gcard').count() == 1 and pg.evaluate("window.__SL_TEST.state.entryMode") == 'guided')
    check('Cloud sync carries the entry style', pg.evaluate("window.__SL_TEST.exportText()").find('"entryMode":"guided"') >= 0)
    pg.click('.optbar button[data-a=emode][data-v=all]')
    check('Back to All at once: sections collapsed, Score bar back', pg.locator('.gcard').count() == 0 and pg.locator('.hsec.shut').count() == 4 and pg.locator('.scorebar').count() == 1)
    pg.click('.optbar button[data-a=emode][data-v=guided]')
    # Narrow phone: nothing spills sideways
    for W in (320, 390):
        pg.set_viewport_size({'width': W, 'height': 700}); pg.evaluate("() => window.__SL_TEST.render()")
        ov = pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1 && [...document.querySelectorAll('.optbar button, .gcard .gnav button')].every(b => { const r = b.getBoundingClientRect(); return r.right <= innerWidth + 1 && r.width > 0 })")
        check(f'{W}px: optional-details bar and card buttons fit on screen', ov)
        pg.screenshot(path=f'/tmp/guided{W}.png')
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

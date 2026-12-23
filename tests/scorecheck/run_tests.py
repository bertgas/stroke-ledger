"""Score changed after a hole was entered: the sections that could absorb the change are flagged and block Save until checked.
Guided: Done from any card once the section's required answers are in.
Usage from the repo root: python3 tests/scorecheck/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8746', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
START = """(mode) => { const T = window.__SL_TEST, s = T.state; s.entryMode = mode; s.entryHide = null;
  s.rounds = [{id: 'g', date: '2026-12-09', course: 'Check Creek', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
  s.activeId = 'g'; s.gPos = null; T.act('opthide', '*min'); T.act('nav', 'play') }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8746/'); pg.evaluate('localStorage.clear()'); pg.reload()
    q = lambda: pg.evaluate("(document.querySelector('.gcard') || {dataset: {}}).dataset.q || null")
    H = lambda i: pg.evaluate(f"window.__SL_TEST.state.rounds[0].holes[{i}]")
    cur = lambda: pg.evaluate("window.__SL_TEST.state.rounds[0].cur")
    tap = lambda a, v: pg.click(f'.gcard button[data-a={a}][data-v="{v}"]')
    nxt = lambda: pg.click('.gcard button[data-a=gnext]')
    opn = lambda k: pg.click(f'.hsec[data-sec={k}] .sech')
    step = lambda v: pg.click(f'.scorebar button[data-a=step][data-v="{v}"]')
    save = lambda: pg.click('.top button[data-a=save]')
    jump = lambda i: pg.evaluate(f"() => window.__SL_TEST.act('jump', {i})")
    sgo = lambda: pg.evaluate("[...document.querySelectorAll('.hsec')].map(e => e.dataset.sec + ':' + ((e.querySelector('.sgo') || {}).textContent || '▾'))")

    # ---- Guided
    pg.evaluate(START, 'guided')
    opn('drv'); tap('fw', 'H'); nxt(); opn('app'); tap('ap', 'c')
    check('Guided: Done shows on a non-last card only once the section is answered', pg.locator('.gcard .gclose').count() == 0); nxt()
    tap('gir', 'Y'); nxt()
    # Optional details off, so Approach has 2 cards: revisit the first with everything answered
    opn('app')
    check('Guided: first card of an answered section offers Done next to Next', q() == 'ap' and pg.locator('.gcard .gclose').count() == 1 and pg.locator('.gcard .gnext').inner_text().startswith('Next'))
    pg.click('.gcard .gclose')
    check('Guided: Done returns to the sections from any card', q() is None)
    opn('put'); tap('pd', '0:c'); nxt()
    step(1)
    check('Score change after putts were entered flags sections', H(0).get('rc', {}).get('k') is not None, H(0).get('rc'))
    step(-1)
    check('Back to the old score clears the flags', 'rc' not in H(0))
    save()
    check('Hole saved, next hole', H(0)['done'] and cur() == 1)
    jump(0); step(1)
    rc = H(0).get('rc') or {}
    check('Saved par 4, green hit, score +1: putts, penalty and approach flagged', sorted(rc.get('k', [])) == ['app', 'pen', 'putts'] and rc.get('from') == 4, rc)
    check('Section buttons say Check', sgo() == ['drv:Edit ›', 'app:Check ›', 'atg:▾', 'put:Check ›'], sgo())
    body = pg.inner_text('body')
    check('Save message lists what to check', 'Score changed from 4 to 5. Check before saving: Approach, Putting, Penalty strokes' in body)
    check('Penalty field is flagged on the sections screen', pg.locator('#rc-pen').count() == 1)
    save()
    check('Save is blocked and opens the first section to check (Approach)', cur() == 0 and not pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].rc") is None and q() == 'ap')
    check('Guided card shows the score-change flag', 'Score changed from 4 to 5' in pg.inner_text('.gcard'))
    pg.click('.gcard .gclose')
    check('Done on the approach card checks Approach', 'app' not in H(0)['rc']['k'] and q() is None)
    opn('put')
    check('Putts were re-fit to the new score: 3 putts', H(0)['putts'] == 3 and q() == 'putts')
    nxt()
    check('Done on Putting checks Putting', 'putts' not in H(0)['rc']['k'])
    save()
    check('Save with only the penalty left scrolls to the penalty field, still on hole 1', cur() == 0 and q() is None)
    pg.click('#rc-pen button[data-a=rcok]')
    check('"No change" on penalties clears the last flag', 'rc' not in H(0))
    save()
    check('Then Save moves on', cur() == 1 and H(0)['done'] and H(0)['score'] == 5)

    # ---- Missed green: shots before the first putt goes with Putting in Guided
    jump(1); opn('drv'); tap('fw', 'L'); nxt(); opn('app'); tap('ap', 'd'); nxt(); nxt(); tap('gir', 'S'); nxt()
    opn('atg'); tap('gd', 'b'); nxt(); tap('gl', 'R'); nxt(); step(1); opn('put'); tap('putts', '1'); tap('pd', '0:b'); nxt(); save()
    jump(1); step(1)
    check('Missed green: shots before the first putt flagged too', 'gc' in H(1)['rc']['k'])
    check('Guided: it lives on the Putts card, so Around the green is not flagged', 'atg:▾' not in sgo() and sgo()[2].startswith('atg:Edit'), sgo())
    step(-1)

    # ---- All at once
    pg.click('.optbar button[data-a=emode][data-v=all]')
    jump(0); step(-1)
    check('All at once: flags after editing a saved hole', H(0).get('rc', {}).get('from') == 5)
    check('...section summary says what it needs', 'needs a check (score changed)' in pg.inner_text('.hsec[data-sec=put] .sech'))
    opn('put')
    check('Open flagged section shows the check line', pg.locator('#rc-put').count() == 1)
    b = pg.evaluate("(() => { const e = document.querySelector('#rc-put .rcb'), r = e.getBoundingClientRect(), c = getComputedStyle(e); return [r.height >= 44, r.right <= innerWidth, c.backgroundColor !== 'rgba(0, 0, 0, 0)', e.textContent] })()")
    check('No change is a solid, full-size button', b == [True, True, True, '✓ No change'], b)
    pg.click('#rc-put button[data-a=rcok]')
    check('"No change" checks Putting', 'putts' not in H(0)['rc']['k'])
    opn('app'); opn('app')
    check('Closing an open flagged section checks it', 'app' not in H(0)['rc']['k'])
    pg.click('button[data-a=pen][data-v="1"]')
    check('Setting a penalty checks Penalty strokes', 'rc' not in H(0) and H(0)['pen'] == 1)

    check('No uncaught errors', not errs, errs)
    br.close()
srv.kill()
print(f'\n{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)

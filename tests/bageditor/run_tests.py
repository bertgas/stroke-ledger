"""One bag editor (clubs + yardages): opened from the pinned round-entry bar, New round, and Caddy → My bag. None in the sections.
Usage from the repo root: python3 tests/bageditor/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8756', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
START = """(mode) => { const T = window.__SL_TEST, s = T.state; s.entryMode = mode; s.bagOpen = false; s.gPos = null;
  s.rounds = [{id: 'b', date: '2026-12-10', course: 'Bag Brook', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
  s.activeId = 'b'; T.act('opthide', '*all'); T.act('nav', 'play') }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8756/'); pg.evaluate('localStorage.clear()'); pg.reload()
    for mode in ['all', 'guided']:
        pg.evaluate(START, mode)
        check(f'{mode}: no bag button inside the sections', pg.locator('.hsec button[data-a=bagopen], .gcard button[data-a=bagopen]').count() == 0)
        if mode == 'guided':
            pg.click('.hsec[data-sec=app] .sech')
            check('guided: no bag button on the approach cards either', pg.locator('.gcard button[data-a=bagopen]').count() == 0)
            pg.click('.gcard button[data-a=gback]')
        check(f'{mode}: Bag button in the pinned top bar', pg.locator('.freeze .top button[data-a=bagopen]').count() == 1)
        pg.evaluate("window.scrollTo(0, 600)"); pg.click('.freeze .top button[data-a=bagopen]'); pg.wait_for_timeout(100)
        check(f'{mode}: opens My bag as its own page: hole, sections, Finish, Save and score hidden', pg.locator('#bagsheet').count() == 1 and pg.locator('.hsec, .gcard, .holehead, .scorebar, .strip, .freeze button[data-a=save], .freeze button[data-a=finish]').count() == 0)
        check(f'{mode}: ...at the top of the page', pg.evaluate("window.scrollY") == 0)
        bb = pg.locator('.freeze .top button[data-a=bagopen]')
        check(f'{mode}: Bag button is lit and reads "Bag ✕"', bb.inner_text() == 'Bag ✕' and 'on' in bb.get_attribute('class') and bb.get_attribute('aria-pressed') == 'true'
              and pg.evaluate("getComputedStyle(document.querySelector('.freeze .top button[data-a=bagopen]')).backgroundColor") != pg.evaluate("getComputedStyle(document.querySelector('.freeze .top')).backgroundColor"))
        check(f'{mode}: page says to tap Bag ✕ to go back to the hole', 'Tap Bag ✕ at the top to go back to hole 1.' in pg.inner_text('#bagsheet'))
        check(f'{mode}: one editor holds clubs and yardages', pg.locator('#bagsheet input[data-bag]').count() >= 10 and pg.locator('#bagsheet input[data-cc$=":c"]').count() == pg.locator('#bagsheet input[data-bag]').count() and pg.locator('#bagsheet button[data-a=baguse]').count() >= 20)
        pg.click('.freeze .top button[data-a=bagopen]')
        check(f'{mode}: tapping Bag ✕ again goes back to the hole', pg.locator('#bagsheet').count() == 0 and pg.locator('.holehead').count() == 1 and not pg.evaluate("window.__SL_TEST.state.bagOpen") and pg.locator('.freeze .top button[data-a=bagopen]').inner_text() == 'Bag')
        pg.click('.freeze .top button[data-a=bagopen]'); pg.click('#bagsheet .acts button[data-a=bagopen]')
        check(f'{mode}: "Back to hole 1" at the bottom does the same', pg.locator('#bagsheet').count() == 0 and pg.locator('.holehead').count() == 1)
    # Edits made from the round show up in Caddy → My bag (same data)
    pg.evaluate(START, 'all'); pg.click('.freeze .top button[data-a=bagopen]')
    k = pg.evaluate("window.__SL_TEST.state.bag ? window.__SL_TEST.state.bag[2] : document.querySelectorAll('#bagsheet input[data-bag]')[2].dataset.bag")
    pg.fill(f'#bagsheet input[data-cc="{k}:c"]', '207'); pg.press(f'#bagsheet input[data-cc="{k}:c"]', 'Tab'); pg.wait_for_timeout(100)
    pg.fill(f'#bagsheet input[data-bag="{k}"]', 'Mini driver'); pg.press(f'#bagsheet input[data-bag="{k}"]', 'Tab'); pg.wait_for_timeout(100)
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('nav', 'caddy'); T.act('cdsub', 'bag') }")
    check('Leaving the round closes the bag page', not pg.evaluate("window.__SL_TEST.state.bagOpen"))
    check('Caddy tab is called My bag', pg.locator('.freeze button[data-a=cdsub][data-v=bag]').inner_text() == 'My bag')
    check('Caddy → My bag is the same editor (clubs, Tee/Approach, carries)', pg.locator('input[data-bag]').count() >= 10 and pg.locator('button[data-a=baguse]').count() >= 20 and pg.locator('#bagsheet .bagtop').count() == 0)
    check('Carry typed during a round shows in Caddy', pg.input_value(f'input[data-cc="{k}:c"]') == '207')
    check('Rename made during a round shows in Caddy', pg.input_value(f'input[data-bag="{k}"]') == 'Mini driver')
    pg.click(f'button[data-a=baguse][data-v="a:{k}"]')
    pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
    check('Approach toggle made in Caddy applies to the round dropdown', pg.locator('select[data-sel=ac] option', has_text='Mini driver').count() == 0)
    # New round uses the same editor
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.bagOpen = false; T.act('nav', 'setup'); T.act('bagopen') }")
    check('New round: My bag opens the same editor', pg.locator('#bagsheet input[data-cc$=":c"]').count() >= 10)
    # Narrow phone: the top bar still fits
    pg.set_viewport_size({'width': 320, 'height': 700}); pg.evaluate(START, 'all')
    check('320px: pinned top bar fits with Bag added', pg.evaluate("(() => { const t = document.querySelector('.freeze .top'); return t.scrollWidth <= t.clientWidth + 1 })()"))
    check('...saved count is shown first', pg.inner_text('.freeze .top .sub').startswith('0/18 saved'))
    pg.click('.freeze .top button[data-a=bagopen]')
    check('320px: lit Bag ✕ fits', pg.evaluate("(() => { const t = document.querySelector('.freeze .top'); return t.scrollWidth <= t.clientWidth + 1 })()"))
    pg.click('.freeze .top button[data-a=bagopen]')
    check('Grid button is gone: Bag, Finish, Save', pg.evaluate("[...document.querySelectorAll('.freeze .top .acts button')].map(b => b.dataset.a)") == ['bagopen', 'finish', 'save'])
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('nav', 'quick') }")
    check('An old link to the Grid screen lands on the hole view', pg.evaluate("window.__SL_TEST.state.view") == 'play' and pg.locator('.freeze .holehead').count() == 1)
    check('No uncaught errors', not errs, errs)
    br.close()
srv.kill()
print(f'\n{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)

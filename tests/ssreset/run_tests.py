"""SG Calc: the Reset button returns every input to its default (Tee start, Fairway finish, no distances, 0 penalty) and clears the result.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/ssreset/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8808', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for W, H in [(320, 640), (390, 844), (1440, 900)]:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8808/'); pg.evaluate('localStorage.clear()'); pg.reload()
        pg.click('button[data-a=nav][data-v=shot]')
        b = pg.locator('button[data-a=ssreset]')
        check(f'{W}px: Clear all button shown', b.count() == 1 and b.inner_text() == 'Clear all' and b.is_visible())
        h1 = pg.locator('main h1').bounding_box(); bb = b.bounding_box()
        check(f'{W}px: Reset sits on the title row, inside the screen', abs((h1['y'] + h1['height'] / 2) - (bb['y'] + bb['height'] / 2)) < 12 and bb['x'] + bb['width'] <= W, (h1, bb))
        pg.click('button[data-a=ssl][data-v=R]'); pg.fill('#f-ssd', '150'); pg.click('button[data-a=sel][data-v=G]'); pg.fill('#f-sed', '20'); pg.click('button[data-a=spen][data-v="1"]')
        check(f'{W}px: result shows before reset', 'Strokes gained vs Tour' in pg.inner_text('#ssout'))
        b.click()
        sh = pg.evaluate('window.__SL_TEST.state.shot')
        check(f'{W}px: nothing left in state', sh == {'sl': None, 'sd': '', 'el': None, 'ed': '', 'pen': None}, sh)
        check(f'{W}px: inputs empty, nothing selected', pg.input_value('#f-ssd') == '' and pg.input_value('#f-sed') == ''
              and pg.locator('main .seg button.on').count() == 0)
        check(f'{W}px: result cleared', 'Strokes gained vs Tour' not in pg.inner_text('#ssout'))
        if W != 390: continue
        nx = lambda: pg.evaluate("(() => { const L = [...document.querySelectorAll('.nextq')]; if (L.length !== 1) return L.length; const e = L[0]; return e.id || e.querySelector('button').dataset.a })()")
        check('Cleared: start lie outlined, says what is needed', nx() == 'ssl' and 'Still needed: start lie, start distance, where it finished, distance after' in pg.inner_text('#ssout'), nx())
        pg.click('button[data-a=ssl][data-v=R]'); check('→ start distance', nx() == 'f-ssd', nx())
        pg.locator('#f-ssd').press_sequentially('150'); check('→ finished, box keeps focus', nx() == 'sel' and pg.evaluate('document.activeElement.id') == 'f-ssd', nx())
        pg.click('button[data-a=sel][data-v=G]'); check('→ distance after', nx() == 'f-sed', nx()); pg.fill('#f-sed', '20')
        r0 = pg.inner_text('#ssout'); check('Result without tapping a penalty; penalty outlined as optional', 'Strokes gained vs Tour' in r0 and 'penalty' not in r0 and nx() == 'spen', (nx(), r0))
        pg.click('button[data-a=spen][data-v="0"]'); check('Penalty 0: same result, no outline', pg.inner_text('#ssout') == r0 and nx() == 0, nx())
        pg.click('button[data-a=sel][data-v=H]'); check('Holed needs no distance', 'Strokes gained vs Tour' in pg.inner_text('#ssout'))
        pg.click('main details.how summary'); check('Method opens as a popup', 'expected strokes' in pg.inner_text('.popb')); pg.click('.popx')
        pg.evaluate("() => { const T = window.__SL_TEST; T.state.autoNext = false; T.act('ssreset') }"); check('Auto-next off: no outline', nx() == 0, nx())
    check('no page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

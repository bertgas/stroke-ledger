"""SG Calc: the Reset button returns every input to its default (Tee start, Fairway finish, no distances, 0 penalty) and clears the result.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/ssreset/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8731', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for W, H in [(320, 640), (390, 844), (1440, 900)]:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8731/'); pg.evaluate('localStorage.clear()'); pg.reload()
        pg.click('button[data-a=nav][data-v=shot]')
        b = pg.locator('button[data-a=ssreset]')
        check(f'{W}px: Clear all button shown', b.count() == 1 and b.inner_text() == 'Clear all' and b.is_visible())
        h1 = pg.locator('main h1').bounding_box(); bb = b.bounding_box()
        check(f'{W}px: Reset sits on the title row, inside the screen', abs((h1['y'] + h1['height'] / 2) - (bb['y'] + bb['height'] / 2)) < 12 and bb['x'] + bb['width'] <= W, (h1, bb))
        pg.click('button[data-a=ssl][data-v=R]'); pg.fill('#f-ssd', '150'); pg.click('button[data-a=sel][data-v=G]'); pg.fill('#f-sed', '20'); pg.click('button[data-a=spen][data-v="1"]')
        check(f'{W}px: result shows before reset', 'Strokes gained vs Tour' in pg.inner_text('#ssout'))
        b.click()
        sh = pg.evaluate('window.__SL_TEST.state.shot')
        check(f'{W}px: state back to defaults', sh == {'sl': 'T', 'sd': '', 'el': 'F', 'ed': '', 'pen': 0}, sh)
        check(f'{W}px: inputs and segments back to defaults', pg.input_value('#f-ssd') == '' and pg.input_value('#f-sed') == ''
              and pg.locator('button[data-a=ssl][data-v=T].on').count() == 1 and pg.locator('button[data-a=sel][data-v=F].on').count() == 1
              and pg.locator('button[data-a=spen][data-v="0"].on').count() == 1)
        check(f'{W}px: result cleared', 'Strokes gained vs Tour' not in pg.inner_text('#ssout'))
    check('no page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

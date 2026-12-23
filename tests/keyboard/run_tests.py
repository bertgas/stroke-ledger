"""Keyboard: on a phone, the tab bar, Score bar and sync/update chips hide while a typing field has focus (iOS otherwise strands
fixed bars mid-screen when you scroll with the keyboard open) and come back on blur. Desktop and non-typing controls unaffected.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/keyboard/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8802', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
navvis = "getComputedStyle(document.querySelector('nav')).display !== 'none'"
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8802/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.click('button[data-a=nav][data-v=shot]')
    check('phone: tab bar shown before typing', pg.evaluate(navvis))
    pg.focus('#f-ssd'); pg.wait_for_timeout(50)
    check('phone: tab bar hidden while typing', not pg.evaluate(navvis))
    pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(250)
    check('phone: tab bar back after keyboard closes', pg.evaluate(navvis))
    # Start a round: Score bar hides while typing hole length etc., and sits on the tab bar again afterwards
    pg.click('button[data-a=nav][data-v=play]'); pg.click('button[data-a=start]'); pg.wait_for_timeout(100)
    inp = pg.locator('main input[type=number]:visible').first
    if inp.count():
        sb = "(()=>{const b=document.querySelector('.scorebar');return b&&getComputedStyle(b).display!=='none'})()"
        before = pg.evaluate("Math.round(document.querySelector('.scorebar').getBoundingClientRect().bottom)")
        inp.focus(); pg.wait_for_timeout(50)
        check('phone: Score bar hidden while typing', not pg.evaluate(sb))
        pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(500)
        after = pg.evaluate("Math.round(document.querySelector('.scorebar').getBoundingClientRect().bottom)")
        check('phone: Score bar back in place on the tab bar', pg.evaluate(sb) and before == after, (before, after))
    rng = pg.locator('input[type=range]')
    # Regression (Dec 2026): a focused field removed by a render never fires focusout on iOS, which left the bars hidden everywhere.
    # Simulate: set the keyboard flag with a field focused, suppress focusout, then remove the field with a render.
    pg.focus('main input:visible'); pg.wait_for_timeout(50)
    pg.evaluate("document.addEventListener('focusout', e => e.stopImmediatePropagation(), {capture: true, once: true}); window.__SL_TEST.state.view = 'summary'; window.__SL_TEST.render()")
    pg.wait_for_timeout(100)
    check('phone: tab bar back when a render removes the focused field (no focusout)', pg.evaluate(navvis) and not pg.evaluate("document.documentElement.classList.contains('kb')"))
    pg.close(); ctx.close()
    pg = br.new_page(viewport={'width': 1440, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8802/'); pg.click('button[data-a=nav][data-v=shot]')
    pg.focus('#f-ssd'); pg.wait_for_timeout(50)
    check('desktop: sidebar stays while typing', pg.evaluate(navvis))
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

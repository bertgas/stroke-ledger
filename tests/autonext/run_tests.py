"""Auto-next in All at once: after a tap answers a required field, the page moves to the next open one. Off switch, no move on corrections.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/autonext/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8771', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}, has_touch=True); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8771/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js: pg.evaluate(js)
    def hole(par, yds=400, extra=''):
        T("""([par, yds]) => { const T = window.__SL_TEST, s = T.state; s.view = 'play'; s.entryMode = 'all'; s.entryHide = null; s.optPanel = false; s.secOpen = null; s.secHole = null;
          s.rounds = [{id: 'r' + Math.random(), date: '2026-12-23', course: 'C', nHoles: 18, yds: Array(18).fill(yds), holes: Array.from({length: 18}, () => T.newHole(par)), cur: 0, finished: false}];
          s.activeId = s.rounds[0].id; T.render(); window.scrollTo(0, 0) }""" .replace('([par, yds]) =>', f'() => {{ const [par, yds] = [{par}, {yds}]; return (() =>') + ')() }')
    def tap(a, v): pg.click(f'button[data-a={a}][data-v="{v}"]'); pg.wait_for_timeout(1100)
    # The outlined control's action, and whether it sits clear of the frozen header and the Score bar
    def nx(): return T("""() => { const e = document.querySelector('.nextq'); if (!e) return null; const c = e.querySelector('button[data-a],input'), b = e.getBoundingClientRect();
        return [c.dataset.a || c.dataset.hf || 'hl', b.top >= document.querySelector('.freeze').getBoundingClientRect().bottom && b.bottom <= document.querySelector('.scorebar').getBoundingClientRect().top] }""")
    opened = lambda: T("[...document.querySelectorAll('.hsec:not(.shut)')].map(e => e.dataset.sec)")
    # ---------- Par 4, missed fairway and green ----------
    hole(4); pg.click('.hsec[data-sec=drv] .sech'); tap('fw', 'L')
    check('Fairway → approach distance, Approach opened, in view', nx() == ['ap', True] and opened() == ['drv', 'app'], (nx(), opened()))
    if len(sys.argv) > 2: pg.screenshot(path=sys.argv[2] + '/an1.png')
    y = T('scrollY'); tap('ap', 'c')
    check('Distance → lie, already in view: outlined, no scroll', nx() == ['lie', True] and T('scrollY') == y, (nx(), y, T('scrollY')))
    tap('lie', 'R'); check('Lie → approach result', nx() == ['gir', True], nx())
    tap('gir', 'S'); check('Missed green → chip distance', nx() == ['gd', True] and 'atg' in opened(), nx())
    tap('gd', 'b'); check('Chip distance → chip lie', nx() == ['gl', True], nx())
    tap('gl', 'R'); n = nx(); check('Chip lie → putting', n in (['putts', True], ['pd', True]), n)
    if n[0] == 'putts': tap('putts', 1); check('Putts → first putt distance', nx() == ['pd', True], nx())
    if len(sys.argv) > 2: pg.screenshot(path=sys.argv[2] + '/an2.png')
    y = T('scrollY'); tap('pd', '0:c'); check('Everything answered: stops', nx() is None and T('scrollY') == y, (nx(), y, T('scrollY')))
    y = T('scrollY'); T("document.querySelector('button[data-a=gir][data-v=L]').scrollIntoView({block: 'center'})"); y = T('scrollY'); tap('gir', 'L')
    check('Changing an answer: stays put', nx() is None and T('scrollY') == y, (nx(), y, T('scrollY')))
    # ---------- Skips and other pars ----------
    hole(4); pg.click('.hsec[data-sec=drv] .sech'); tap('fw', 'H'); tap('ap', 'c')
    check('Fairway hit: lie is known, goes to approach result', nx() == ['gir', True], nx())
    tap('gir', 'Y'); check('Green hit: skips around the green', nx()[0] in ('putts', 'pd') and 'atg' not in opened(), (nx(), opened()))
    hole(5, 520); pg.click('.hsec[data-sec=drv] .sech'); tap('fw', 'H'); check('Par 5: goes to yards left, keyboard not opened', nx() == ['dl', True] and T('document.activeElement.tagName') != 'INPUT', nx())
    hole(3, 160); pg.click('.hsec[data-sec=app] .sech'); tap('gir', 'SL'); check('Par 3: result → chip distance', nx() == ['gd', True], nx())
    # ---------- Cancel, off, guided ----------
    hole(4); pg.click('.hsec[data-sec=drv] .sech'); pg.click('button[data-a=fw][data-v=H]'); pg.evaluate("document.dispatchEvent(new Event('touchstart'))"); pg.wait_for_timeout(700)
    check('Touching the screen before it moves cancels it', nx() is None and opened() == ['drv'], (nx(), opened()))
    hole(4); pg.click('.hsec[data-sec=drv] .sech'); pg.click('button[data-a=optpanel]')
    if len(sys.argv) > 2: pg.wait_for_timeout(700); pg.screenshot(path=sys.argv[2] + '/an3.png')
    pg.click('button[data-a=autonext]'); pg.click('.optdone'); tap('fw', 'H')
    check('Switched off: nothing moves', nx() is None and opened() == ['drv'] and T('window.__SL_TEST.state.autoNext') is False)
    check('Backup carries the switch', '"autoNext":false' in T('window.__SL_TEST.exportText()'))
    pg.reload(); check('Remembered after reopening', T('window.__SL_TEST.state.autoNext') is False)
    T("() => { const T = window.__SL_TEST; T.state.autoNext = true; T.act('emode', 'guided'); T.act('optpanel') }")
    check('Guided: no Auto-next switch', pg.locator('button[data-a=autonext]').count() == 0)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

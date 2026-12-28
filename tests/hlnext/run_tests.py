"""Highlight next in All at once: the next open field, required or optional, is outlined; a finished section folds and the next opens.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/hlnext/run_tests.py ."""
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
    ys = []
    def tap(a, v):
        b = pg.locator(f'.hsec button[data-a={a}][data-v="{v}"]'); b.scroll_into_view_if_needed(); y, o = T('scrollY'), opened(); b.evaluate('e => e.click()'); pg.wait_for_timeout(450)
        if opened() == o: ys.append(T('scrollY') - y)
    # What is outlined: a section header, an optional block's cover, or a control (by action / field)
    def nx(): return T("""() => { const L = [...document.querySelectorAll('.nextq')]; if (L.length !== 1) return L.length; const e = L[0];
        if (e.matches('.hsec')) return 'sec:' + e.dataset.sec; if (e.matches('.optf')) return 'opt:' + e.dataset.opt; if (e.matches('.mgw')) return 'mental';
        const c = e.matches('select,input') ? e : e.querySelector('button[data-a],input'), d = c.dataset;
        return d.sel || d.hf || (d.hl && 'hl') || d.a + (/^(pd|stk|shp|dsd|dst|pk)$/.test(d.a) ? ':' + d.v.replace(/:[^:]*$/, '') : '') }""")
    opened = lambda: T("[...document.querySelectorAll('.hsec:not(.shut)')].map(e => e.dataset.sec)")
    sec = lambda k: pg.locator(f'.hsec[data-sec={k}] .sech').evaluate('e => e.click()')
    shot = lambda n: len(sys.argv) > 2 and pg.screenshot(path=f'{sys.argv[2]}/hl{n}.png')
    # ---------- Par 4, default optional details ----------
    hole(4); check('New hole: Driving outlined, nothing opened', nx() == 'sec:drv' and opened() == [], (nx(), opened()))
    sec('drv'); check('Driving opened: fairway', nx() == 'fw', nx())
    tap('fw', 'L'); check('Fairway → the optional block; Approach stays folded', nx() == 'opt:drv' and opened() == ['drv'], (nx(), opened())); shot(1)
    pg.locator('.optfo[data-v=drv]').evaluate('e => e.click()'); check('Optional details opened: strike is next (tee club is prefilled)', nx() == 'stk:T', nx()); shot(2)
    tap('stk', 'T:S'); check('Strike → yards left', nx() == 'dl', nx())
    pg.fill('input[data-hf=dl]', '145'); pg.locator('input[data-hf=dl]').dispatch_event('change'); pg.wait_for_timeout(100)
    check('Yards left typed: drive distance is worked out, on to Approach', nx() == 'sec:app', nx())
    sec('app'); check('Approach: distance already set, lie needs confirming', nx() == 'lie', nx())
    tap('lie', 'R'); check('Lie → result', nx() == 'gir', nx()); tap('gir', 'S'); check('Result → optional block', nx() == 'opt:app', nx())
    sec('atg'); check('Skipping optional details: opening the next section moves on', nx() == 'gd', nx())
    tap('gd', 'b'); check('Chip distance → chip lie', nx() == 'gl', nx()); tap('gl', 'R'); check('Chip lie → optional block', nx() == 'opt:atg', nx())
    sec('put'); check('Putting opened: putts', nx() == 'putts', nx()); tap('putts', 1); check('Putts → first putt distance', nx() == 'pd:0', nx()); shot(3)
    tap('pd', '0:c'); check('First putt distance → optional block', nx() == 'opt:put', nx())
    pg.locator('.optfo[data-v=put]').evaluate('e => e.click()'); tap('pk', '0:S'); check('Nothing open after it and nothing required left: no outline', nx() == 0, nx())
    tap('gir', 'S'); check('Tapping an earlier answer: outline follows from there', nx() == 'opt:app', nx())
    # ---------- Required left behind ----------
    hole(4); sec('put'); tap('putts', 2); tap('pd', '0:c'); pg.locator('.optfo[data-v=put]').evaluate('e => e.click()')
    for _ in range(12):
        n = nx()
        if not isinstance(n, str) or n.startswith('sec:'): break
        T("document.querySelector('.nextq button').click()")
    check('Past the end: back to the first required one', nx() == 'sec:drv', nx())
    # ---------- Every optional on ----------
    hole(4); T("() => window.__SL_TEST.act('opthide', '*all')"); sec('drv'); tap('fw', 'H'); pg.locator('.optfo[data-v=drv]').evaluate('e => e.click()')
    tap('stk', 'T:S'); check('Shape: carried-over intent skipped, start line next', nx() == 'shp:T:l', nx())
    tap('shp', 'T:l:O'); check('Then curve', nx() == 'shp:T:o', nx()); tap('shp', T("document.querySelector('.hsec button[data-a=shp][data-v^=\"T:o:\"]').dataset.v"))
    check('Then dispersion', nx() == 'dsd:T:x', nx()); tap('dsd', 'T:x:L'); check('Side picked: its yards next', nx() == 'dst:T:x', nx())
    tap('dst', 'T:x:5'); check('Then yards left', nx() == 'dl', nx()); pg.fill('.hsec [data-hf=dl]', '150'); pg.keyboard.press('Tab'); check('Mental game last', nx() == 'mental', nx())
    # ---------- Other pars ----------
    hole(3, 160); check('Par 3 starts on Approach', nx() == 'sec:app', nx())
    hole(5, 520); sec('drv'); tap('fw', 'H'); check('Par 5: yards left, keyboard not opened', nx() == 'dl' and T('document.activeElement.tagName') != 'INPUT', nx())
    check('No tap scrolls the page unless a section was finished', not any(ys), ys)
    # ---------- Finished section folds, next opens and snaps ----------
    def snap(k): return T(f"() => {{ const e = document.querySelector('.hsec[data-sec={k}]').getBoundingClientRect().top - document.querySelector('.freeze').getBoundingClientRect().bottom; return e > -3 && e < 14 }}")
    def ans(a, v, wait=1300): pg.locator(f'.hsec button[data-a={a}][data-v="{v}"]').click(); pg.wait_for_timeout(wait)
    hole(4); T("() => window.__SL_TEST.act('opthide', '*min')"); pg.click('.hsec[data-sec=drv] .sech'); ans('fw', 'L')
    check('Driving complete: folds, Approach opens at the top', opened() == ['app'] and snap('app') and nx() == 'ap', (opened(), snap('app'), nx())); shot(4)
    ans('ap', 'c'); ans('lie', 'R'); check('Approach not finished: stays', opened() == ['app']); ans('gir', 'S')
    check('Missed green: Around the green opens at the top', opened() == ['atg'] and snap('atg'), (opened(), snap('atg')))
    ans('gd', 'b'); ans('gl', 'R'); check('Then Putting', opened() == ['put'], opened())
    ans('putts', 1); ans('pd', '0:c'); check('Last section complete: all folded, still on the hole', opened() == [] and T("window.__SL_TEST.state.rounds[0].cur") == 0, opened())
    pg.click('.hsec[data-sec=app] .sech'); ans('gir', 'L'); check('Correcting a finished section: stays open', opened() == ['app'], opened())
    hole(4); T("() => window.__SL_TEST.act('opthide', '*min')"); pg.click('.hsec[data-sec=app] .sech'); ans('ap', 'c'); ans('lie', 'F'); ans('gir', 'Y')
    check('Green hit: Around the green is skipped', opened() == ['put'], opened())
    ans('pd', '0:c'); check('Past the last section: back to Driving, still required', opened() == ['drv'] and snap('drv'), opened())
    ans('fw', 'H', 60); pg.dispatch_event('body', 'touchstart'); pg.wait_for_timeout(700); check('A finger on the screen holds the fold', opened() == ['drv'], opened())
    hole(4); T("() => window.__SL_TEST.act('opthide', '*min')"); T("() => window.__SL_TEST.act('opthide', 'disp')"); pg.click('.hsec[data-sec=drv] .sech'); ans('fw', 'L')
    check('An optional detail left open: section stays', opened() == ['drv'] and nx() == 'opt:drv', (opened(), nx()))
    pg.click('.optfo[data-v=drv]'); ans('dsd', 'T:x:L'); ans('dst', 'T:x:5', 900); ans('dst', 'T:x:5', 900); check('±5 steps: waits while you keep stepping', opened() == ['drv'] and T("window.__SL_TEST.state.rounds[0].holes[0].xT") == -10, opened())
    pg.wait_for_timeout(1500); check('...then folds', opened() == ['app'], opened())
    # Every way of logging drive distance completes Driving, with the default optional details
    def drv(yds=400):
        hole(4, yds); pg.click('.hsec[data-sec=drv] .sech'); ans('fw', 'H', 100); pg.click('.optfo[data-v=drv]'); ans('stk', 'T:S', 900)
    drv(); ok0 = opened(); ans('ddstep', 10, 900); ok1 = opened(); ans('ddstep', 10, 3000); check('Drive distance by ±10, yards left blank: folds after the last step', ok0 == ['drv'] and ok1 == ['drv'] and opened() == ['app'], (ok0, ok1, opened()))
    drv(); pg.locator('input[data-hf=dd]').fill('255'); pg.locator('input[data-hf=dd]').dispatch_event('change'); pg.wait_for_timeout(3000); check('By slider: folds', opened() == ['app'], (opened(), nx()))
    drv(); pg.fill('input[data-hf=dl]', '145'); pg.locator('input[data-hf=dl]').dispatch_event('change'); pg.wait_for_timeout(1300); check('By yards left: folds', opened() == ['app'], (opened(), nx()))
    drv('null'); pg.locator('input[data-hf=dd]').fill('255'); pg.locator('input[data-hf=dd]').dispatch_event('change'); pg.wait_for_timeout(3000); check('No scorecard yardage, slider only: folds', opened() == ['app'], (opened(), nx()))
    # Held open only by blanks Save doesn't need: the section names them, Ignore and close folds it and moves on
    note = lambda: T("[...document.querySelectorAll('.blankn')].map(e => e.closest('.hsec').dataset.sec + ': ' + e.querySelector('span').innerText.replace(/\\n/g, ' | ')).join(' / ')")
    hole(4); pg.click('.hsec[data-sec=app] .sech'); check('No note while Save still needs something here', note() == '', note())
    ans('ap', 'c', 100); ans('lie', 'F', 100); ans('gir', 'Y', 100); check('Optional block not opened: said so', note() == 'app: Not selected: optional details', note())
    pg.click('.optfo[data-v=app]'); check('Opened: names each blank', note() == 'app: Not selected: club, strike', note()); ans('stk', 'A:S', 3000)
    check('Only the club left: stays open and says club', opened() == ['app'] and note() == 'app: Not selected: club', (opened(), note())); shot(5)
    pg.locator('.blankn button').tap(); pg.wait_for_timeout(900); check('Ignore and close: folds, Putting opens at the top, club still blank', opened() == ['put'] and snap('put') and not T("window.__SL_TEST.state.rounds[0].holes[0].ac"), (opened(), snap('put')))
    T("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; h.putts = 2; h.pt = 1; h.score = 4; T.render() }"); ans('pd', '0:c', 100); pg.click('.optfo[data-v=put]'); check('Putts are numbered', 'putt 1 strike' in note() and 'putt 2 distance' in note(), note()); shot(6)
    pg.locator('.blankn button').tap(); pg.wait_for_timeout(900); check('Then back to Driving, still required; ignored Approach is not reopened', opened() == ['drv'], opened())
    ans('fw', 'H', 100); pg.locator('.blankn button').tap(); pg.wait_for_timeout(900); check('Everything required done: all folded', opened() == [] and note() == '', (opened(), note()))
    # Real touches: drag the slider, scroll the page, type in the field
    cd = pg.context.new_cdp_session(pg)
    def touch(t, x=0, y=0): cd.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [] if t == 'touchEnd' else [{'x': x, 'y': y}]})
    def swipe(x, y, dx, dy):
        touch('touchStart', x, y); [touch('touchMove', x + dx * i, y + dy * i) for i in range(1, 8)]; touch('touchEnd')
    def slide(): e = pg.locator('input[data-hf=dd]'); e.scroll_into_view_if_needed(); b = e.bounding_box(); swipe(b['x'] + 10, b['y'] + b['height'] / 2, 12, 0)
    def left(v): pg.locator('input[data-hf=dl]').tap(); pg.keyboard.type(v); pg.keyboard.press('Tab')
    drv(); slide(); pg.wait_for_timeout(2600); check('Slider dragged by finger: folds', opened() == ['app'], opened())
    drv(); slide(); pg.wait_for_timeout(400); swipe(200, 500, 0, -8); a = opened(); pg.wait_for_timeout(3000); check('Slider, then a scroll: still folds', a == ['drv'] and opened() == ['app'], (a, opened()))
    drv(); left('145'); pg.wait_for_timeout(100); swipe(200, 500, 0, -8); pg.wait_for_timeout(2500); check('Yards left, then a scroll: still folds', opened() == ['app'], opened())
    drv(); slide(); pg.wait_for_timeout(400); pg.locator('input[data-hf=dl]').tap(); pg.wait_for_timeout(2800); a = opened(); pg.keyboard.type('145'); pg.keyboard.press('Tab'); pg.wait_for_timeout(2500)
    check('Slider, then yards left: waits while typing, then folds', a == ['drv'] and opened() == ['app'], (a, opened()))
    drv(); slide(); pg.wait_for_timeout(300); pg.locator('.hsec [data-a=stk][data-v="T:S"]').tap(); pg.wait_for_timeout(3000); check('Answer cleared during the wait: stays open', opened() == ['drv'], opened())
    drv(); slide(); pg.wait_for_timeout(300); pg.locator('.hsec[data-sec=put] .sech').tap(); pg.wait_for_timeout(3000); check('Another section opened during the wait: left alone', 'put' in opened() and 'drv' in opened() and 'app' not in opened(), opened())
    hole(5, 520); pg.click('.hsec[data-sec=drv] .sech'); ans('fw', 'H', 100); pg.click('.optfo[data-v=drv]'); ans('stk', 'T:S', 300); slide(); pg.wait_for_timeout(2600)
    check('Par 5, slider only: stays open, outlines the required yards left', opened() == ['drv'] and nx() == 'dl', (opened(), nx())); check('...and says why', note() == 'drv: Needed for strokes gained: yards left', note()); left('250'); pg.wait_for_timeout(2500); check('...then folds', opened() == ['app'], opened())
    hole(4); T("() => window.__SL_TEST.act('opthide', '*min')"); T("() => window.__SL_TEST.act('opthide', 'mental')"); pg.click('.hsec[data-sec=drv] .sech'); ans('fw', 'H', 100); pg.click('.optfo[data-v=drv]')
    ans('mg', 'T::f:S', 700); m = opened(); ans('mg', 'T::r:0', 700); ans('mg', 'T::c:0'); check('Mental game with lapses is complete too: folds', m == ['drv'] and opened() == ['app'], (m, opened()))
    # Everything on, every field answered in order of the outline: Driving always ends by folding
    hole(4); T("() => window.__SL_TEST.act('opthide', '*all')"); pg.click('.hsec[data-sec=drv] .sech'); ans('fw', 'L', 100); pg.click('.optfo[data-v=drv]'); seen = []
    for _ in range(20):
        n = nx(); seen.append(n)
        if n == 'sec:app' or not isinstance(n, str): break
        if n == 'dl': pg.fill('input[data-hf=dl]', '145'); pg.locator('input[data-hf=dl]').dispatch_event('change')
        elif n == 'mental': pg.click('.hsec button[data-a=mg][data-v="T::*:"]')
        elif n.startswith('dst'): pg.click('.nextq button[data-v$=":5"]')
        else: pg.click('.nextq button')
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(1300); check('All nine optional details on, all answered: folds', opened() == ['app'], (seen, opened()))
    # ---------- Off, guided ----------
    hole(4); pg.click('button[data-a=optpanel]'); pg.click('button[data-a=autonext]'); pg.click('.optdone')
    check('Switched off: no outline', nx() == 0 and T('window.__SL_TEST.state.autoNext') is False)
    check('Backup carries the switch', '"autoNext":false' in T('window.__SL_TEST.exportText()'))
    pg.reload(); check('Remembered after reopening', T('window.__SL_TEST.state.autoNext') is False)
    T("() => { const T = window.__SL_TEST; T.state.autoNext = true; T.act('emode', 'guided'); T.act('optpanel') }")
    check('Guided: no outline, no switch', nx() == 0 and pg.locator('button[data-a=autonext]').count() == 0)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

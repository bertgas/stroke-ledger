"""Hole entry layout: frozen header (everything above Score stays visible), Show all / Collapse all for optional details,
"On target" wording, straight-shot grid order. Needs: pip install playwright && playwright install chromium.
Usage from the repo root: python3 tests/entrylayout/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8733', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
START = """() => { const T = window.__SL_TEST, s = T.state;
  s.rounds = [{id: 'e', date: '2026-12-07', course: 'Frozen Pines', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
  s.activeId = 'e'; s.optMode = null; T.act('nav', 'play') }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for W, H in [(390, 844), (1440, 900)]:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8733/'); pg.evaluate('localStorage.clear()'); pg.reload()
        pg.evaluate(START); pg.click('button[data-a=optmode]')  # show everything so the hole is long
        pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=gir][data-v=L]')
        fr = lambda: pg.evaluate("(() => { const r = document.querySelector('.freeze').getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)] })()")
        inside = pg.evaluate("(() => { const f = document.querySelector('.freeze'); return ['.course', '.strip', '.holehead h2', 'button[data-a=par]'].every(s => f.querySelector(s)) && !f.querySelector('button[data-a=step]') })()")
        check(f'{W}px: frozen block holds course line, scorecard strip, hole and par (not Score)', inside)
        pg.evaluate("window.scrollTo(0, 2000)"); pg.wait_for_timeout(150)
        t, b = fr()
        check(f'{W}px: after scrolling down, everything above Score is still on screen at the top', t == 0 and b > 100 and pg.locator('.freeze .holehead h2').is_visible(), (t, b))
        sc = pg.evaluate("document.querySelector('button[data-a=step]').getBoundingClientRect().bottom")
        check(f'{W}px: Score itself scrolls away under it', sc < b, (sc, b))
        # Save with a gap: the jump lands the field below the frozen header, not hidden under it
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.click('button[data-a=save]'); pg.wait_for_timeout(800)
        top = pg.evaluate("document.getElementById('need-arg').getBoundingClientRect().top"); _, b = fr()
        check(f'{W}px: Save jumps to the missing field and it is visible below the frozen header', top >= b - 2, (top, b))
        if W == 390:
            # Show all / Collapse all
            pg.evaluate(START)
            check('Default New round choice: bar offers Show all (Shot shape, Dispersion collapsed)', pg.inner_text('button[data-a=optmode]') == 'Show all' and 'Shot shape' in pg.inner_text('.optbar'))
            pg.click('button[data-a=optmode]')
            check('Show all: every optional group on the hole, button becomes Collapse all',
                  pg.locator('button[data-a=shg]').count() > 0 and pg.locator('button[data-a=dsd], input[data-dsp]').count() > 0 and pg.inner_text('button[data-a=optmode]') == 'Collapse all' and 'all shown' in pg.inner_text('.optbar'))
            pg.click('button[data-a=optmode]')
            check('Collapse all: no optional controls at all', pg.locator('select[data-sel=tc], button[data-a=stk], button[data-a=shg], input[data-hf=dd]').count() == 0 and 'all collapsed' in pg.inner_text('.optbar'))
            pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds[0]; r.cur = 1; T.render() }")
            check('...stays collapsed on the next hole', 'all collapsed' in pg.inner_text('.optbar'))
            pg.reload(); pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
            check('...and after reopening the app', pg.evaluate("window.__SL_TEST.state.optMode") == 'none' and 'all collapsed' in pg.inner_text('.optbar'))
            pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.rounds[0].finished = true; s.activeId = null; T.act('nav', 'play') }")
            pg.click('button[data-a=opthide][data-v=clubs]')
            check('Changing the New round choice goes back to following it', pg.evaluate("window.__SL_TEST.state.optMode") is None)
            # On target, straight grid order
            pg.evaluate(START); pg.click('button[data-a=optmode]')
            txt = pg.inner_text('main')
            check('Dispersion says "On target" (not "On aim")', 'On target' in txt and 'On aim' not in txt)
            cols = pg.evaluate("[...document.querySelector('.shg').querySelectorAll('.shh')].map(e => e.textContent).filter(Boolean)")
            check('Straight intended: Curved left · As intended · Curved right', cols == ['Curved left', 'As intended', 'Curved right'], cols)
            pg.evaluate("window.scrollTo(0, 900)"); pg.wait_for_timeout(100); pg.screenshot(path='/tmp/freeze390.png')
            # Four sections
            pg.evaluate(START)
            secs = lambda: pg.evaluate("[...document.querySelectorAll('.hsec')].map(e => e.dataset.sec + (e.classList.contains('shut') ? '-' : '+'))")
            check('Par 4: four sections in order Driving, Approach, Around the green, Putting', secs() == ['drv+', 'app+', 'atg+', 'put+'], secs())
            check('Fairway sits in Driving, approach result in Approach, putts in Putting',
                  pg.locator('.hsec[data-sec=drv] button[data-a=fw]').count() == 3 + 1 and pg.locator('.hsec[data-sec=app] button[data-a=gir]').count() == 9 and pg.locator('.hsec[data-sec=put] button[data-a=putts]').count() > 0)
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds[0].holes[0].par = 3; T.render() }")
            check('Par 3: no Driving section', secs() == ['app+', 'atg+', 'put+'], secs())
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds[0].holes[0].par = 4; T.render() }")
            pg.click('button[data-a=fw][data-v=L]')
            pg.click('.hsec[data-sec=drv] .sech'); pg.click('.hsec[data-sec=atg] .sech')
            check('Tap headers: Driving and Around the green collapse, the rest stay open', secs() == ['drv-', 'app+', 'atg-', 'put+'], secs())
            check('Collapsed Driving header shows the answer', 'Missed left' in pg.inner_text('.hsec[data-sec=drv] .sech') and pg.locator('.hsec[data-sec=drv] button[data-a=fw]').count() == 0)
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds[0].cur = 1; T.render() }")
            check('Collapse choice carries to the next hole', secs() == ['drv-', 'app+', 'atg-', 'put+'], secs())
            pg.click('.hsec[data-sec=app] .sech'); pg.click('.hsec[data-sec=put] .sech')
            check('Every section can be collapsed', secs() == ['drv-', 'app-', 'atg-', 'put-'], secs())
            check('Collapsed section that Save needs says so in amber', 'needs fairway' in pg.inner_text('.hsec[data-sec=drv] .sech') and pg.locator('.hsec[data-sec=drv] .nd').count() == 1)
            pg.click('button[data-a=save]'); pg.wait_for_timeout(500)
            check('Save with a gap in a collapsed section reopens it and lands on the field', secs()[0] == 'drv+' and pg.evaluate("document.getElementById('need-fw').getBoundingClientRect().top") >= fr()[1] - 2, secs())
            pg.reload(); pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
            check('Section choices survive reopening the app', secs() == ['drv+', 'app-', 'atg-', 'put-'], secs())
            pg.screenshot(path='/tmp/secs390.png', full_page=True)
        pg.close()
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

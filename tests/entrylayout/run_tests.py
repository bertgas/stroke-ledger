"""Hole entry layout: frozen header (everything above Score stays visible), Show all / Collapse all for optional details,
"On target" wording, straight-shot grid order. Needs: pip install playwright && playwright install chromium.
Usage from the repo root: python3 tests/entrylayout/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8733', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
OPEN_ALL = "() => document.querySelectorAll('.hsec.shut .sech').forEach(b => b.click())"
def open_all(pg):
    for _ in range(4):
        if pg.locator('.hsec.shut .sech').count() == 0: break
        pg.locator('.hsec.shut .sech').first.click()
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
START = """() => { const T = window.__SL_TEST, s = T.state;
  s.rounds = [{id: 'e', date: '2026-12-07', course: 'Frozen Pines', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
  s.activeId = 'e'; s.entryHide = []; T.act('nav', 'play') }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for W, H in [(390, 844), (1440, 900)]:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8733/'); pg.evaluate('localStorage.clear()'); pg.reload()
        pg.evaluate(START); pg.evaluate("() => window.__SL_TEST.act('opthide', '*all')"); open_all(pg)  # show everything so the hole is long
        pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=gir][data-v=L]')
        fr = lambda: pg.evaluate("(() => { const r = document.querySelector('.freeze').getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)] })()")
        inside = pg.evaluate("(() => { const f = document.querySelector('.freeze'); return ['.course', '.strip', '.holehead h2', 'button[data-a=par]', 'button[data-a=save]', 'button[data-a=optpanel]'].every(s => f.querySelector(s)) && !f.querySelector('.hsec') && !f.querySelector('button[data-a=step]') })()")
        check(f'{W}px: top frozen block holds course line with Grid / Finish / Save, strip, hole, par and the optional-details toggle (Score is not there)', inside)
        check(f'{W}px: Save sits in the top bar beside Grid and Finish, and there is no Save button further down', pg.locator('.top .acts button[data-a=save]').count() == 1 and pg.locator('button[data-a=save]').count() == 1)
        pg.evaluate("window.scrollTo(0, 2000)"); pg.wait_for_timeout(150)
        t, b = fr()
        check(f'{W}px: after scrolling down, everything above Score is still on screen at the top', t == 0 and b > 100 and pg.locator('.freeze .holehead h2').is_visible(), (t, b))
        vis = pg.evaluate("['button[data-a=par][data-v=\"5\"]', 'button[data-a=step][data-v=\"1\"]', 'button[data-a=step][data-v=\"-1\"]', 'button[data-a=optpanel]', 'button[data-a=save]'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight && document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2).closest(s) !== null })")
        check(f'{W}px: after scrolling, Par, Score −/+, Optional details Choose and Save are on screen and tappable', all(vis), vis)
        sb = pg.evaluate("(() => { const s = document.querySelector('.scorebar').getBoundingClientRect(), n = document.querySelector('nav').getBoundingClientRect(); return [Math.round(s.bottom), n.width > n.height ? Math.round(n.top) : innerHeight] })()")
        check(f'{W}px: Score bar sits directly on top of the tab bar (bottom of screen on desktop)', abs(sb[0] - sb[1]) <= 1, sb)
        check(f'{W}px: frozen block takes at most 40% of the screen', b <= 0.4 * H, (b, H))
        # Score bar never moves or resizes relative to the tab bar: short hole (all collapsed), long hole, scrolled, any score
        geo = lambda: pg.evaluate("(() => { const s = document.querySelector('.scorebar').getBoundingClientRect(), n = document.querySelector('nav').getBoundingClientRect(), m = document.getElementById('app').getBoundingClientRect(); return [Math.round(s.bottom - (n.width > n.height ? n.top : innerHeight)), Math.round(s.height), Math.round(s.left - m.left), Math.round(s.width - m.width)] })()")
        g_long = geo()
        pg.evaluate("() => { const T = window.__SL_TEST; T.act('jump', 3) }"); pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(150)
        g_short = geo(); short_page = pg.evaluate("document.documentElement.scrollHeight <= innerHeight + 2")
        G = [g_short]
        for sc in [1, 2, 3, 7, 9]:
            pg.evaluate(f"() => {{ const T = window.__SL_TEST; T.state.rounds[0].holes[3].score = {sc}; T.render() }}"); pg.wait_for_timeout(60); G.append(geo())
        check(f'{W}px: Score bar same spot and height on a short hole (all collapsed), a long scrolled hole and every score', all(g == g_long for g in G) and g_long[0] == 0 and g_long[2] == 0 and g_long[3] == 0, (g_long, G, short_page))
        last = pg.evaluate("(() => { const o = document.querySelector('.optbar').getBoundingClientRect(), s = document.querySelector('.scorebar').getBoundingClientRect(), all = [...document.querySelectorAll('.hsec, .savemiss')].map(e => e.getBoundingClientRect().bottom); window.scrollTo(0, 99999); const end = Math.max(...[...document.querySelectorAll('.hsec, .savemiss')].map(e => e.getBoundingClientRect().bottom)); return [Math.round(end), Math.round(document.querySelector('.scorebar').getBoundingClientRect().top)] })()")
        check(f'{W}px: scrolled to the end, the last section clears the Score bar', last[0] <= last[1], last)
        pg.evaluate("() => { const T = window.__SL_TEST; T.act('jump', 0) }"); open_all(pg); pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=gir][data-v=L]')
        # Save with a gap: the jump lands the field below the frozen header, not hidden under it
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.click('button[data-a=save]'); pg.wait_for_timeout(800)
        top = pg.evaluate("document.getElementById('need-arg').getBoundingClientRect().top"); _, b = fr()
        bot = pg.evaluate("(() => { const e = document.getElementById('need-arg').closest('.field').getBoundingClientRect(), s = document.querySelector('.scorebar').getBoundingClientRect(); return [Math.round(e.top), Math.round(s.top)] })()")
        check(f'{W}px: Save jumps to the missing field and it is visible below the frozen header', top >= b - 2 and bot[0] < bot[1], (top, b, bot))
        if W == 390:
            # Optional details: pick each one from the hole screen
            pg.evaluate(START)
            check('Bar lists what is shown (default: all but Shot shape and Dispersion) with a Choose button', pg.inner_text('button[data-a=optpanel]') == 'Choose' and '6 of 8 shown' in pg.inner_text('.optbar') and pg.locator('.optpick').count() == 0)
            pg.click('button[data-a=optpanel]')
            check('Choose opens one toggle per optional detail, below the pinned header', pg.locator('.optpick button[data-a=opthide]').count() == 8 and pg.locator('.freeze .optpick').count() == 0 and pg.inner_text('button[data-a=optpanel]') == 'Done')
            pg.click('.optpick button[data-v=clubs]'); open_all(pg)
            check('Turning one off removes only it (clubs gone, strike still there)', pg.locator('select[data-sel=tc]').count() == 0 and pg.locator('button[data-a=stk]').count() > 0 and pg.locator('.optpick button[data-v=clubs][aria-pressed=false]').count() == 1)
            pg.click('.optpick button[data-v=shape]')
            check('Turning one on adds only it (shot shape appears, dispersion still off)', pg.locator('button[data-a=shg]').count() > 0 and pg.locator('button[data-a=dsd]').count() == 0)
            for g in ['strike', 'drive', 'pdx', 'ss', 'why', 'shape']: pg.click(f'.optpick button[data-v={g}]')
            check('All off: no optional controls at all', pg.locator('select[data-sel=tc], button[data-a=stk], button[data-a=shg], input[data-hf=dd], button[data-a=dsd]').count() == 0 and 'none shown' in pg.inner_text('.optbar'))
            pg.click('.optpick button[data-v=strike]')
            pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds[0]; r.cur = 1; T.render() }")
            check('Choices carry to the next hole', '1 of 8 shown: Strike' in pg.inner_text('.optbar'))
            pg.reload(); pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
            check('...and after reopening the app; the picker starts closed', '1 of 8 shown: Strike' in pg.inner_text('.optbar') and pg.locator('.optpick').count() == 0)
            pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.rounds[0].finished = true; s.activeId = null; T.act('nav', 'play') }")
            check('Same choices show on the New round screen', pg.locator('.optg .tog.on[data-a=opthide]').count() == 1 and pg.locator('.optg .tog.on[data-v=strike]').count() == 1)
            # On target, straight grid order
            pg.evaluate(START); pg.evaluate("() => window.__SL_TEST.act('opthide', '*all')"); open_all(pg)
            txt = pg.inner_text('main')
            check('Dispersion says "On target" (not "On aim")', 'On target' in txt and 'On aim' not in txt)
            cols = pg.evaluate("[...document.querySelector('.shg').querySelectorAll('.shh')].map(e => e.textContent).filter(Boolean)")
            check('Straight intended: Curved left · As intended · Curved right', cols == ['Curved left', 'As intended', 'Curved right'], cols)
            pg.evaluate("window.scrollTo(0, 900)"); pg.wait_for_timeout(100); pg.screenshot(path='/tmp/freeze390.png')
            # Score name above the number, scorecard mark around it (par 4)
            pg.evaluate(START); marks = {}
            for sc in [1, 2, 3, 4, 5, 6, 8]:
                pg.evaluate(f"() => {{ const T = window.__SL_TEST; T.state.rounds[0].holes[0].score = {sc}; T.render() }}")
                marks[sc] = pg.evaluate("[document.querySelector('.scorebar .big .num').className.split(' ')[1], document.querySelector('.scorebar .big .rn').textContent]")
            check('Score marks: ace/eagle double circle, birdie circle, par plain, bogey square, double+ double square',
                  [m[0] for m in marks.values()] == ['s-cc', 's-cc', 's-c', 's-p', 's-q', 's-qq', 's-qq'], marks)
            check('Score name sits above the number', [m[1] for m in marks.values()] == ['Ace', 'Eagle', 'Birdie', 'Par', 'Bogey', 'Double', 'Triple or worse'] and
                  pg.evaluate("document.querySelector('.scorebar .big .rn').getBoundingClientRect().bottom <= document.querySelector('.scorebar .big .num').getBoundingClientRect().top"), marks)
            # Shape grid axes
            pg.evaluate(START); pg.evaluate("() => window.__SL_TEST.act('opthide', '*all')"); pg.click('.hsec[data-sec=drv] .sech')
            ax = pg.evaluate("(() => { const x = document.querySelector('.shx .shxt').getBoundingClientRect(), y = document.querySelector('.shx .shyt span').getBoundingClientRect(), g = document.querySelector('.shx .shg').getBoundingClientRect(), b = document.querySelector('.shx .shg button').getBoundingClientRect(); return [x.bottom <= g.top + 1, y.right <= g.left, y.top >= b.top - 2 && y.bottom <= g.bottom + 2, getComputedStyle(document.querySelector('.shx .shyt span')).writingMode, document.querySelector('.shx .shxt').textContent] })()")
            check('Shape grid: Shot Shape title above the columns, Start Line title sideways beside the rows', ax[:3] == [True, True, True] and ax[3] == 'vertical-rl' and ax[4] == 'Shot Shape (vs. Intended)', ax)
            # Golfer handedness lives in the bag editor
            pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.activeId = null; s.bagOpen = true; T.act('nav', 'play') }")
            check('Bag editor: Golfer toggle sits inside it and defaults to Right-handed', pg.locator('.panel button[data-a=hand]').count() == 2 and pg.locator('button[data-a=hand][data-v=R].on').count() == 1)
            pg.click('button[data-a=hand][data-v=L]'); pg.reload(); pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.activeId = null; s.bagOpen = true; T.act('nav', 'play') }")
            check('Left-handed sticks after reopening', pg.locator('button[data-a=hand][data-v=L].on').count() == 1 and pg.evaluate("window.__SL_TEST.state.hand") == 'L')
            pg.click('button[data-a=hand][data-v=R]')
            # Four sections, all collapsed whenever a hole opens
            pg.evaluate(START)
            secs = lambda: pg.evaluate("[...document.querySelectorAll('.hsec')].map(e => e.dataset.sec + (e.classList.contains('shut') ? '-' : '+'))")
            check('Par 4: lands with Driving, Approach, Around the green, Putting all collapsed', secs() == ['drv-', 'app-', 'atg-', 'put-'], secs())
            sgo = lambda: pg.evaluate("[...document.querySelectorAll('.hsec')].map(e => e.dataset.sec + ':' + ((e.querySelector('.sgo') || {}).textContent || '-'))")
            check('Each section header ends in a bordered Start ▾ button (Around the green: arrow until the green is missed)', sgo() == ['drv:Start ▾', 'app:Start ▾', 'atg:-', 'put:Start ▾'], sgo())
            pg.click('.hsec[data-sec=drv] .sech')
            check('An open section shows Close ▴', sgo()[0] == 'drv:Close ▴', sgo())
            pg.click('.hsec[data-sec=drv] .sech')
            check('Collapsed headers say what Save needs', 'needs fairway' in pg.inner_text('.hsec[data-sec=drv] .sech') and 'needs approach result' in pg.inner_text('.hsec[data-sec=app] .sech'))
            open_all(pg)
            check('Fairway sits in Driving, approach result in Approach, putts in Putting',
                  pg.locator('.hsec[data-sec=drv] button[data-a=fw]').count() == 3 + 1 and pg.locator('.hsec[data-sec=app] button[data-a=gir]').count() == 9 and pg.locator('.hsec[data-sec=put] button[data-a=putts]').count() > 0)
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds[0].holes[0].par = 3; T.render() }")
            check('Par 3: no Driving section', [x[:3] for x in secs()] == ['app', 'atg', 'put'], secs())
            pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds[0].holes[0].par = 4; T.render() }")
            pg.click('button[data-a=fw][data-v=L]'); pg.click('.hsec[data-sec=drv] .sech')
            check('Tap a header: Driving collapses, shows the answer', secs()[0] == 'drv-' and 'Missed left' in pg.inner_text('.hsec[data-sec=drv] .sech'))
            pg.evaluate("() => window.__SL_TEST.act('jump', 1)")
            check('Next hole lands all collapsed again', secs() == ['drv-', 'app-', 'atg-', 'put-'], secs())
            pg.evaluate("() => window.__SL_TEST.act('jump', 0)")
            check('Going back to a hole also lands collapsed', secs() == ['drv-', 'app-', 'atg-', 'put-'], secs())
            pg.click('button[data-a=save]'); pg.wait_for_timeout(500)
            check('Save with a gap reopens that section and lands on the field below the header', secs()[1] == 'app+' and pg.evaluate("document.getElementById('need-gir').getBoundingClientRect().top") >= fr()[1] - 2, secs())
            pg.reload(); pg.evaluate("() => window.__SL_TEST.act('nav', 'play')")
            check('Reopening the app lands collapsed', secs() == ['drv-', 'app-', 'atg-', 'put-'], secs())
            pg.screenshot(path='/tmp/secs390.png', full_page=True)
        pg.close()
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

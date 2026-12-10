"""Tests for the single club bag shared by tee shots and approaches, and the one-time merge of the old two lists.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/bag/run_tests.py ."""
import json, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8715', '--bind', '127.0.0.1', '-d', str(REPO)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
KEY = 'stroke-ledger.v1'
DEF = ['D', '3W', '5W', 'HY', '4i', '5i', '6i', '7i', '8i', '9i', 'PW', 'GW', 'SW', 'LW']

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto('http://127.0.0.1:8715/')
    def boot(saved):
        pg.evaluate('localStorage.clear()')
        if saved is not None: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, json.dumps(saved)])
        pg.reload()
        return pg.evaluate("window.__SL_TEST.state")
    S = lambda: pg.evaluate("window.__SL_TEST.state")

    st = boot(None)
    check('New user: no stored bag, default 14-club set', st.get('bag') is None)
    # Old device that never edited either list -> new default
    st = boot({'v': 5, 'rounds': []})
    check('Old device, lists never edited: gets the new default', st.get('bag') is None)
    # Old device with a custom tee list and default approach list
    st = boot({'v': 5, 'rounds': [], 'bag': ['D', '3W', 'c1', 'HY'], 'clubNames': {'c1': 'Mini driver'}})
    check('Custom tee list: kept first, approach defaults appended, duplicates dropped',
          st['bag'] == ['D', '3W', 'c1', 'HY', '5W', '4i', '5i', '6i', '7i', '8i', '9i', 'PW', 'GW', 'SW', 'LW'] and st.get('bagV') == 2, st.get('bag'))
    # Old device with both lists customised; same club under two ids is merged by name
    st = boot({'v': 5, 'rounds': [], 'bag': ['D', '3W', 'IR'], 'abag': ['c2', '7i', 'PW', 'c3', '3W'], 'clubNames': {'c2': '2 iron', 'c3': 'iron'}})
    check('Both lists customised: union in order, same name under two ids kept once',
          st['bag'] == ['D', '3W', 'IR', 'c2', '7i', 'PW'] and st.get('abag') is None, st.get('bag'))
    pg.reload()
    check('Merge runs once: an edited bag is not re-merged on the next load', S()['bag'] == ['D', '3W', 'IR', 'c2', '7i', 'PW'])

    # One bag offered in both pickers
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state;
        s.rounds = [{id: 'p', date: '2026-12-04', course: 'P', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
        s.activeId = 'p'; T.act('nav', 'play'); }""")
    pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=ap][data-v=c]')
    opts = lambda sel: pg.evaluate(f"[...document.querySelectorAll('select[data-sel={sel}] option')].map(o => o.value)")
    names = lambda sel: pg.evaluate(f"[...document.querySelectorAll('select[data-sel={sel}] option')].map(o => o.textContent)")
    b = S()['bag']
    check('Both pickers are dropdowns (no club buttons)', pg.locator('select[data-sel=tc]').count() == 1 and pg.locator('select[data-sel=acs]').count() == 1
          and pg.locator('button[data-a=tc], button[data-a=ac]').count() == 0)
    check('Default toggles: tee offers woods, hybrid, long irons', [k for k in opts('tc')] == [k for k in b if k not in ['7i', 'PW']], (opts('tc'), b))
    check('Default toggles: approach offers everything but Driver, plus "Not logged"', opts('acs') == [''] + [k for k in b if k != 'D'], opts('acs'))
    pg.evaluate("() => { const s = window.__SL_TEST.state; s.bag = null; s.bagHide = null; window.__SL_TEST.render() }")
    check('Fresh default: tee = Driver, 3W, 5W, Hybrid, 4i, 5i', opts('tc') == ['D', '3W', '5W', 'HY', '4i', '5i'], opts('tc'))
    check('Fresh default: approach = 13 clubs (no Driver)', opts('acs') == [''] + DEF[1:], opts('acs'))
    pg.locator('button[data-a=bagopen]').first.click()
    check('Editor shows a Tee and an Approach toggle for every club', pg.locator('button[data-a=baguse]').count() == 28)
    pg.click('button[data-a=baguse][data-v="t:7i"]'); pg.click('button[data-a=baguse][data-v="a:3W"]')
    pg.click('.freeze .top button[data-a=bagopen]')  # Bag ✕ back to the hole
    check('Toggling 7i on for tee adds it to the tee dropdown', '7i' in opts('tc'))
    check('Toggling 3W off for approach removes it from the approach dropdown', '3W' not in opts('acs'))
    check('Toggles are saved', pg.evaluate("window.__SL_TEST.state.bagHide.a").count('3W') == 1)
    pg.click('.freeze .top button[data-a=bagopen]'); pg.fill('#f-bagnew', '7 wood'); pg.click('button[data-a=bagadd]'); pg.click('.freeze .top button[data-a=bagopen]')
    check('A newly added club shows in both dropdowns', '7 wood' in names('tc') and '7 wood' in names('acs'), (names('tc'), names('acs')))
    pg.select_option('select[data-sel=tc]', '7i')
    check('Choosing from the tee dropdown sets the tee club', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].tc") == '7i')
    pg.select_option('select[data-sel=acs]', '8i')
    check('Choosing from the approach dropdown sets the approach club', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ac") == '8i')
    pg.click('.freeze .top button[data-a=bagopen]'); pg.click('button[data-a=baguse][data-v="a:8i"]'); pg.click('.freeze .top button[data-a=bagopen]')
    check('Hiding the club a hole already uses keeps it shown for that hole', '8i' in opts('acs') and pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ac") == '8i')
    pg.select_option('select[data-sel=acs]', '')
    check('"Not logged" clears the approach club', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ac") is None)
    tcs = [x for x in opts('tc') if x != '7i']; pg.click('.freeze .top button[data-a=bagopen]')
    for k in tcs: pg.click(f'button[data-a=baguse][data-v="t:{k}"]')
    pg.click('button[data-a=baguse][data-v="t:7i"]'); msg = 'Keep at least one club' in pg.inner_text('body'); pg.click('.freeze .top button[data-a=bagopen]')
    check('The last tee club cannot be switched off', opts('tc') == ['7i'] and msg, opts('tc'))
    pg.click('.freeze .top button[data-a=bagopen]'); pg.click('button[data-a=bagreset]'); pg.click('.freeze .top button[data-a=bagopen]')
    check('Reset restores the default bag and toggles (plus the club this hole already uses)', opts('tc') == ['D', '3W', '5W', 'HY', '4i', '5i', '7i'] and pg.evaluate("window.__SL_TEST.state.bagHide") is None, opts('tc'))
    check('Only one editor exists (no separate approach list button)', pg.locator('button[data-a=abagopen]').count() == 0)
    # next hole's tee club defaults to the last one used, among the tee-enabled clubs
    pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds[0]; r.holes[0].tc = '3W'; r.holes[0].done = true; r.cur = 1; T.render() }")
    check('Next par 4/5 pre-selects the previous tee club', pg.evaluate("document.querySelector('select[data-sel=tc]').value") == '3W')
    # New round screen: layout order, and the bag editor keeps typed values
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds = []; T.state.activeId = null; T.state.bagOpen = false; T.act('nav', 'play') }")
    top = pg.evaluate("""() => { const q = s => Math.round(document.querySelector(s).getBoundingClientRect().top);
        return [q('button[data-a=bagopen]'), q('#f-course'), q('button[data-a=srchopen]'), q('#f-rating'), q('#f-date'), q('button[data-a=start]'), document.querySelectorAll('button[data-a=scopen]').length, document.querySelectorAll('button[data-a=hand]').length] }""")
    check('New round: bag at top, course, course search right below it, rating/slope, date; no Add scorecard or Golfer toggle', top[0] < top[1] < top[2] < top[3] < top[4] < top[5] and top[6] == 0 and top[7] == 0, top)
    pg.fill('#f-course', 'Test CC'); pg.fill('#f-rating', '71.2'); pg.fill('#f-slope', '131')
    pg.click('button[data-a=bagopen]'); pg.click('button[data-a=baguse][data-v="t:7i"]'); pg.click('button[data-a=bagopen]')
    check('Using the bag editor keeps course, rating and slope typed on New round',
          (pg.input_value('#f-course'), pg.input_value('#f-rating'), pg.input_value('#f-slope')) == ('Test CC', '71.2', '131'))
    # Saved scorecard: leaving the course box re-draws (tees appear) and focus returns to the field tapped next
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.courses = {}; T.state.setup = {nh: 18}; T.render() }")
    pg.click('#f-course'); pg.keyboard.type('New Course'); pg.click('#f-rating')
    check('Typing a new course then tapping Rating keeps focus on Rating', pg.evaluate("document.activeElement.id") == 'f-rating')
    pg.keyboard.type('70.5')
    check('...and what is typed lands in Rating', pg.input_value('#f-rating') == '70.5')
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

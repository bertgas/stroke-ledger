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
    pg.add_init_script('window.__SL_TEST=true')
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
    tee = pg.evaluate("[...document.querySelectorAll('button[data-a=tc]')].map(b => b.dataset.v)")
    app = pg.evaluate("[...document.querySelectorAll('button[data-a=ac]')].map(b => b.dataset.v)")
    check('Tee and approach pickers offer the same clubs, same order', tee == app == S()['bag'], (tee, app))
    pg.locator('button[data-a=bagopen]').first.click(); pg.fill('#f-bagnew', '7 wood'); pg.click('button[data-a=bagadd]')
    tee = pg.evaluate("[...document.querySelectorAll('button[data-a=tc]')].map(b => b.textContent)")
    app = pg.evaluate("[...document.querySelectorAll('button[data-a=ac]')].map(b => b.textContent)")
    check('A club added once appears in both pickers', '7 wood' in tee and '7 wood' in app, (tee, app))
    pg.fill('#f-bagnew', '9i'); pg.click('button[data-a=bagadd]')
    nid = S()['bag'][-1]
    check('Adding a standard club by name reuses its built-in id (lines up with older rounds)', nid == '9i', S()['bag'])
    pg.click('button[data-a=bagreset]')
    check('Reset gives the 14-club default', pg.evaluate("[...document.querySelectorAll('button[data-a=ac]')].map(b => b.dataset.v)") == DEF)
    pg.locator('button[data-a=bagopen]').first.click()
    check('Only one editor exists (no separate approach list button)', pg.locator('button[data-a=abagopen]').count() == 0)

    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

"""Round hole count: a new round always has the holes picked (18 or 9), with or without a course name or scorecard, and
data left by the old one-hole bug is repaired. Needs: pip install playwright && playwright install chromium.
Usage from the repo root: python3 tests/holes/run_tests.py ."""
import json, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8727', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
KEY = 'stroke-ledger.v1'
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8727/'); pg.evaluate('localStorage.clear()'); pg.reload()
    R = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state; const r = s.rounds.find(x => x.id === s.activeId); return r && {n: r.nHoles, len: r.holes.length, cur: r.cur, course: r.course, pars: r.holes.map(h => h.par)} })()")
    strip = lambda: pg.locator('.strip .cell, .cell').count()
    def play_hole():
        pg.click('button[data-a=fw][data-v=H]') if pg.locator('button[data-a=fw][data-v=H]').count() else None
        pg.click('button[data-a=gir][data-v=Y]'); pg.click('button[data-a=save]')
    def new_round(course=None, nine=False):
        pg.click('button[data-a=nav][data-v=play]')
        if pg.locator('button[data-a=finish]').count():
            pg.click('button[data-a=finish]')
            if pg.locator('button[data-a=finishgo]').count(): pg.click('button[data-a=finishgo]')
            pg.click('button[data-a=nav][data-v=play]')
        if course: pg.fill('#f-course', course)
        if nine: pg.click('button[data-a=nh][data-v="9"]')
        pg.click('button[data-a=start]')

    # 1) Your case: no course name, nothing else entered, twice
    new_round()
    r = R(); check('No info entered: 18 holes, Unnamed course', r['n'] == 18 and r['len'] == 18 and r['course'] == 'Unnamed course', r)
    check('...scorecard strip shows all 18 holes', strip() >= 18, strip())
    play_hole(); check('...Save moves to hole 2', R()['cur'] == 1, R())
    check('...no scorecard is learned for "Unnamed course"', pg.evaluate("Object.keys(window.__SL_TEST.state.courses)").count('unnamed course') == 0)
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId); r.finished = true; s.activeId = null; T.render() }")
    new_round()
    r = R(); check('Second round with no info: still 18 holes (was 1)', r['n'] == 18 and r['len'] == 18, r)
    play_hole(); play_hole(); check('...and Save keeps advancing (hole 3)', R()['cur'] == 2, R())

    # 2) Named course, abandoned after 3 holes: next round there still gets 18, with the 3 learned pars
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId); r.finished = true; s.activeId = null; T.render() }")
    new_round('Partial Pines'); pg.click('button[data-a=par][data-v="3"]'); play_hole(); play_hole(); play_hole()
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId); r.finished = true; s.activeId = null; T.render() }")
    new_round('Partial Pines')
    r = R(); check('Named course with 3 learned pars: next round has 18 holes (was 3)', r['n'] == 18 and r['len'] == 18, r)
    check('...first hole uses the learned par 3, the rest default to 4', r['pars'][0] == 3 and r['pars'][5] == 4, r['pars'][:6])
    # 9 holes still works
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId); r.finished = true; s.activeId = null; T.render() }")
    new_round('Partial Pines', nine=True)
    check('Choosing 9 holes gives 9', R()['n'] == 9 and R()['len'] == 9, R())

    # 3) Complete 9-hole scorecard played as 18: the nine repeats
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId); r.finished = true; s.activeId = null;
        s.courses['nine hole gc'] = {name: 'Nine Hole GC', pars: [4,3,5,4,4,3,4,5,4], si: [1,3,5,7,9,11,13,15,17], tees: {White: {rating: 33.1, slope: 110, yds: [380,160,500,390,370,150,400,480,360]}}}; s.setup = {nh: 18}; T.render() }""")
    new_round('Nine Hole GC')
    r = R(); check('9-hole scorecard, 18 chosen: 18 holes, holes 10-18 repeat the nine', r['n'] == 18 and r['pars'] == [4,3,5,4,4,3,4,5,4] * 2, r)
    ydsi = pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(x => x.id === s.activeId); return [r.yds && r.yds.length, r.yds && r.yds[10], r.si && r.si[9]] })()")
    check('...yardages and stroke index carry over to the second nine', ydsi == [18, 160, 1], ydsi)

    # 4) Repair data broken by the old bug (local storage and from the cloud)
    bad = {'v': 5, 'rounds': [{'id': 'bad', 'date': '2026-12-04', 'course': 'Unnamed course', 'nHoles': 1, 'holes': [{'par': 4, 'score': 4, 'putts': 2, 'fw': 'H', 'gir': 'Y', 'pen': 0, 'done': True}], 'cur': 0, 'finished': False},
                                {'id': 'old', 'date': '2026-11-01', 'course': 'Somewhere', 'nHoles': 1, 'holes': [{'par': 4, 'score': 5, 'putts': 2, 'fw': 'H', 'gir': 'Y', 'pen': 0, 'done': True}], 'cur': 0, 'finished': True}],
           'activeId': 'bad', 'courses': {'unnamed course': {'name': 'Unnamed course', 'pars': [4]}, 'somewhere': {'name': 'Somewhere', 'pars': [4, 4, 3]}}}
    pg.evaluate("([k, v]) => { localStorage.clear(); localStorage.setItem(k, v) }", [KEY, json.dumps(bad)]); pg.reload(); pg.wait_for_timeout(300)
    st = pg.evaluate("(() => { const s = window.__SL_TEST.state; const b = s.rounds.find(r => r.id === 'bad'), o = s.rounds.find(r => r.id === 'old'); return {bn: b.nHoles, bl: b.holes.length, bcur: b.cur, on: o.nHoles, courses: Object.keys(s.courses)} })()")
    check('Repair: the stuck in-progress round gets its 18 holes back and moves to hole 2', st['bn'] == 18 and st['bl'] == 18 and st['bcur'] == 1, st)
    check('Repair: finished rounds are left alone', st['on'] == 1, st)
    check('Repair: the learned "Unnamed course" card is removed; named courses kept', 'unnamed course' not in st['courses'] and 'somewhere' in st['courses'], st)
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('nav', 'play') }")
    check('Repaired round: strip shows 18 holes and Save advances', strip() >= 18 and (play_hole() or True) and R()['cur'] == 2, R())
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

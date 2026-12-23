"""Dispersion vs the aim point for tee shots and approaches: entry (side + ±5 + typed yards), opt-in default, Breakdown table,
takeaways, scatter, dashboard. Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/disp/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8733', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
# 3 rounds x 18 par 4s. Drives with driver: x cycles -20,-10,0,10,20 + 8 (bias 8 R), y 0. Approaches with 7i: x 0, y cycles -15,-5,5 (bias 5 S).
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = (i) => Object.assign(T.newHole(4), {done: true, fw: 'H', lie: 'F', pen: 0, dl: 150, ap: 'd', gir: 'Y', putts: 2, pd: ['d', 'a'], score: 4,
    tc: 'D', ac: '7i', xT: [-25, -15, -5, 5, 15, 25][i % 6] + 8, yT: 0, xA: 0, yA: [-15, -5, 5][i % 3]});
  const R = (id, date) => ({id, date, course: 'C', nHoles: 18, rating: 72, slope: 113, yds: Array(18).fill(400), cur: 18, finished: true,
    holes: Array.from({length: 18}, (_, i) => mk(i))});
  s.rounds = [R('a', '2026-11-01'), R('b', '2026-11-08'), R('c', '2026-11-15')];
  s.activeId = null; s.viewId = 'c'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'break'; T.render(); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8733/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js: pg.evaluate(js); H = lambda: T("window.__SL_TEST.state.rounds[0].holes[0]")
    # ---------- Entry ----------
    T("""() => { const T = window.__SL_TEST, s = T.state;
        s.rounds = [{id: 'e', date: '2026-12-05', course: 'E', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
        s.activeId = 'e'; s.entryHide = null; T.act('nav', 'play'); }""")
    check('Off by default', pg.locator('button[data-a=dsd]').count() == 0 and 'Dispersion' not in pg.inner_text('.optbar'))
    T("() => { const T = window.__SL_TEST; T.act('opthide', 'disp'); T.act('nav', 'play') }")
    check('On: drive has left/right only, approach has both', pg.locator('button[data-a=dsd][data-v^="T:"]').count() == 3 and pg.locator('button[data-a=dsd][data-v^="T:y"]').count() == 0 and pg.locator('button[data-a=dsd][data-v^="A:"]').count() == 6)
    check('No yardage box until a side is picked', pg.locator('input[data-dsp]').count() == 0)
    pg.click('button[data-a=dsd][data-v="T:x:L"]')
    check('Picking Left starts at 0 yds (not logged yet), Left stays selected', H().get('xT') is None and pg.locator('input[data-dsp="T:x"]').input_value() == '0'
          and pg.locator('button[data-a=dsd][data-v="T:x:L"].on').count() == 1)
    pg.click('button[data-a=dst][data-v="T:x:5"]'); pg.click('button[data-a=dst][data-v="T:x:5"]')
    check('+5 twice: 10 left', H().get('xT') == -10)
    pg.click('button[data-a=dst][data-v="T:x:-5"]')
    check('−5: 5 left', H().get('xT') == -5)
    pg.click('button[data-a=dst][data-v="T:x:-5"]')
    check('−5 again: back to 0, Left still selected', H().get('xT') is None and pg.locator('input[data-dsp="T:x"]').input_value() == '0' and pg.locator('button[data-a=dsd][data-v="T:x:L"].on').count() == 1)
    pg.click('button[data-a=dst][data-v="T:x:5"]')
    check('+5 from 0 keeps the side: 5 left', H().get('xT') == -5)
    pg.fill('input[data-dsp="T:x"]', '23'); pg.locator('input[data-dsp="T:x"]').dispatch_event('change')
    check('Typed 23 keeps the side: 23 left', H().get('xT') == -23)
    pg.click('button[data-a=dsd][data-v="T:x:R"]')
    check('Switch to Right keeps the size: 23 right', H().get('xT') == 23)
    pg.click('button[data-a=dsd][data-v="T:x:O"]')
    check('On aim = 0, no box', H().get('xT') == 0 and pg.locator('input[data-dsp="T:x"]').count() == 0)
    pg.click('button[data-a=dsd][data-v="T:x:O"]')
    check('Tap again clears', H().get('xT') is None)
    pg.click('button[data-a=dsd][data-v="A:y:S"]'); pg.fill('input[data-dsp="A:y"]', '12'); pg.locator('input[data-dsp="A:y"]').dispatch_event('change')
    check('Approach short 12', H().get('yA') == -12)
    pg.click('button[data-a=dst][data-v="A:y:-5"]'); pg.click('button[data-a=dst][data-v="A:y:-5"]'); pg.click('button[data-a=dst][data-v="A:y:-5"]')
    check('−5 stops at 0 (not below), side kept', H().get('yA') is None and pg.locator('input[data-dsp="A:y"]').input_value() == '0' and pg.locator('button[data-a=dsd][data-v="A:y:S"].on').count() == 1)
    pg.fill('input[data-dsp="A:y"]', '0'); pg.locator('input[data-dsp="A:y"]').dispatch_event('change')
    check('Typing 0 also leaves it at 0 with the side kept', H().get('yA') is None and pg.locator('button[data-a=dsd][data-v="A:y:S"].on').count() == 1)
    pg.click('button[data-a=dsd][data-v="A:y:G"]')
    check('Switching side at 0 stays at 0', H().get('yA') is None and pg.locator('button[data-a=dsd][data-v="A:y:G"].on').count() == 1)
    # Par 3: the tee shot is logged as the approach, with both axes
    T("() => { const T = window.__SL_TEST; T.state.rounds[0].holes[0].par = 3; T.render() }")
    check('Par 3: short/long available, no separate drive entry', pg.locator('button[data-a=dsd][data-v^="A:y"]').count() == 3 and pg.locator('button[data-a=dsd][data-v^="T:"]').count() == 0)
    T("() => { const T = window.__SL_TEST; T.state.rounds[0].holes[0].par = 4; T.render() }")
    # Same in Guided: the tee shot details prompt
    T("() => { const T = window.__SL_TEST; T.state.entryMode = 'guided'; T.state.gPos = null; T.render() }")
    T("() => { const T = window.__SL_TEST, s = T.state; s.gPos = {key: s.activeId + ':' + s.rounds.find(r => r.id === s.activeId).cur, id: 'xT.disp'}; T.render() }")
    check('Guided: no short/long on a drive', pg.locator('.gcard button[data-a=dsd][data-v^="T:y"]').count() == 0)
    pg.click('.gcard button[data-a=dsd][data-v="T:x:L"]')
    check('Guided: picking Left starts at 0', H().get('xT') is None and pg.locator('.gcard input[data-dsp="T:x"]').input_value() == '0')
    pg.click('.gcard button[data-a=dst][data-v="T:x:5"]'); pg.click('.gcard button[data-a=dst][data-v="T:x:-5"]')
    check('Guided: +5 then −5 goes 5 → 0', H().get('xT') is None and pg.locator('.gcard input[data-dsp="T:x"]').input_value() == '0')
    T("() => { const T = window.__SL_TEST; T.state.entryMode = 'all'; T.render() }")
    # ---------- Analysis ----------
    T(SETUP); body = pg.inner_text('body')
    check('Table with both categories and clubs', 'Dispersion' in body and 'Driving' in body and 'Approach' in body and '7i' in body, body[:200])
    check('Driving bias called out: 8 yds right', 'Driving: finishes 8 yds right of aim on average' in body)
    check('Approach bias called out: 5 yds short', 'Approach: finishes 5 yds short of aim on average' in body)
    # 4 x sample SD of the drive pattern = 69
    check('Window width = 4 SD', 'window 69 yds wide' in body, body[-600:])
    check('Approach: no left/right bias claimed', 'Approach: finishes 0' not in body and 'yds left of aim' not in body)
    check('Two scatters drawn', pg.locator('figure.dsc svg').count() == 2 and pg.locator('figure.dsc circle').count() == 108)
    row = pg.locator('table.dsp tr', has_text='All').first.locator('td').all_inner_texts()
    check('Driving row: old short/long values are not shown', row[4:] == ['–', '–'] and 'yds deep' not in body.split('Driving: finishes')[1].split('Approach:')[0], row)
    sp = T("() => { const T = window.__SL_TEST; const s = T.hmSpread('D'); return [s.ds, s.n, s.bx, s.by, s.sy, T.cdClub('D').sy] }")
    check('Map zone: driver width from 54 logged drives, depth from the caddy', sp[0] == 'logged' and sp[1] == 54 and abs(sp[2] - 8) < .01 and sp[3] == 0 and sp[4] == sp[5], sp)
    check('Method collapsed', 'Yards from the spot you aimed at' not in body)
    T("() => { const T = window.__SL_TEST; T.state.dash = [{id: 'disp'}]; T.state.sub = 'dash'; T.render() }")
    check('Dashboard panel', pg.locator('figure.dsc').count() == 2)
    T("() => { const T = window.__SL_TEST; T.state.rounds.forEach(r => r.holes.forEach(h => { h.xT = h.yT = h.xA = h.yA = null })); T.state.sub = 'break'; T.render() }")
    check('No data: prompt only', 'Turn on Dispersion' in pg.inner_text('body') and pg.locator('figure.dsc').count() == 0)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

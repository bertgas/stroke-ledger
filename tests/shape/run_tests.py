"""Shot shape: intent vs outcome for tee shots and approaches (entry, opt-in default, classification, Breakdown table, dashboard).
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/shape/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8731', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
# 3 rounds x 18 par 4s. Tee: draw intended; holes 0-8 executed (on line, draw), 9-13 double-cross (on line, slice), 14-17 started right but drew.
# Approach: fade intended, all on line and faded except every 3rd hole hooked. Executed drives score 4, double-crosses score 6.
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = (i) => Object.assign(T.newHole(4), {done: true, fw: i < 9 ? 'H' : 'R', lie: i < 9 ? 'F' : 'R', pen: 0, dl: 150, ap: 'd', gir: 'Y', putts: 2, pd: ['d', 'a'],
    score: i < 9 ? 4 : i < 14 ? 6 : 5, iT: 'dr', lT: i < 14 ? 'O' : 'R', cT: i < 9 ? 'dr' : i < 14 ? 'sl' : 'dr',
    iA: 'fd', lA: 'O', cA: i % 3 === 0 ? 'hk' : 'fd'});
  const R = (id, date) => ({id, date, course: 'C', nHoles: 18, rating: 72, slope: 113, yds: Array(18).fill(400), cur: 18, finished: true,
    holes: Array.from({length: 18}, (_, i) => mk(i))});
  s.rounds = [R('a', '2026-11-01'), R('b', '2026-11-08'), R('c', '2026-11-15')];
  s.activeId = null; s.viewId = 'c'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'break'; T.render(); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8731/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js: pg.evaluate(js)
    # ---------- Classification ----------
    r = T("() => { const f = window.__SL_TEST.shRes; return [f('dr','dr'), f('dr','hk'), f('dr','st'), f('dr','fd'), f('dr','sl'), f('fd','hk'), f('st','sl'), f('st','st'), f(null,'dr'), f('dr',null)] }")
    check('Classification: as intended / wrong amount / double-cross', r == ['Y', 'W', 'W', 'X', 'X', 'X', 'W', 'Y', None, None], r)
    # ---------- Entry: off by default, opt-in persists ----------
    T("""() => { const T = window.__SL_TEST, s = T.state;
        s.rounds = [{id: 'e', date: '2026-12-05', course: 'E', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
        s.activeId = 'e'; s.entryHide = ['clubs']; T.act('nav', 'play'); }""")
    check('New group starts collapsed even with an older saved list', pg.locator('button[data-a=shp]').count() == 0 and 'Shot shape' in pg.inner_text('.optbar'))
    pg.click('button[data-a=optmode]')
    H = lambda: T("window.__SL_TEST.state.rounds[0].holes[0]")
    grid = lambda u: T(f"[...document.querySelectorAll('button[data-a=shg][data-v^=\"{u}:\"]')].map(b => b.dataset.v)")
    check('Show optional details reveals it: intent row + one grid on the tee shot and the approach',
          pg.locator('button[data-a=shp][data-v^="T:i:"]').count() == 3 and pg.locator('button[data-a=shp][data-v^="A:i:"]').count() == 3 and len(grid('T')) == 9 and len(grid('A')) == 9)
    check('No logged intent yet: Straight shown (not stored), grid offers Curved left / As intended / Curved right (as intended in the middle)',
          pg.locator('button[data-a=shp][data-v="T:i:st"].on').count() == 1 and H().get('iT') is None and grid('T')[:3] == ['T:L:CL', 'T:L:Y', 'T:L:CR'])
    check('Labels: Intended Shot Shape, Start Line (vs. Intended), Shot Shape (vs. Intended)',
          all(x in ' '.join(pg.inner_text('main').split()) for x in ['Intended Shot Shape', 'Start Line (vs. Intended)', 'Shot Shape (vs. Intended)']))
    pg.click('button[data-a=shp][data-v="T:i:dr"]')
    heads = lambda: T("[...document.querySelector('.shg').querySelectorAll('.shh')].map(e => e.textContent).filter(Boolean)")
    check('Righty draw: Over draw / As intended / Under draw / Double cross',
          grid('T')[:4] == ['T:L:O', 'T:L:Y', 'T:L:U', 'T:L:X'] and heads() == ['Over draw', 'As intended', 'Under draw', 'Double cross'], (grid('T')[:4], heads()))
    pg.click('button[data-a=shp][data-v="T:i:fd"]')
    check('Righty fade: Under fade / As intended / Over fade / Double cross', heads() == ['Under fade', 'As intended', 'Over fade', 'Double cross'] and grid('T')[:4] == ['T:L:U', 'T:L:Y', 'T:L:O', 'T:L:X'], heads())
    T("() => { const T = window.__SL_TEST; T.act('hand', 'L'); T.act('nav', 'play') }")
    check('Lefty fade: Over fade / As intended / Under fade / Double cross', heads() == ['Over fade', 'As intended', 'Under fade', 'Double cross'], heads())
    pg.click('button[data-a=shp][data-v="T:i:dr"]')
    check('Lefty draw: Under draw / As intended / Over draw / Double cross', heads() == ['Under draw', 'As intended', 'Over draw', 'Double cross'], heads())
    pg.click('button[data-a=shp][data-v="T:i:st"]')
    check('Lefty straight unchanged: Curved left / As intended / Curved right', heads() == ['Curved left', 'As intended', 'Curved right'], heads())
    T("() => { const T = window.__SL_TEST; T.act('hand', 'R'); T.act('nav', 'play') }"); pg.click('button[data-a=shp][data-v="T:i:dr"]')
    pg.click('button[data-a=shg][data-v="T:R:X"]')
    check('One tap stores start line and shape vs intent', (H().get('iT'), H().get('lT'), H().get('oT')) == ('dr', 'R', 'X'), H())
    pg.click('button[data-a=shg][data-v="T:R:X"]')
    check('Tapping the same cell again clears it (intent kept)', (H().get('iT'), H().get('lT'), H().get('oT')) == ('dr', None, None), H())
    pg.click('button[data-a=shg][data-v="T:O:O"]'); pg.click('button[data-a=shp][data-v="T:i:fd"]')
    check('Switching draw -> fade keeps the outcome (same scale)', (H().get('iT'), H().get('oT')) == ('fd', 'O'), H())
    pg.click('button[data-a=shp][data-v="T:i:st"]')
    check('Switching to Straight clears an outcome that no longer applies', (H().get('iT'), H().get('lT'), H().get('oT')) == ('st', 'O', None), H())
    pg.click('button[data-a=shg][data-v="A:O:Y"]')
    check('Approach: one tap with no intent chosen stores the shown intent too', (H().get('iA'), H().get('lA'), H().get('oA')) == ('st', 'O', 'Y'), H())
    # Next hole remembers the intent per shot type
    T("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; h.iT = 'fd'; h.iA = 'dr'; h.done = true; T.state.rounds[0].cur = 1; T.render() }")
    check('Next hole: intent pre-filled from your last tee shot / approach, not stored until you tap',
          pg.locator('button[data-a=shp][data-v="T:i:fd"].on').count() == 1 and pg.locator('button[data-a=shp][data-v="A:i:dr"].on').count() == 1
          and T("window.__SL_TEST.state.rounds[0].holes[1].iT") is None and 'your last one' in pg.inner_text('main'))
    pg.click('button[data-a=shg][data-v="T:L:U"]')
    h1 = T("window.__SL_TEST.state.rounds[0].holes[1]")
    check('...one tap is the whole entry: fade intended, started left, under-curved', (h1.get('iT'), h1.get('lT'), h1.get('oT')) == ('fd', 'L', 'U'), h1)
    # Older entries (curve) convert
    conv = T("""() => { const T = window.__SL_TEST, h = T.newHole(4); const f = (i, c) => { h.iT = i; h.cT = c; h.oT = null; return T.shOut(h, 'T') };
        return [f('dr','dr'), f('dr','hk'), f('dr','st'), f('dr','fd'), f('dr','sl'), f('fd','sl'), f('fd','st'), f('fd','hk'), f('st','st'), f('st','hk'), f('st','fd')] }""")
    check('Older curve entries convert: as intended / over / under / double cross / curved L-R', conv == ['Y', 'O', 'U', 'X', 'X', 'O', 'U', 'X', 'Y', 'CL', 'CR'], conv)
    T("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[2]; Object.assign(h, {iT: 'dr', lT: 'O', cT: 'hk'}); T.state.rounds[0].cur = 2; T.render() }")
    check('Older entry shows on the grid as its converted cell (draw + hook = on line, over)', pg.locator('button[data-a=shg][data-v="T:O:O"].on').count() == 1)
    T("() => { const T = window.__SL_TEST; T.act('opthide', 'shape'); T.render() }")
    check('Turning it on stores an opt-in marker', '+shape' in T("window.__SL_TEST.state.entryHide") and 'clubs' in T("window.__SL_TEST.state.entryHide"))
    T("() => { const T = window.__SL_TEST; T.act('nav', 'play') }")
    check('Once on, shown without opening optional details', pg.locator('button[data-a=shp]').count() == 6 and pg.locator('button[data-a=shg]').count() >= 18)
    T("() => { const T = window.__SL_TEST; T.act('opthide', '*min') }")
    check('Essentials only turns it off again', '+shape' not in T("window.__SL_TEST.state.entryHide"))
    T("() => { const T = window.__SL_TEST; T.act('opthide', '*all') }")
    check('Show everything turns it on', '+shape' in T("window.__SL_TEST.state.entryHide"))
    # ---------- Analysis ----------
    T(SETUP)
    body = pg.inner_text('body')
    check('Breakdown: shape table with both categories', 'Shot shape: intent vs outcome' in body and 'Driving · 54 logged' in body and 'Approach · 54 logged' in body, body[:300])
    check('Driving headline rates (visible)', 'Driving: start line on 78%' in body and 'shape as intended 72%' in body and 'double-cross 28%' in body)
    rows = T("""() => [...document.querySelectorAll('table.dense tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()).filter(t => /^(Executed|Start line miss|Shape miss|Both missed)/.test(t.replace(/^\\u00a0+/, '')))""")
    check('Execution classes count correctly (drives: 27 / 12 / 15 / 0)', any(r.startswith('Executed 27') for r in rows) and any(r.startswith('Start line miss 12') for r in rows)
          and any(r.startswith('Shape miss 15') for r in rows), rows)
    check('Takeaway visible: costliest miss vs executed with a range', 'Driving: costliest miss is shape misses (15 shots)' in body and '±' in body, body)
    check('Matrix: double-cross share flagged red', pg.locator('table.shm td.bad').count() >= 2)
    check('Method collapsed', 'Double-cross = curved the opposite way' not in body and pg.locator('details.how', has_text='Executed').count() == 1)
    # Dashboard can add it
    T("() => { const T = window.__SL_TEST; T.state.dash = [{id: 'shape'}]; T.state.sub = 'dash'; T.render() }")
    check('Dashboard panel renders', 'Shot shape: intent vs outcome' in pg.inner_text('body'))
    # No shape data: prompt only
    T("() => { const T = window.__SL_TEST; T.state.rounds.forEach(r => r.holes.forEach(h => { delete h.iT; delete h.lT; delete h.cT; delete h.iA; delete h.lA; delete h.cA })); T.state.sub = 'break'; T.render() }")
    check('No shape data: a prompt, no table', 'Turn on Shot shape' in pg.inner_text('body') and pg.locator('table.shm').count() == 0)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

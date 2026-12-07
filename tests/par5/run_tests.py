"""Tests for par 5 approach-shot handling and the Holes tab layout (needs: pip install playwright && playwright install chromium).
Usage from the repo root: python3 tests/par5/run_tests.py ."""
import json, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8711', '--bind', '127.0.0.1', '-d', str(REPO)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(ok); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail and not ok else ''))

# Hole factory in the page: defaults match newHole(); o overrides fields.
H = """(o) => Object.assign(window.__SL_TEST.newHole(o.par || 5), {done: true, putts: 2, pd: ['c', 'a'], fw: 'H', lie: 'F', pen: 0}, o)"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto('http://127.0.0.1:8711/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js, *a: pg.evaluate(f'(a) => {{ const T = window.__SL_TEST, mk = {H}; return ({js})(a) }}', list(a))

    # Which shot was the approach
    check('apShot: par 4 = 2, par 3 = 1', T("() => [T.apShot(mk({par: 4})), T.apShot(mk({par: 3}))]") == [2, 1])
    check('apShot: yards left in the approach bucket = went for it in 2', T("() => T.apShot(mk({dl: 230, ap: 'e'}))") == 2)
    check('apShot: approach much shorter than yards left = laid up', T("() => T.apShot(mk({dl: 230, ap: 'b'}))") == 3)
    check('apShot: green hit in 2 strokes = 2', T("() => T.apShot(mk({gir: 'Y', score: 4, putts: 2}))") == 2)
    check('apShot: your setting wins', T("() => T.apShot(mk({dl: 230, ap: 'e', an: 3}))") == 3)

    # Chips before the first putt (the bug)
    gc = T("() => { const h = mk({dl: 230, ap: 'e', gir: 'L', score: 5, putts: 1}); T.autoGc(h); return h.gc }")
    check('autoGc: went for it, missed, chip-chip-putt for 5 = 2 chips (was 1)', gc == 2, gc)
    gc = T("() => { const h = mk({dl: 230, ap: 'b', gir: 'L', score: 5, putts: 1}); T.autoGc(h); return h.gc }")
    check('autoGc: laid up, missed, chip-putt for 5 = 1 chip (unchanged)', gc == 1, gc)
    gc = T("() => { const h = mk({an: 4, gir: 'L', score: 6, putts: 1}); T.autoGc(h); return h.gc }")
    check('autoGc: approach as 4th shot, chip, putt for 6 = 1 chip (was 2)', gc == 1, gc)

    # Putt limits
    b = T("() => T.puttsBounds(mk({gir: 'Y', score: 4, putts: 2}))")
    check('puttsBounds: birdie with green hit allows 1-2 putts (on in 2 possible)', b == {'lo': 1, 'hi': 2}, b)
    b = T("() => T.puttsBounds(mk({an: 3, gir: 'Y', score: 5, putts: 2}))")
    check('puttsBounds: approach set as 3rd shot, par = exactly 2 putts', b == {'lo': 2, 'hi': 2}, b)
    b = T("() => T.puttsBounds(mk({an: 2, gir: 'L', gct: 1, gc: 1, score: 5, putts: 2}))")
    check('puttsBounds: went for it in 2, 1 chip, par = up to 2 putts', b['hi'] == 2, b)

    # The reported case: par 5, on in 2, par 5 scored -> exactly 3 putts (was 2-4)
    b = T("() => T.puttsBounds(mk({an: 2, gir: 'Y', score: 5, putts: 2}))")
    check('puttsBounds: approach 2nd, green hit, par = exactly 3 putts', b == {'lo': 3, 'hi': 3}, b)
    b = T("() => T.puttsBounds(mk({dl: 240, ap: 'e', gir: 'Y', score: 5, putts: 2}))")
    check('puttsBounds: auto "went for it" (yards left = approach bucket), par = exactly 3 putts', b == {'lo': 3, 'hi': 3}, b)
    b = T("() => T.puttsBounds(mk({dl: 240, ap: 'b', gir: 'Y', score: 5, putts: 2}))")
    check('puttsBounds: auto "laid up", par = exactly 2 putts', b == {'lo': 2, 'hi': 2}, b)
    b = T("() => T.puttsBounds(mk({gir: 'Y', score: 5, putts: 2, fw: null}))")
    check('puttsBounds: green hit, approach shot unknown = 2-3 putts, never 4', b == {'lo': 2, 'hi': 3}, b)
    b = T("() => T.puttsBounds(mk({gir: 'L', score: 5, putts: 1}))")
    check('puttsBounds: missed green, approach unknown = at most 2 putts for par', b == {'lo': 0, 'hi': 2}, b)

    # Strokes gained: components add up, layup measured, nothing left unallocated
    rnd = """(holes) => ({id: 't', date: '2026-12-01', course: 'Test', nHoles: holes.length, rating: 72, slope: 113,
        yds: holes.map(h => h.par === 5 ? 540 : h.par === 4 ? 400 : 170), holes, cur: 0, finished: true})"""
    res = T(f"""() => {{
        const R = ({rnd});
        const inTwo = mk({{dl: 250, ap: 'e', gir: 'Y', score: 4, putts: 2, pd: ['g', 'a']}});
        const layup = mk({{dl: 260, ap: 'b', gir: 'Y', score: 5, putts: 2, pd: ['d', 'a']}});
        const missIn2 = mk({{dl: 240, ap: 'e', gir: 'L', score: 5, putts: 1, pd: ['a'], gd: 'b', gl: 'F'}}); T.autoGc(missIn2);
        const c = T.calc([R([inTwo, layup, missIn2])], 'tour'), g = c.sg;
        const parts = g.ott + g.app + g.appArg + g.arg + g.putt + g.pen + g.other + g.crs + g.lay;
        return {{tot: g.tot, parts, other: g.other, lay: g.lay, layN: c.layN, split: c.split, gc: missIn2.gc}};
    }}""")
    check('calc: components sum to total', abs(res['tot'] - res['parts']) < 1e-9, res)
    check('calc: par 5s no longer land in "Unallocated full shots"', abs(res['other']) < 1e-9, res)
    check('calc: one layup measured, all three par 5s split', res['layN'] == 1 and res['split'] == 3, res)
    lay = T(f"""() => {{
        const R = ({rnd}), h = mk({{dl: 260, ap: 'b', gir: 'Y', score: 5, putts: 2, pd: ['d', 'a']}});
        const c = T.calc([R([h])], 'tour'); return c.sg.lay / c.k;
    }}""")
    exp = T("() => { const B = T.bench('tour'); return T.ssExp('F', 260).e - 1 - B.eab }")
    check('calc: layup SG = E(260 yds fairway) - 1 - E(50-100 yds)', abs(lay - exp) < 1e-9, (lay, exp))

    # Old rounds: chip counts re-derived on load
    old = {'v': 5, 'rounds': [{'id': 'o1', 'date': '2026-11-01', 'course': 'Old', 'nHoles': 1, 'holes': [
        dict(par=5, score=5, putts=1, pd=['a'], fw='H', lie='F', pen=0, ap='e', dl=235, gir='L', gd='b', gl='F', gc=1, done=True, t=1, at=1, lt=1)],
        'cur': 0, 'finished': True}]}
    key = 'stroke-ledger.v1'
    pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [key, json.dumps(old)]); pg.reload()
    gc = pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].gc")
    check('migration: logged par 5 played in 2 gets its chip count fixed on load', gc == 2, (key, gc))

    # Hole entry: selector shows, infers, and sets
    pg.evaluate("localStorage.clear()"); pg.reload()
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state, h = Object.assign(T.newHole(5), {fw: 'H', dl: 245});
        s.rounds.push({id: 'p', date: '2026-12-04', course: 'Play', nHoles: 1, holes: [h], cur: 0, finished: false}); s.activeId = 'p'; T.act('nav', 'play'); }""")
    body = pg.inner_text('body')
    check('UI: par 5 shows "Approach was" with auto = laid up', 'Approach was' in body and 'auto: laid up' in body)
    pg.click('button[data-a=an][data-v="2"]')
    h = pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0]")
    check('UI: choosing 2nd shot sets it and fills approach bucket from yards left', h.get('an') == 2 and h.get('ap') == 'e', h)
    pg.click('button[data-a=an][data-v="2"]')
    check('UI: tapping it again returns to auto', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].an") is None)

    # GIR is never pre-selected on a new hole; tapping Hit is what limits the putt options
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state;
        s.rounds = [{id: 'g', date: '2026-12-04', course: 'Gir', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
        s.activeId = 'g'; T.act('nav', 'play'); }""")
    pg.click('button[data-a=fw][data-v=H]')
    on = pg.evaluate("[...document.querySelectorAll('button[data-a=gir].on')].map(b => b.textContent)")
    check('GIR: no button selected on a fresh hole (par score, 2 putts)', on == [], on)
    check('Save lists what is missing (approach result) until it is chosen', 'approach result' in pg.inner_text('.savemiss'))
    cur0 = pg.evaluate("window.__SL_TEST.state.rounds.find(r => r.id === window.__SL_TEST.state.activeId).cur")
    pg.click('button[data-a=save]'); pg.wait_for_timeout(100)
    check('Tapping Save with something missing does not save', pg.evaluate("window.__SL_TEST.state.rounds.find(r => r.id === window.__SL_TEST.state.activeId).cur") == cur0)
    pg.click('button[data-a=step][data-v="-1"]'); pg.click('button[data-a=putts][data-v="1"]')
    on = pg.evaluate("[...document.querySelectorAll('button[data-a=gir].on')].map(b => b.textContent)")
    check('GIR: still not selected after changing score and putts', on == [], on)
    pg.click('button[data-a=gir][data-v=Y]')
    opts = pg.evaluate("[...document.querySelectorAll('button[data-a=putts]')].map(b => b.textContent)")
    check('GIR: tapping Hit selects it and limits putts (birdie on a par 4 = 1 putt)', opts == ['1'] and not pg.is_disabled('button[data-a=save]'), opts)

    # Same case through the screen: par 5, fairway, approach 2nd, Hit, par
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state;
        s.rounds = [{id: 'p5', date: '2026-12-04', course: 'P5', nHoles: 1, holes: [T.newHole(5)], cur: 0, finished: false}];
        s.activeId = 'p5'; T.act('nav', 'play'); }""")
    pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=an][data-v="2"]'); pg.click('button[data-a=gir][data-v=Y]')
    opts = pg.evaluate("[...document.querySelectorAll('button[data-a=putts]')].map(b => b.textContent)")
    check('UI: par 5 on in 2 with a par shows only 3 putts', opts == ['3'], opts)

    # Holes tab: both nines keep equal column widths with half a round played
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state;
        const holes = Array.from({length: 18}, (_, i) => Object.assign(T.newHole(4), {done: i < 5, score: i < 5 ? 5 : 4, putts: 2, fw: 'H', gir: 'M'}));
        s.rounds = [{id: 'h', date: '2026-12-04', course: 'Half', nHoles: 18, holes, cur: 5, finished: false}];
        s.activeId = null; s.viewId = 'h'; s.scope = 'round'; s.view = 'summary'; s.sub = 'holes'; T.render(); }""")
    w = pg.evaluate("""() => [...document.querySelectorAll('table.hsg')].map(t => [...t.querySelectorAll('thead th')].slice(1).map(th => Math.round(th.getBoundingClientRect().width)))""")
    flat = [x for t in w for x in t]
    check('Holes tab: two tables of 9 hole columns', len(w) == 2 and all(len(t) == 9 for t in w), w)
    check('Holes tab: every hole column the same width, played or not, front and back', max(flat) - min(flat) <= 1, w)
    pg.screenshot(path='/tmp/holes_tab.png', full_page=True)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()

srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

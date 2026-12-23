"""Tests for the custom Analysis dashboard (needs: pip install playwright && playwright install chromium).
Usage from the repo root: python3 tests/dashboard/run_tests.py ."""
import json, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8713', '--bind', '127.0.0.1', '-d', str(REPO)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))

SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = o => Object.assign(T.newHole(o.par || 4), {done: true, putts: 2, pd: ['c', 'a'], fw: 'H', lie: 'F', pen: 0, gir: 'Y', ap: 'c'}, o);
  const R = (id, date, off) => ({id, date, course: 'C', nHoles: 18, rating: 71.5, slope: 128, cond: {w: off % 2 ? 'W' : 'C', f: 'N'},
    si: [...Array(18).keys()].map(i => i + 1), yds: Array.from({length: 18}, (_, i) => i % 6 === 2 ? 165 : i % 6 === 5 ? 520 : 390),
    holes: Array.from({length: 18}, (_, i) => { const par = i % 6 === 2 ? 3 : i % 6 === 5 ? 5 : 4, bad = (i + off) % 5 === 0;
      return mk({par, score: par + (bad ? 2 : (i + off) % 3 === 0 ? 1 : 0), putts: bad ? 3 : 2, pd: bad ? ['f', 'c', 'a'] : ['d', 'a'], fw: par === 3 ? null : (i % 2 ? 'H' : 'L'),
        dl: par === 4 ? 150 : par === 5 ? 250 : undefined, an: par === 5 ? 3 : undefined, ap: par === 3 ? 'd' : par === 5 ? 'b' : 'd', gir: bad ? 'L' : 'Y', gd: 'b', gl: 'R', gc: 1,
        pen: (i + off) % 7 === 0 ? 1 : 0, ps: (i + off) % 14 === 0 ? 'T' : null, tc: 'D', ac: '7i', ss: bad ? 1 : null}) }), cur: 18, finished: true});
  s.rounds = [R('a', '2026-11-01', 0), R('b', '2026-11-08', 1), R('c', '2026-11-15', 2), R('d', '2026-11-22', 3)];
  s.activeId = null; s.viewId = 'd'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'dash'; T.render(); }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto('http://127.0.0.1:8713/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.evaluate(SETUP)
    st = lambda: pg.evaluate("window.__SL_TEST.state.dash")

    body = pg.inner_text('body')
    check('Dashboard tab exists and shows the default layout', 'My dashboard' in body and 'Strokes gained by component' in body and 'Fairways hit' in body)
    check('Default: 8 cells, stats half width, sections full width',
          pg.locator('.dgrid .dcell').count() == 8 and pg.locator('.dcell.dh').count() == 6 and pg.locator('.dcell.df').count() == 2)
    w = pg.evaluate("[...document.querySelectorAll('.dcell')].slice(0, 3).map(e => Math.round(e.getBoundingClientRect().width))")
    check('Half-width tiles sit side by side; full width spans both', abs(w[0] - w[1]) <= 1 and w[2] > w[0] * 1.8, w)
    check('Untouched dashboard is not stored (follows the default)', st() is None)

    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = null; T.act('nav', 'summary') }")
    o = pg.evaluate("[...document.querySelectorAll('.tfz button[data-a=sub]')].map(b => b.dataset.v)"); check('Tab order: Overview, Breakdown, Work on, Dashboard, Explorer, Holes', o == ['over', 'break', 'work', 'dash', 'expl', 'holes'], o)
    check('Analysis opens on Dashboard by default', pg.locator('button[data-a=sub][data-v=dash].on').count() == 1 and 'My dashboard' in pg.inner_text('body'))
    pg.reload()
    check('After reopening the app, Analysis still opens on Dashboard', pg.evaluate("() => { const T = window.__SL_TEST; T.act('nav', 'summary'); return document.querySelector('button[data-a=sub].on').dataset.v }") == 'dash')
    pg.evaluate(SETUP)
    # Edit: add, reorder, resize, remove
    pg.click('button[data-a=dedit]')
    check('Edit mode lists the current widgets', pg.locator('.drow').count() == 8)
    pg.click('button[data-a=dadd][data-v=appclub]'); pg.click('button[data-a=dadd][data-v="m.three"]')
    d = st(); check('Add: section full width, number half width, appended in order', d[-2] == {'id': 'appclub', 'w': 'f'} and d[-1] == {'id': 'm.three', 'w': 'h'}, d)
    pg.click('button[data-a=dadd][data-v="m.three"]')
    check('Tapping an added item again removes it', all(x['id'] != 'm.three' for x in st()))
    pg.click('button[data-a=dup][data-v="8"]')
    check('Move up swaps with the item above', st()[7]['id'] == 'appclub' and st()[8]['id'] == 'patterns', st())
    pg.click('button[data-a=ddn][data-v="0"]')
    check('Move down swaps with the item below', st()[0]['id'] == 'x.hcp' and st()[1]['id'] == 'sg.tot', st())
    check('Number tiles have no width toggle (always one cell)', pg.locator('.drow >> nth=0').locator('button[data-a=dsize]').count() == 0 and 'Tile' in pg.inner_text('.drow >> nth=0'))
    pg.click('button[data-a=dsize][data-v="2"]')
    check('Width toggle on a section: full -> half', st()[2]['w'] == 'h', st()[2])
    pg.click('button[data-a=dsize][data-v="2"]')
    pg.click('button[data-a=ddel][data-v="1"]')
    check('Remove deletes just that item', len(st()) == 8 and all(x['id'] != 'sg.tot' for x in st()), st())
    pg.click('button[data-a=dedit]')
    check('Done shows the dashboard in the new order', pg.locator('.dgrid .dcell').count() == 8 and 'Handicap (est.)' in pg.inner_text('.dgrid .dcell >> nth=0'))

    # Persistence: local, export, cloud meta
    pg.reload()
    check('Layout survives a reload', len(st() or []) == 8 and st()[0] == {'id': 'x.hcp', 'w': 'h'}, st())
    check('Edit mode itself is not saved', not pg.evaluate("window.__SL_TEST.state.dashEdit"))

    # Every widget in the catalogue renders, in both scopes and two benchmarks, with no errors
    ids = pg.evaluate("[...document.querySelectorAll('button[data-a=dadd]')].length") or 0
    pg.evaluate(SETUP)
    pg.click('button[data-a=dedit]')
    all_ids = pg.evaluate("[...document.querySelectorAll('button[data-a=dadd]')].map(b => b.dataset.v)")
    pg.evaluate("(ids) => { const T = window.__SL_TEST; T.state.dash = ids.map(id => ({id, w: 'f'})); T.state.dashEdit = false; T.render() }", all_ids)
    bad = []
    for scope in ('round', 'all', 'last5'):
        for tier in ('tour', '15'):
            pg.evaluate(f"() => {{ const T = window.__SL_TEST; T.state.scope = '{scope}'; T.state.tier = '{tier}'; T.render() }}")
            n = pg.locator('.dgrid .dcell').count()
            fl = pg.evaluate("[...document.querySelectorAll('.dcell .flag')].map(e => e.textContent).filter(t => t.startsWith('Could not draw'))")
            if n != len(all_ids) or fl: bad.append((scope, tier, n, fl))
    check(f'All {len(all_ids)} catalogue items render in every scope and benchmark', len(all_ids) >= 40 and not bad, bad)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.scope = 'all'; T.render() }")
    pg.screenshot(path='/tmp/dash_all.png', full_page=True)

    # A dashboard number matches the tab it comes from
    v = pg.evaluate("""() => { const T = window.__SL_TEST; T.state.dash = [{id: 'sg.app', w: 'h'}, {id: 'm.gir', w: 'h'}]; T.render();
        const tiles = [...document.querySelectorAll('.dtv')].map(e => e.textContent); T.state.sub = 'over'; T.render();
        const row = [...document.querySelectorAll('.brow')].find(r => r.firstElementChild.textContent.replace(' ›', '') === 'Approach');
        const ov = row.querySelector('.bv').firstChild.textContent; T.state.sub = 'dash'; T.render(); return {tiles, ov} }""")
    check('SG approach tile equals the Overview bar', v['tiles'][0] == v['ov'], v)

    # Remove all / reset; unknown ids ignored
    pg.click('button[data-a=dedit]'); pg.click('button[data-a=dclear]')
    check('Remove all leaves an empty, stored dashboard', st() == [])
    pg.click('button[data-a=dedit]')
    check('Empty dashboard explains how to add', 'Your dashboard is empty' in pg.inner_text('body'))
    pg.click('button[data-a=dedit]'); pg.click('button[data-a=dreset]')
    check('Reset returns to the default', st() is None and pg.locator('.drow').count() == 8)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.dash = [{id: 'gone.widget', w: 'h'}, {id: 'm.gir', w: 'h'}]; T.state.dashEdit = false; T.render() }")
    check('Unknown widget ids are skipped', pg.locator('.dgrid .dcell').count() == 1)
    edge = pg.evaluate("(() => { const p = document.querySelector('.panel, .dcell'), f = document.createElement('div'); f.style.borderTop = '1px solid var(--line)'; document.body.appendChild(f); const r = [getComputedStyle(p).borderTopColor, getComputedStyle(f).borderTopColor]; f.remove(); return r })()")
    check('Section cards use the stronger edge (#C6C6C6), darker than inner dividers', edge[0] == 'rgb(198, 198, 198)' and edge[0] != edge[1], edge)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.dash = []; T.state.rounds = []; T.render() }")
    check('No rounds: no crash', 'Save at least one hole' in pg.inner_text('body'))
    # Every number tile the same size, phone and desktop; tiles set to full width still take one cell; gaps backfilled
    for W in (390, 1440):
        pg.set_viewport_size({'width': W, 'height': 900})
        pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds = T.state.rounds.length ? T.state.rounds : []; }")
        pg.evaluate(SETUP)
        pg.evaluate("() => { const T = window.__SL_TEST; T.state.dash = [['sg.tot','h'],['sgbars','f'],['x.hcp','h'],['m.fir','f'],['patterns','f'],['x.drive','h'],['m.s3','h'],['sg.pen','h']].map(([id,w]) => ({id, w})); T.render() }")
        pg.wait_for_timeout(200)
        sz = pg.evaluate("[...document.querySelectorAll('.dstat')].map(c => { const r = c.getBoundingClientRect(); return Math.round(r.width) + 'x' + Math.round(r.height) })")
        check(f'{W}px: all number tiles identical in size (incl. one set to full width, one with no value)', len(set(sz)) == 1 and len(sz) == 6, sz)
        cells = pg.evaluate("""() => { const g = document.querySelector('.dgrid').getBoundingClientRect().top;
            return [...document.querySelectorAll('.dgrid .dcell')].map(c => { const b = c.getBoundingClientRect(); return [Math.round(b.top - g), Math.round(b.height)] }) }""")
        check(f'{W}px: boxes fit their content: no dead space at the bottom, nothing overlaps',
              pg.evaluate("""() => { const C = [...document.querySelectorAll('.dgrid .dcell')], R = C.map(c => c.getBoundingClientRect());
                return C.every((c, i) => c.classList.contains('dstat') || R[i].bottom - Math.max(...[...c.children].map(x => x.getBoundingClientRect().bottom)) <= 20)
                  && R.every((a, i) => R.every((b, j) => i >= j || a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1)) }"""), cells)
        if W == 390:
            rows = pg.evaluate("[...document.querySelectorAll('.dgrid .dcell')].map(c => [c.classList.contains('dstat') ? 't' : 's', Math.round(c.getBoundingClientRect().top)])")
            singles = [y for k, y in rows if k == 't' and sum(1 for k2, y2 in rows if k2 == 't' and y2 == y) == 1]
            check('390px: tiles pair up (at most one tile alone in a row)', len(singles) <= 1, rows)
    pg.set_viewport_size({'width': 390, 'height': 844})
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()

srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

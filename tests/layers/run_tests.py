"""Layers in Analysis: an area → one group of shots → one hole. The path bar always names where you are and what comes next; nothing is lost.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/layers/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8779', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
SEED = """() => { const T = __SL_TEST, s = T.state, D = ['e', 'f', 'g', 'd', 'h'];
  s.rounds = Array.from({length: 4}, (_, k) => ({id: 'r:' + k, date: '2026-10-0' + (k + 1), course: k % 2 ? 'Beta & Co' : 'Alpha', nHoles: 18, cur: 0, finished: true, yds: Array(18).fill(400), holes: Array.from({length: 18}, (_, i) => { const n = i % 6 === 0 ? 3 : i % 3 === 0 ? 1 : 2, miss = i % 4 === 0;
    return Object.assign(T.newHole(4), {fw: 'H', lie: 'F', lt: 1, ap: 'c', at: 1, gir: miss ? 'S' : 'Y', gd: miss ? 'a' : null, gl: miss ? 'R' : null, putts: n, pt: 1, pd: i === 17 ? [null, 'a'] : [D[(i + k) % 5], 'b', 'a'].slice(0, n), pk: ['S', 'M', 'S'].slice(0, n), pr: n > 1 ? [{sp: 'h'}] : [], score: n + 2 + (miss ? 1 : 0), done: true}) })}));
  s.view = 'summary'; s.scope = 'all'; s.tier = '10'; s.solid = false; T.act('sub', 'over') }"""
SEED2 = """() => { const T = __SL_TEST, s = T.state, pars = [4, 4, 3, 5, 4, 4, 3, 4, 5];
  s.rounds = Array.from({length: 4}, (_, k) => ({id: 'n' + k, date: '2026-10-0' + (k + 1), course: 'Alpha', nHoles: 18, cur: 0, finished: true, yds: Array.from({length: 18}, (_, i) => ({3: 165, 4: 370 + (i * 13) % 100, 5: 520})[pars[i % 9]]), holes: Array.from({length: 18}, (_, i) => { const p = pars[i % 9], j = i + k, hit = j % 3 !== 0, g = j % 2 === 0, n = j % 7 === 0 ? 3 : 2;
    return Object.assign(T.newHole(p), {fw: p > 3 ? (hit ? 'H' : j % 2 ? 'L' : 'R') : null, tc: p > 3 ? (j % 4 ? 'D' : '3W') : null, dd: p > 3 && j % 5 ? 215 + (j * 17) % 90 : null, dl: p === 5 ? 280 : null, lie: p === 3 ? 'T' : hit ? 'F' : 'R', lt: 1, ap: 'bcd'[j % 3], at: 1, ac: ['7i', 'PW', '5i'][j % 3], gir: g ? 'Y' : ['S', 'SR', 'L'][j % 3], gd: g ? null : 'abc'[j % 3], gl: g ? null : 'FRS'[j % 3], ss: g ? null : j % 4 === 1 ? 1 : 0, putts: n, pt: 1, pd: ['e', 'b', 'a'].slice(0, n), sT: 'S', sA: j % 4 ? 'S' : 'M', sG: 'S', xT: (j % 9) - 4, xA: (j % 7) - 3, yA: (j % 5) - 2, score: p - 2 + n + (g ? 0 : 1), done: true}) })}));
  s.scope = 'all'; s.tier = '10'; s.solid = false; s.pv = 'pic'; T.act('sub', 'over') }"""
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for th in ('light', 'dark'):
        cx = br.new_context(viewport={'width': 390, 'height': 844}, color_scheme=th); pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8779/'); pg.evaluate(SEED)
        txt = lambda q: pg.inner_text(q).replace('\n', ' '); path = lambda: pg.evaluate("[...document.querySelectorAll('.lay .ly')].map(e => e.className.replace('ly ', '') + ':' + e.textContent.replace('‹ ', ''))"); H2 = lambda: pg.inner_text('.drh h2').split('\n')[0]
        N = pg.evaluate("__SL_TEST.state.rounds.reduce((a, r) => a + r.holes.reduce((b, h) => b + h.putts, 0), 0)")
        check(f'{th} Overview: the four area rows are marked as opening', pg.locator('.brow.tapr').count() == 4 and all('›' in x for x in pg.locator('.brow.tapr .lk').all_inner_texts()) and 'every shot' in txt('.w-sgbars .tapn'))
        pg.evaluate("document.querySelector('.brow.tapr[data-v=putt]').scrollIntoView({block: 'center'})"); y0 = pg.evaluate('scrollY'); pg.click('.brow.tapr[data-v=putt] .lk')
        check('Layer 2: path names here, next and last', path() == ['done:Analysis', 'cur:Putting', 'next:NextOne distance', 'far:One hole'], path())
        check('...and says what the next layer holds', 'Layer 2 of 4' in txt('.layn') and 'every putt' in txt('.layn') and pg.evaluate('scrollY') == 0, txt('.layn'))
        check('Every putting stat is on the page', all(x in txt('.drts') for x in ('Putts / 18', 'Putts per GIR', '1-putt', '3-putt')) and all(x in txt('#app') for x in ('Putting misses: why', 'Strokes gained by strike', 'Mental game')))
        pic = pg.evaluate("[...document.querySelectorAll('.drc')].map(b => b.dataset.v + '=' + b.querySelector('b').textContent)")
        pg.click('button[data-a=pv][data-v=tab]'); tab = pg.evaluate("[...document.querySelectorAll('.w-putt tr.tapr')].filter(r => !r.hidden).map(r => r.dataset.v + '=' + r.cells[r.cells.length - 1].firstChild.textContent)")
        check('Table shows the same distances and numbers as the picture', pic == tab and len(pic) >= 6, (pic, tab))
        pg.click('.w-putt tr.tapr >> nth=1'); back2 = 'Table stays chosen'
        check('Layer 3 from a table row', path()[0:3] == ['done:Analysis', 'done:Putting', 'cur:2–4 ft'] and path()[3] == 'next:NextOne hole' and H2() == 'Putts from 2–4 ft', path())
        n = pg.evaluate("__SL_TEST.state.rounds.reduce((a, r) => a + r.holes.reduce((b, h) => b + h.pd.slice(0, h.putts).filter(d => d === 'b').length, 0), 0)")
        check('Counts match the rounds', f'of {n}' in txt('.drts') and f'All {n}' in txt('.drfl'), (n, txt('.drts')))
        if pg.locator('.drmore').count(): pg.click('.drmore')
        check('Every one is listed', pg.locator('.drl .drr').count() == n, pg.locator('.drl .drr').count())
        a = pg.evaluate("[...document.querySelectorAll('.drl .drr > span:first-child small')].map(e => e.textContent)"); check('Newest round first', a[0].startswith('Oct 4') and a[-1].startswith('Oct 1'), (a[0], a[-1]))
        pg.click('button[data-a=drf][data-v="f:miss"]'); m = pg.locator('.drl .drr').count(); check('Missed filter', 0 < m < n and 'holed' not in txt('.drl'), m); pg.click('button[data-a=drf][data-v="f:all"]')
        pg.click('button[data-a=drf][data-v="so:cost"]'); v = [float(x.replace('−', '-').replace('+', '')) for x in pg.evaluate("[...document.querySelectorAll('.drl .drr > b')].map(e => e.textContent).filter(t => t !== '–')")]; check('Costliest first', v == sorted(v), v[:6])
        pg.evaluate('scrollTo(0, 260)'); y3 = pg.evaluate('scrollY'); lab = txt('.drl .drr >> nth=5'); pg.click('.drl .drr >> nth=5')
        check('Layer 4: the hole, tapped putt marked, says it is the last layer', path()[2] == 'done:2–4 ft' and path()[3].startswith('cur:Hole ') and 'Last layer' in txt('.layn') and pg.locator('.drs .on').count() == 1 and H2() in lab and 'Tee shot' in txt('.drs') and 'Approach' in txt('.drs'), (path(), lab))
        pg.click('.lay .done >> nth=2'); check('Back a layer: same list, same place, same filters', H2() == 'Putts from 2–4 ft' and abs(pg.evaluate('scrollY') - y3) < 3 and pg.locator('button.on[data-v="so:cost"]').count() == 1, (pg.evaluate('scrollY'), y3))
        pg.click('.lay .done >> nth=1'); check('Back to Putting: ' + back2, H2() == 'Putting' and pg.locator('button.on[data-a=pv][data-v=tab]').count() == 1)
        pg.click('button[data-a=pv][data-v=pic]'); pg.click('.lay .done >> nth=0'); check('Back to Analysis, where it was left', pg.locator('.lay').count() == 0 and abs(pg.evaluate('scrollY') - y0) < 3, (pg.evaluate('scrollY'), y0))
        pg.click('.brow.tapr[data-v=putt] .lk'); check('No-distance putts have their own way in', '4 putts with no distance' in txt('#app')); pg.click('button[data-v="putt|d:?"]'); check('...and list', pg.locator('.drl .drr').count() == 4 and H2() == 'Putts with no distance'); pg.click('.lay .done >> nth=1')
        pg.click('button[data-v="putt|all"]'); check('All putts: every putt counted', f'All {N}' in txt('.drfl'), N); pg.click('button[data-a=scope][data-v=last5]'); check('Changing rounds keeps the layer', H2() == 'All putts')
        for w in (320, 360, 390, 430, 1200):
            pg.set_viewport_size({'width': w, 'height': 844}); bad = []
            for v in ('putt', 'putt|d:b', 'putt|all', 'putt|d:b|r:1:0:1'):
                pg.evaluate("v => { __SL_TEST.state.drill = {v, y: [], n: 0, f: 'all'}; __SL_TEST.render() }", v); pg.wait_for_timeout(60)
                r = pg.evaluate("[document.documentElement.scrollWidth <= innerWidth + 1, [...document.querySelectorAll('.ly,.drt b,.drr b,.drc b')].every(e => e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).display === 'inline'), (() => { const L = [...document.querySelectorAll('.ly')].map(e => e.getBoundingClientRect()); return L.every((q, i) => q.right <= innerWidth + 1 && (!i || q.left >= L[i - 1].right)) })()]")
                if not all(r): bad.append((v, r))
            check(f'{w}px: path bar and all layers fit', not bad, bad)
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.evaluate("__SL_TEST.state.solid = true; __SL_TEST.state.drill = {v: 'putt', y: []}; __SL_TEST.render()"); check('Enough data works on the Putting page', pg.locator('.solidn').count() == 1)
        pg.evaluate("__SL_TEST.state.solid = false; __SL_TEST.act('sub', 'break')"); check('Breakdown: all its sections still there, plus a way into each area', pg.locator('.dra button').count() == 4 and pg.locator('.lay').count() == 0 and pg.locator('.wcell').count() >= 12, pg.locator('.wcell').count())
        pg.click('.dra button[data-v=putt]'); pg.click('button[data-a=drq]'); check('Explorer opens set to putting', pg.locator('button.on[data-a=qc][data-v=putt]').count() == 1 and pg.locator('.lay').count() == 0)
        # ---------- The other areas ----------
        pg.evaluate(SEED2)
        num = lambda t: float(t.replace('−', '-').replace('+', '').split('±')[0].replace('*', '')) if t not in ('–', '') else 0
        go = lambda v: pg.evaluate("v => { __SL_TEST.state.drill = null; __SL_TEST.act('drill', v) }", v)
        for area, name, dims in (('ott', 'Off the tee', 'dlvk'), ('app', 'Approach', 'dlkp'), ('arg', 'Around the green', 'dls')):
            pg.evaluate("__SL_TEST.act('sub', 'over')"); pg.click(f'.brow.tapr[data-v={area}] .lk'); tot = pg.evaluate("a => __SL_TEST.calc(__SL_TEST.state.rounds, '10').sh.filter(q => q.c === a).length", area)
            check(f'{th} {name}: opens from its row, next layer named', H2() == name and path()[2].startswith('next:') and 'Next:' in txt('.layn'), path())
            head = num(pg.inner_text('.drh b').split('\n')[0])
            for d in dims:
                pg.click(f'button[data-a=drf][data-v="dim:{d}"]'); pg.click('button[data-a=pv][data-v=pic]')
                P = pg.evaluate("[...document.querySelectorAll('.drc')].map(b => [b.dataset.v, b.querySelector('b').textContent, parseInt(b.querySelector('small').textContent)])")
                m = pg.evaluate("a => { const b = [...document.querySelectorAll('.drlk .drgo')].find(b => b.dataset.v.endsWith('%3F') || b.dataset.v.endsWith(':?')); return b ? parseInt(b.textContent) : 0 }", area)
                check(f'{name} by {d}: every shot is in a group or in the not-logged list', sum(x[2] for x in P) + m == tot and len(P) >= 1, (P, m, tot))
                if not m: check(f'{name} by {d}: bars add up to the total', abs(sum(num(x[1]) for x in P) - head) <= .05 * len(P) + .06, (P, head))
                pg.click('button[data-a=pv][data-v=tab]'); T = pg.evaluate("[...document.querySelectorAll('.w-drtab tr.tapr')].map(r => [r.dataset.v, r.cells[r.cells.length - 1].firstChild.textContent, parseInt(r.cells[1].textContent)])")
                check(f'{name} by {d}: table and picture agree', T == P, (T, P)); pg.click('button[data-a=pv][data-v=pic]')
                v, sgv, n = P[-1]; pg.click('.drc >> nth=-1'); t = txt('.drts')
                check(f'{name} by {d}: layer 3 has the same count and strokes', f'All {n}' in txt('.drfl') and (sgv == '–' or sgv in t), (v, sgv, n, t))
                pg.click('.drl .drr'); check(f'{name} by {d}: layer 4 marks the shot', pg.locator('.drs .on').count() == 1 and 'Last layer' in txt('.layn')); pg.click('.lay .done >> nth=1')
                check(f'{name} by {d}: back keeps the grouping', pg.locator(f'button.on[data-v="dim:{d}"]').count() == 1 and H2() == name)
            pg.click('button[data-a=drq]'); check(f'{name}: Explorer opens on it', pg.locator(f'button.on[data-a=qc][data-v={area}]').count() == 1)
        go('app'); H = ' '.join(pg.evaluate("[...document.querySelectorAll('#app h3')].map(e => e.textContent)")); check('Approach keeps every approach table', all(x in H for x in ('distance and lie', 'Approach by club', 'Strokes gained by club', 'Proximity from the fairway', 'Approach misses by distance', 'Strokes gained by strike', 'Shot shape', 'Dispersion', 'Mental game')), H)
        go('ott'); H = ' '.join(pg.evaluate("[...document.querySelectorAll('#app h3')].map(e => e.textContent)")); check('Driving keeps every driving table', all(x in H for x in ('Strokes gained by club', 'Fairway misses', 'Strokes gained by strike', 'Shot shape', 'Dispersion', 'Mental game')) and 'Tee club' in txt('#app'), H)
        go('arg'); H = ' '.join(pg.evaluate("[...document.querySelectorAll('#app h3')].map(e => e.textContent)")); check('Around the green keeps every short-game table', all(x in H for x in ('short-sided', 'Proximity around the green', 'Strokes gained by strike', 'Mental game')), H)
        B = pg.evaluate("() => { const T = __SL_TEST; T.act('sub', 'break'); return Object.fromEntries([...document.querySelectorAll('.w-appgir tr.tapr,.w-arg tr.tapr')].map(r => [r.dataset.v, r.cells[r.cells.length - 1].firstChild.textContent])) }")
        bad = []
        for v, x in B.items():
            go(v); t = txt('.drts')
            if x != '–' and x not in t: bad.append((v, x, t))
        check('Breakdown rows open shots with the same strokes gained', len(B) >= 8 and not bad, bad[:3])
        for w in (320, 360, 390, 430, 1200):
            pg.set_viewport_size({'width': w, 'height': 844}); bad = []
            for v in ('ott', 'ott|k:D', 'ott|d:b|n1:0:0', 'app', 'app|d:c', 'app|k:7i', 'app|l:R|n1:1:0', 'arg', 'arg|s:0', 'arg|d:b', 'arg|d:b|n1:1:0'):
                for d in ('d', 'k'):
                    pg.evaluate("([v, d]) => { __SL_TEST.state.drill = {v, y: [], n: 0, f: 'all', dim: d}; __SL_TEST.render() }", [v, d]); pg.wait_for_timeout(30)
                    r = pg.evaluate("[document.documentElement.scrollWidth <= innerWidth + 1, [...document.querySelectorAll('.ly,.drt b,.drr b,.drdm button')].filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline').map(e => e.textContent), (() => { const L = [...document.querySelectorAll('.ly')].map(e => e.getBoundingClientRect()); return L.every((q, i) => q.right <= innerWidth + 1 && (!i || q.left >= L[i - 1].right)) })()]")
                    if not r[0] or r[1] or not r[2]: bad.append((v, d, r))
            check(f'{w}px: every area and layer fits', not bad, bad[:4])
        check('No page errors', not errs, errs); cx.close()
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

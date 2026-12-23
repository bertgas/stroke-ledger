"""Layers in Analysis: Putting → one distance → one hole. The path bar always names where you are and what comes next; nothing is lost.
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
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for th in ('light', 'dark'):
        cx = br.new_context(viewport={'width': 390, 'height': 844}, color_scheme=th); pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8779/'); pg.evaluate(SEED)
        txt = lambda q: pg.inner_text(q).replace('\n', ' '); path = lambda: pg.evaluate("[...document.querySelectorAll('.lay .ly')].map(e => e.className.replace('ly ', '') + ':' + e.textContent.replace('‹ ', ''))"); H2 = lambda: pg.inner_text('.drh h2').split('\n')[0]
        N = pg.evaluate("__SL_TEST.state.rounds.reduce((a, r) => a + r.holes.reduce((b, h) => b + h.putts, 0), 0)")
        check(f'{th} Overview: the Putting row says it has details', 'details' in txt('.brow.tapr'))
        pg.evaluate("document.querySelector('.brow.tapr').scrollIntoView({block: 'center'})"); y0 = pg.evaluate('scrollY'); pg.click('.brow.tapr .lk')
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
        pg.click('.brow.tapr .lk'); check('No-distance putts have their own way in', '4 putts with no distance' in txt('#app')); pg.click('button[data-v="putt|d:?"]'); check('...and list', pg.locator('.drl .drr').count() == 4 and H2() == 'Putts with no distance'); pg.click('.lay .done >> nth=1')
        pg.click('button[data-v="putt|all"]'); check('All putts: every putt counted', f'All {N}' in txt('.drfl'), N); pg.click('button[data-a=scope][data-v=last5]'); check('Changing rounds keeps the layer', H2() == 'All putts')
        for w in (320, 360, 390, 430, 1200):
            pg.set_viewport_size({'width': w, 'height': 844}); bad = []
            for v in ('putt', 'putt|d:b', 'putt|all', 'putt|d:b|r:1:0:1'):
                pg.evaluate("v => { __SL_TEST.state.drill = {v, y: [], n: 0, f: 'all'}; __SL_TEST.render() }", v); pg.wait_for_timeout(60)
                r = pg.evaluate("[document.documentElement.scrollWidth <= innerWidth + 1, [...document.querySelectorAll('.ly,.drt b,.drr b,.drc b')].every(e => e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).display === 'inline'), (() => { const L = [...document.querySelectorAll('.ly')].map(e => e.getBoundingClientRect()); return L.every((q, i) => q.right <= innerWidth + 1 && (!i || q.left >= L[i - 1].right)) })()]")
                if not all(r): bad.append((v, r))
            check(f'{w}px: path bar and all layers fit', not bad, bad)
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.evaluate("__SL_TEST.state.solid = true; __SL_TEST.state.drill = {v: 'putt', y: []}; __SL_TEST.render()"); check('Enough data works on the Putting page', pg.locator('.solidn').count() == 1)
        pg.evaluate("__SL_TEST.state.solid = false; __SL_TEST.act('sub', 'break')"); check('Breakdown: all its sections still there, plus a way in', pg.locator('.w-putt .drgo').count() == 1 and pg.locator('.lay').count() == 0 and pg.locator('.wcell').count() >= 12, pg.locator('.wcell').count())
        pg.click('.w-putt .drgo'); pg.click('button[data-a=drq]'); check('Explorer opens set to putting', pg.locator('button.on[data-a=qc][data-v=putt]').count() == 1 and pg.locator('.lay').count() == 0)
        check('No page errors', not errs, errs); cx.close()
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

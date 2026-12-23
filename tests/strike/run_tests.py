"""Tests for strike quality (Mishit / Solid + mishit type; older Pure ratings count as Solid) and putt miss reasons (speed / read / stroke + detail),
in hole entry and in every place strokes gained can be sliced: shot log, Work on, Explorer (+ saved series), Breakdown, Dashboard.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/strike/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8719', '--bind', '127.0.0.1', '-d', str(REPO)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))

# 3 rounds of par 4s with full data: odd holes mishit fat approaches + 3-putts missed for speed (too hard) and read (over),
# even holes pured approaches, solid drives everywhere, chips on missed greens rated.
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = o => Object.assign(T.newHole(4), {done: true, fw: 'H', lie: 'F', pen: 0, tc: 'D', dl: 150, ap: 'd', sT: 'S'}, o);
  const R = (id, date) => ({id, date, course: 'C', nHoles: 18, rating: 72, slope: 113, yds: Array(18).fill(400), cur: 18, finished: true,
    holes: Array.from({length: 18}, (_, i) => i % 2
      ? mk({sA: 'M', mA: 'fat', gir: 'Y', score: 5, putts: 3, pd: ['g', 'd', 'a'], pk: ['S', 'M', 'S'], pr: [{sp: 'H', rd: 'O'}, {sk: ''}]})
      : (i % 4 === 0
        ? mk({sA: 'P', gir: 'Y', score: 4, putts: 2, pd: ['d', 'a'], pk: ['P', 'S'], pr: [{rd: 'U'}]})
        : mk({sA: 'S', gir: 'L', gd: 'b', gl: 'R', gc: 1, sG: 'M', mG: 'chunk', score: 5, putts: 2, pd: ['c', 'a'], pm: ['S']})))});
  s.rounds = [R('a', '2026-11-01'), R('b', '2026-11-08'), R('c', '2026-11-15')];
  s.activeId = null; s.viewId = 'c'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'break'; s.q = null; s.qser = []; T.render(); }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto('http://127.0.0.1:8719/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0]")

    # ---------- Hole entry ----------
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state;
        s.rounds = [{id: 'e', date: '2026-12-04', course: 'E', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
        s.activeId = 'e'; T.act('nav', 'play'); }""")
    check('Strike starts blank everywhere', pg.locator('button[data-a=stk].on').count() == 0)
    pg.click('button[data-a=fw][data-v=H]')
    pg.click('button[data-a=stk][data-v="T:M"]')
    check('Tee: Mishit opens the mishit types', pg.locator('button[data-a=mty][data-v="T:heel"]').count() == 1 and pg.locator('button[data-a=mty]').count() == 4)
    pg.click('button[data-a=mty][data-v="T:heel"]')
    check('Tee: mishit type saved', H().get('sT') == 'M' and H().get('mT') == 'heel', H())
    pg.click('button[data-a=stk][data-v="T:S"]')
    check('Tee: switching to Solid clears the mishit type and hides the row', H().get('sT') == 'S' and H().get('mT') is None and pg.locator('button[data-a=mty]').count() == 0)
    pg.click('button[data-a=ap][data-v=c]'); pg.click('button[data-a=stk][data-v="A:M"]'); pg.click('button[data-a=mty][data-v="A:fat"]')
    check('Approach: strike and type saved', H().get('sA') == 'M' and H().get('mA') == 'fat')
    pg.click('button[data-a=stk][data-v="A:M"]')
    check('Tapping the selected strike again clears it (back to not rated)', H().get('sA') is None and H().get('mA') is None)
    pg.click('button[data-a=gir][data-v=L]')
    check('Around the green: strike row shown on a missed green', pg.locator('button[data-a=stk][data-v="G:S"]').count() == 1)
    check('Strike offers Mishit and Solid only (no Pure)', pg.locator('button[data-a=stk][data-v$=":P"]').count() == 0 and pg.locator('button[data-a=stk][data-v="G:M"]').count() == 1)
    pg.click('button[data-a=stk][data-v="G:S"]')
    check('Around the green: strike saved', H().get('sG') == 'S')
    pg.click('button[data-a=putts][data-v="2"]') if pg.locator('button[data-a=putts][data-v="2"]').count() else None
    pg.evaluate("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; h.score = 6; T.act('putts', '3') }")
    check('Putts: a strike row on every putt', pg.locator('button[data-a=pk][data-v="0:M"]').count() == 1 and pg.locator('button[data-a=pk][data-v="2:S"]').count() == 1 and pg.locator('button[data-a=pk][data-v="0:P"]').count() == 0)
    check('Putts: miss reason on missed putts only', pg.locator('button[data-a=pwc][data-v="0:sp"]').count() == 1 and pg.locator('button[data-a=pwc][data-v="1:sp"]').count() == 1
          and pg.locator('button[data-a=pwc][data-v="2:sp"]').count() == 0)
    check('Putts: old short/long/left/right row is gone', pg.locator('button[data-a=pm]').count() == 0)
    pg.click('button[data-a=pwc][data-v="0:sp"]')
    check('Speed opens its detail row', pg.locator('button[data-a=pwd][data-v="0:sp:H"]').count() == 1 and pg.locator('button[data-a=pwd][data-v="0:rd:O"]').count() == 0)
    pg.click('button[data-a=pwd][data-v="0:sp:H"]'); pg.click('button[data-a=pwc][data-v="0:rd"]'); pg.click('button[data-a=pwd][data-v="0:rd:U"]'); pg.click('button[data-a=pwc][data-v="0:sk"]')
    check('Several causes at once, each with or without detail', H()['pr'][0] == {'sp': 'H', 'rd': 'U', 'sk': ''}, H().get('pr'))
    pg.click('button[data-a=pwc][data-v="0:rd"]')
    check('Tapping a cause again removes it and its detail', H()['pr'][0] == {'sp': 'H', 'sk': ''}, H().get('pr'))
    pg.click('button[data-a=pk][data-v="1:M"]')
    check('Putt strike saved per putt', H()['pk'][1] == 'M', H().get('pk'))
    pg.evaluate("() => window.__SL_TEST.act('putts', '1')")
    check('Fewer putts trims reasons and strikes', H().get('pr') == [] and len(H().get('pk')) == 1, (H().get('pr'), H().get('pk')))
    # Older entries: short/long show as speed
    pg.evaluate("() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; h.score = 6; T.act('putts', '2'); h.pm = ['S']; h.pr = []; T.render() }")
    check('Older "short" entry shows as Speed · too soft', pg.locator('button[data-a=pwc][data-v="0:sp"].on').count() == 1 and pg.locator('button[data-a=pwd][data-v="0:sp:S"].on').count() == 1)
    pg.click('button[data-a=pwc][data-v="0:rd"]')
    check('Editing an older entry converts it (keeps speed, adds read)', H()['pr'][0] == {'sp': 'S', 'rd': ''} and H()['pm'][0] is None, (H().get('pr'), H().get('pm')))

    # ---------- Shot log ----------
    pg.evaluate(SETUP)
    r = pg.evaluate("""() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'), sh = c.sh;
        const n = (f) => sh.filter(f).length;
        return {appM: n(x => x.c === 'app' && x.st === 'M' && x.mt === 'fat'), appS: n(x => x.c === 'app' && x.st === 'S'), appP: n(x => x.c === 'app' && x.st === 'P'), ottS: n(x => x.c === 'ott' && x.st === 'S'),
          argM: n(x => x.c === 'arg' && x.st === 'M' && x.mt === 'chunk'), pM: n(x => x.c === 'putt' && x.st === 'M'),
          hard: n(x => x.c === 'putt' && (x.why || []).includes('sp:H')), sp: n(x => x.c === 'putt' && (x.why || []).includes('sp')),
          legacy: n(x => x.c === 'putt' && (x.why || []).includes('sp:S')), holed: n(x => x.c === 'putt' && !x.miss && x.why !== null)} }""")
    check('Older Pure ratings count as Solid (none left as Pure)', r['appS'] == 27 and r['appP'] == 0, r)
    check('Shot log carries strike and mishit type for every category', r['appM'] == 27 and r['ottS'] == 54 and r['argM'] == 12 and r['pM'] == 27, r)
    check('Shot log carries putt reasons as cause and cause:detail tags', r['hard'] == 27 and r['sp'] == 39 and r['legacy'] == 12, r)
    check('Holed putts carry no reason', r['holed'] == 0, r)

    # ---------- Breakdown ----------
    body = pg.inner_text('body')
    check('Breakdown: Strokes gained by strike, with every category', 'Strokes gained by strike' in body and 'Approach · mishit' in body and 'Putting · mishit' in body and 'Around the green · mishit' in body)
    check('Breakdown: Mishit types table', 'Mishit types' in body and 'Fat' in body and 'Chunk' in body)
    check('Breakdown: Putting misses: why, with distance split', 'Putting misses: why' in body and 'Too hard' in body and 'Over-read' in body and '16+ ft' in body)
    exp = pg.evaluate("""() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'), a = c.sh.filter(x => x.c === 'app' && x.st === 'M' && x.sg != null).map(x => x.sg);
        return a.reduce((p, x) => p + x, 0) / a.length }""")
    row = pg.evaluate("""() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent === 'Strokes gained by strike'), t = h.nextElementSibling.querySelector('table');
        const trs = [...t.querySelectorAll('tbody tr')]; const i = trs.findIndex(tr => tr.textContent.startsWith('Approach')); return [...trs[i + 1].children].map(td => td.textContent) }""")
    check('Approach Mishit SG/shot = mean of mishit approaches', row[0] == 'Mishit' and abs(float(row[2].split('±')[0].replace('−', '-')) - exp) < 0.006, (row, exp))

    # ---------- Work on ----------
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'work'; T.render() }")
    body = pg.inner_text('body')
    check('Work on renders with the new slices available', 'Work on' in body)

    # ---------- Explorer ----------
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'expl'; T.state.q = {c: 'app', d: '*', l: '*', s: 'all'}; T.render() }")
    check('Explorer: strike filter on approaches', pg.locator('button[data-a=qst][data-v=M]').count() == 1 and pg.locator('button[data-a=qw]').count() == 0)
    pg.click('button[data-a=qst][data-v=M]')
    body = pg.inner_text('body')
    check('Explorer: Mishit filter = 27 approaches', '27 shots logged' in body and 'mishit' in body, body[body.find('shots logged') - 20: body.find('shots logged') + 20])
    pg.click('button[data-a=qadd]')
    pg.click('button[data-a=qc][data-v=putt]')
    check('Switching category resets strike and reason filters', pg.evaluate("window.__SL_TEST.state.q.st") == '*')
    check('Explorer: putting has the miss-reason filter', pg.locator('button[data-a=qw][data-v="sp:H"]').count() == 1)
    pg.click('button[data-a=qw][data-v="sp:H"]')
    check('Explorer: Speed · too hard = 27 putts', '27 putts logged' in pg.inner_text('body'))
    pg.click('button[data-a=qadd]')
    ser = pg.evaluate("window.__SL_TEST.state.qser")
    check('Saved trend series keep strike and reason', any(f['c'] == 'app' and f.get('st') == 'M' for f in ser) and any(f['c'] == 'putt' and f.get('w') == 'sp:H' for f in ser), ser)
    pg.click('button[data-a=qw][data-v="*"]'); pg.click('button[data-a=qst][data-v=N]')
    check('Explorer: "Not rated" strike filter = 24 unrated putts', '24 putts logged' in pg.inner_text('body'))

    # ---------- Work on slices (computed) ----------
    sl = pg.evaluate("() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'); return T.workSlices(c).map(x => x.label) }")
    check('Work on: slices by strike, mishit type and miss reason', all(x in sl for x in ['Approach · Mishit', 'Approach · Fat', 'Around the green · Chunk', 'Putting · Mishit', 'Putting · Speed · too hard', 'Putting · Read (any)']), [x for x in sl if 'Putting' in x or 'Approach · M' in x])

    # ---------- Dashboard ----------
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'dash'; T.state.dash = [{id: 'x.mis', w: 'h'}, {id: 'strike', w: 'f'}, {id: 'puttwhy', w: 'f'}]; T.render() }")
    d = pg.inner_text('.dgrid')
    check('Dashboard: mishit rate tile, strike and putt-reason sections', 'Mishit rate' in d and 'Strokes gained by strike' in d and 'Putting misses: why' in d, d[:200])
    rate = pg.evaluate("document.querySelector('.dtv').textContent")
    check('Mishit rate = mishits / rated shots', rate == f"{round((27+12+27)/(54+54+12+(27*3+15*2)) * 100)}%", rate)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

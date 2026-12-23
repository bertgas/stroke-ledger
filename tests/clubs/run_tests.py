"""Tests for strokes gained by club: the by-club table, the tee club table's SG column, and the Explorer club filter for approaches.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/clubs/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8717', '--bind', '127.0.0.1', '-d', str(REPO)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))

# 18 holes: par 4s alternate Driver / 3W off the tee and 7i / 8i in; par 3s with a 6i; every hole has the data strokes gained needs.
SETUP = """(withClubs) => { const T = window.__SL_TEST, s = T.state;
  const mk = o => Object.assign(T.newHole(o.par || 4), {done: true, putts: 2, pd: ['d', 'a'], fw: 'H', lie: 'F', pen: 0, gir: 'Y'}, o);
  const R = (id, date, off) => ({id, date, course: 'C', nHoles: 18, rating: 72, slope: 113,
    yds: Array.from({length: 18}, (_, i) => i % 3 === 2 ? 170 : 400),
    holes: Array.from({length: 18}, (_, i) => { const p3 = i % 3 === 2, bad = (i + off) % 4 === 0;
      return p3 ? mk({par: 3, ap: 'd', lie: 'T', fw: null, ac: withClubs ? '6i' : null, score: bad ? 4 : 3, putts: bad ? 3 : 2, pd: bad ? ['g', 'c', 'a'] : ['d', 'a']})
        : mk({par: 4, tc: withClubs ? (i % 2 ? 'D' : '3W') : 'D', dl: i % 2 ? 140 : 165, ap: i % 2 ? 'c' : 'd', ac: withClubs ? (i % 2 ? '8i' : '7i') : null,
              score: bad ? 5 : 4, putts: bad ? 3 : 2, pd: bad ? ['f', 'c', 'a'] : ['d', 'a']}) }), cur: 18, finished: true});
  s.rounds = [R('a', '2026-11-01', 0), R('b', '2026-11-08', 1), R('c', '2026-11-15', 2)];
  s.activeId = null; s.viewId = 'c'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'break'; s.q = null; T.render(); }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto('http://127.0.0.1:8717/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.evaluate(SETUP, True)

    r = pg.evaluate("""() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'), g = T.clubSg(c);
        const sum = a => a.reduce((x, y) => x + y, 0), all = Object.values(g).reduce((t, q) => t + sum(q.t) + sum(q.a), 0) * c.k;
        return {keys: Object.keys(g).sort(), D: g.D.t.length, W3: g['3W'].t.length, i7: g['7i'].a.length, i6: g['6i'].a.length,
          all, comp: c.sg.ott + c.sg.app + c.sg.appArg, other: c.sg.other} }""")
    check('Clubs grouped from the shot log: tee clubs and approach clubs', r['keys'] == ['3W', '6i', '7i', '8i', 'D'] and r['D'] == 18 and r['W3'] == 18 and r['i7'] == 18 and r['i6'] == 18, r)
    check('Reconciles: all clubs per 18 = off the tee + approach when every shot has a club', abs(r['all'] - r['comp']) < 1e-9 and abs(r['other']) < 1e-9, r)

    body = pg.inner_text('body')
    check('Breakdown shows "Strokes gained by club"', 'Strokes gained by club' in body and 'All clubs' in body)
    rows = pg.evaluate("""() => { const h = [...document.querySelectorAll('h3')].find(e => e.textContent.startsWith('Strokes gained by club'));
        const t = h.nextElementSibling.querySelector('table'); return [...t.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(td => td.textContent)) }""")
    names = [x[0] for x in rows]
    check('Table rows follow bag order', names == ['Driver', '3W', '6i', '7i', '8i'], names)
    check('Driver row: tee shots counted, no approaches', rows[0][1].startswith('18') and rows[0][3] == '0' and rows[0][4] == '–', rows[0])
    check('7i row: approaches counted, no tee shots', rows[3][1] == '0' and rows[3][3].startswith('18'), rows[3])
    exp = pg.evaluate("""() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'), a = T.clubSg(c).D.t; return a.reduce((x, y) => x + y, 0) / a.length }""")
    shown = rows[0][2].split('±')[0].replace('−', '-')
    check('Driver SG/shot shown = mean of its tee shots', abs(float(shown) - exp) < 0.006, (shown, exp))

    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'over'; T.render() }")
    hdr = pg.evaluate("""() => { const t = [...document.querySelectorAll('table')].find(t => t.textContent.includes('Tee club')); return t ? [...t.querySelectorAll('th')].map(x => x.textContent) : null }""")
    check('Tee club table has an SG/shot column', hdr and hdr[-1] == 'SG/shot', hdr)

    # Explorer: club filter for approaches
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'expl'; T.state.q = {c: 'app', d: '*', l: '*', s: 'all'}; T.render() }")
    chips = pg.evaluate("[...document.querySelectorAll('button[data-a=qk]')].map(b => b.dataset.v)")
    check('Explorer approach: club chips offered (approach clubs plus any in the data)', chips[0] == '*' and '7i' in chips and '6i' in chips and 'D' not in chips, chips)
    allN = pg.evaluate("() => window.__SL_TEST.state.q && document.body.innerText")
    pg.click('button[data-a=qk][data-v="7i"]')
    q = pg.evaluate("window.__SL_TEST.state.q")
    body = pg.inner_text('body')
    check('Explorer approach: picking 7i filters to 7i', q['k'] == '7i' and '7i' in body, q)
    cnt = pg.evaluate("""() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'); return c.sh.filter(x => x.c === 'app' && x.ac === '7i').length }""")
    check('Explorer approach: 7i filter count matches the shot log', str(cnt) in body, cnt)
    pg.click('button[data-a=qadd]') if pg.locator('button[data-a=qadd]').count() else None
    ser = pg.evaluate("window.__SL_TEST.state.qser || []")
    check('Saved trend series keeps the approach club', any(f.get('c') == 'app' and f.get('k') == '7i' for f in ser), ser)
    pg.click('button[data-a=qc][data-v=ott]')
    check('Switching category resets the club filter', pg.evaluate("window.__SL_TEST.state.q.k") == '*')
    tchips = pg.evaluate("[...document.querySelectorAll('button[data-a=qk]')].map(b => b.dataset.v)")
    check('Explorer driving: tee clubs offered', 'D' in tchips and '3W' in tchips, tchips)
    pg.click('button[data-a=qc][data-v=putt]')
    check('Putting has no club filter', pg.locator('button[data-a=qk]').count() == 0)

    # Dashboard catalogue
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'dash'; T.state.dash = [{id: 'clubsg', w: 'f'}]; T.render() }")
    check('Dashboard can show Strokes gained by club', 'Strokes gained by club' in pg.inner_text('.dgrid'))

    # No clubs logged
    pg.evaluate(SETUP, False)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.rounds.forEach(r => r.holes.forEach(h => { h.tc = null })); T.render() }")
    check('No clubs logged: explains how to get the table', 'Pick the tee club' in pg.inner_text('body'))
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

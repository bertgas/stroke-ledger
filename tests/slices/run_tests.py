"""Shot shape and dispersion as Work on dimensions, Explorer filters (+ saved chart series) and Practice tracking.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/slices/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8735', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
# Per round (18 par 4s, driver): holes 0-8 executed draws finishing within 5; 9-13 double-cross slices 20 yds right (score 6);
# 14-17 started right, drew, 10 yds right (score 5). Approaches: all executed fades, y = -20 short on i%3==0 else 0.
SETUP = """() => { const T = window.__SL_TEST, s = T.state;
  const mk = (i) => Object.assign(T.newHole(4), {done: true, fw: i < 9 ? 'H' : 'R', lie: i < 9 ? 'F' : 'R', pen: 0, dl: 150, ap: 'd', gir: 'Y', putts: 2, pd: ['d', 'a'],
    score: i < 9 ? 4 : i < 14 ? 6 : 5, tc: 'D', ac: '7i', iT: 'dr', lT: i < 14 ? 'O' : 'R', cT: i < 9 ? 'dr' : i < 14 ? 'sl' : 'dr',
    xT: i < 9 ? 3 : i < 14 ? 20 : 10, yT: 0, iA: 'fd', lA: 'O', cA: 'fd', xA: 0, yA: i % 3 === 0 ? -20 : 0});
  const R = (id, date) => ({id, date, course: 'C', nHoles: 18, rating: 72, slope: 113, yds: Array(18).fill(400), cur: 18, finished: true,
    holes: Array.from({length: 18}, (_, i) => mk(i))});
  s.rounds = [R('a', '2026-11-01'), R('b', '2026-11-08'), R('c', '2026-11-15')];
  s.activeId = null; s.viewId = 'c'; s.view = 'summary'; s.scope = 'all'; s.tier = 'tour'; s.sub = 'work'; s.q = null; s.qser = []; s.focus = []; T.render(); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8735/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js: pg.evaluate(js)
    T(SETUP)
    # ---------- Work on ----------
    sl = T("() => { const T = window.__SL_TEST; const c = T.calc(T.state.rounds, 'tour'); return T.workSlices(c).filter(x => ['sx','si','bx','by'].includes(x.f)).map(x => [x.label, x.n]) }")
    d = dict(sl)
    check('Work on: shape execution rows (drives)', d.get('Driving · Executed') == 27 and d.get('Driving · Shape miss') == 15 and d.get('Driving · Start-line miss') == 12 and d.get('Driving · Double-cross') == 15, sl)
    check('Work on: intended shape rows', d.get('Driving · Intended draw') == 54 and d.get('Approach · Intended fade') == 54, sl)
    check('Work on: dispersion buckets', d.get('Driving · On line (±5 yds)') == 27 and d.get('Driving · Right distance (±5 yds)') is None and d.get('Driving · 15+ yds right') == 15 and d.get('Driving · 6–15 yds right') == 12
          and d.get('Approach · 15+ yds short') == 18 and d.get('Approach · Right distance (±5 yds)') == 36 and d.get('Approach · On line (±5 yds)') == 54, sl)
    top = T("() => { const T = window.__SL_TEST; const c = T.calc(T.state.rounds, 'tour'); return T.workSlices(c).filter(x => x.f === 'sx' && x.cat === 'ott').map(x => [x.label, +x.per.toFixed(3)]) }")
    dd = dict(top)
    check('Double-crosses cost more per shot than executed drives', dd['Driving · Double-cross'] < dd['Driving · Executed'], top)
    pg.click('details[data-wo=ott] summary')
    body = pg.inner_text('body')
    wo = pg.inner_text('details[data-wo=ott]')
    check('Work on stops at situation level: no shape, dispersion, strike or club tables', not any(x in wo for x in ['Shot shape', 'Left / right of aim', 'Double-cross', 'Strike', 'Tee club', 'Drive distance']) and all(x in wo for x in ['Hole length', 'Tee result', 'Par']), wo[:300])
    # Practice tracking on a multi-key slice
    v = T("() => { const T = window.__SL_TEST; const c = T.calc(T.state.rounds, 'tour'); return T.fm(c, 'w:ott:sx:X') }")
    check('Practice tracking reads the double-cross slice', v and v['n'] == 15, v)
    # ---------- Explorer ----------
    T("() => { const T = window.__SL_TEST; T.state.sub = 'expl'; T.act('qc', 'ott'); T.act('qs', 'all'); T.render() }")
    check('Explorer: shape and dispersion chips for driving', pg.locator('button[data-a=qxsx]').count() == 7 and pg.locator('button[data-a=qxbx]').count() == 7 and pg.locator('button[data-a=qxby]').count() == 0)
    pg.click('button[data-a=qxsx][data-v=X]')
    body = pg.inner_text('.qr')
    check('Filter double-cross: 15 tee shots', '15 tee shots logged' in body and 'double-cross' in body, body[:300])
    pg.click('button[data-a=qxbx][data-v=R2]')
    check('Combine with 15+ yds right: still 15', '15 tee shots logged' in pg.inner_text('.qr'))
    pg.click('button[data-a=qxbx][data-v=C]')
    check('Double-cross within 5 yds: none', '0 tee shots logged' in pg.inner_text('.qr'))
    pg.click('button[data-a=qxbx][data-v="*"]'); pg.click('button[data-a=qxsx][data-v="*"]')
    T("() => { const T = window.__SL_TEST; T.state.q.by = 'S2'; T.render() }")
    check('A leftover short/long filter does not hide drives', '54 tee shots logged' in pg.inner_text('.qr'), pg.inner_text('.qr')[:200])
    pg.click('button[data-a=qxsx][data-v=X]')
    pg.click('button[data-a=qadd]')
    ser = T("window.__SL_TEST.state.qser")
    check('Add to chart keeps the shape filter', len(ser) == 1 and ser[0].get('sx') == 'X', ser)
    check('Chart label names it', 'Double-cross' in T("window.__SL_TEST.qLabel(window.__SL_TEST.state.qser[0])"))
    check('Saved series matches the same shots', T("() => { const T = window.__SL_TEST; const c = T.calc(T.state.rounds, 'tour'); return c.sh.filter(x => T.qMatch(x, T.state.qser[0])).length }") == 15)
    T("() => { const T = window.__SL_TEST; T.act('qc', 'putt'); T.render() }")
    check('Putting: no shape or dispersion chips, filter reset', pg.locator('button[data-a=qxsx]').count() == 0 and T("window.__SL_TEST.state.q.sx") == '*')
    T("() => { const T = window.__SL_TEST; T.act('qc', 'app'); T.render() }"); pg.click('button[data-a=qxby][data-v=S2]')
    check('Approach 15+ yds short: 18', '18 shots logged' in pg.inner_text('.qr'), pg.inner_text('.qr')[:200])
    # Older saved series (no new keys) still match
    check('Older saved series still match', T("() => { const T = window.__SL_TEST; const c = T.calc(T.state.rounds, 'tour'); return c.sh.filter(x => T.qMatch(x, {c: 'ott', d: '*', l: '*', p: '*', b: 'hole', k: '*', st: '*'})).length }") == 54)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

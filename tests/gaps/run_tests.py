"""Tests for the Dec 2026 gap fixes: net double bogey and 9-hole handicap differentials, penalty attribution, par 4 recovery shots,
standard errors, scoring patterns, approach club, short-sided and round conditions.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/gaps/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8712', '--bind', '127.0.0.1', '-d', str(REPO)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))

H = """(o) => Object.assign(window.__SL_TEST.newHole(o.par || 4), {done: true, putts: 2, pd: ['c', 'a'], fw: 'H', lie: 'F', pen: 0, gir: 'Y', ap: 'c'}, o)"""
RND = """(holes, extra) => Object.assign({id: 'r' + Math.random().toString(36).slice(2), date: '2026-12-01', course: 'Test', nHoles: holes.length,
    rating: 72, slope: 113, yds: holes.map(h => h.par === 5 ? 540 : h.par === 4 ? 400 : 170), holes, cur: 0, finished: true}, extra || {})"""
SUM = "g => g.ott + g.app + g.appArg + g.arg + g.putt + g.pen + g.other + g.crs + g.lay"

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto('http://127.0.0.1:8712/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js, *a: pg.evaluate(f'(a) => {{ const T = window.__SL_TEST, mk = {H}, R = {RND}, SUM = {SUM}; return ({js})(a) }}', list(a))

    # ---------- 1. Handicap: net double bogey and 9-hole rounds ----------
    st = T("() => T.holeStrokes({holes: Array(18).fill(0), si: [...Array(18).keys()].map(i => i + 1)}, 20)")
    check('holeStrokes: CH 20 = 2 strokes on SI 1-2, 1 elsewhere', st[0] == 2 and st[1] == 2 and st[2] == 1 and sum(st) == 20, st)
    st = T("() => T.holeStrokes({holes: Array(18).fill(0), si: [...Array(18).keys()].map(i => i + 1)}, -2)")
    check('holeStrokes: plus 2 gives back on SI 17 and 18 only', st[16] == -1 and st[17] == -1 and sum(st) == -2, st)
    st = T("() => T.holeStrokes({holes: Array(9).fill(0), si: [1, 3, 5, 7, 9, 11, 13, 15, 17]}, 5)")
    check('holeStrokes: 9-hole round ranks odd stroke indexes 1-9', st == [1, 1, 1, 1, 1, 0, 0, 0, 0], st)

    # 18 holes, all par 4, SI 1..18 in order, HI 0 -> CH 0 (rating 72, par 72): cap = 6 everywhere. Hole 1 scored 9 -> capped to 6.
    d = T("""() => { const hs = Array.from({length: 18}, (_, i) => mk({score: i === 0 ? 9 : 4}));
        return T.whsDetail(R(hs, {si: [...Array(18).keys()].map(i => i + 1)}), 0) }""")
    check('NDB: a 9 on a par 4 counts as 6 at scratch (AGS 74, gross 77)', d['ags'] == 74 and d['gross'] == 77 and d['capped'] == 1, d)
    check('NDB: differential uses AGS (2.0, not 5.0)', abs(d['d'] - 2.0) < 1e-9, d)
    d = T("""() => { const hs = Array.from({length: 18}, (_, i) => mk({score: i === 0 ? 9 : 4}));
        return T.whsDetail(R(hs, {si: [...Array(18).keys()].map(i => i + 1)}), 18) }""")
    check('NDB: index 18 gets a stroke on every hole, so 9 caps at 7', d['ags'] == 75, d)
    d = T("""() => { const hs = Array.from({length: 18}, (_, i) => mk({score: i === 0 ? 11 : 4}));
        return T.whsDetail(R(hs), null) }""")
    check('Before an index: par + 5 cap (11 on a par 4 -> 9)', d['ags'] == 77 and d['gross'] == 79 and d['pre'], d)
    d = T("""() => { const hs = Array.from({length: 18}, (_, i) => mk({score: i === 0 ? 9 : 4}));
        return T.whsDetail(R(hs), 10) }""")
    check('No stroke index: cap uses the most strokes any hole could get (never over-caps)', d['ags'] == 75 and d['noSi'], d)
    d = T("""() => { const hs = Array.from({length: 9}, () => mk({score: 5}));
        return T.whsDetail(R(hs, {si: [1, 3, 5, 7, 9, 11, 13, 15, 17]}), 14) }""")
    # 9-hole: CH = round(7.0 + (36 - 36)) = 7 -> no caps hit; AGS 45; diff9 = 45 - 36 = 9.0; + 0.52*14 + 1.2 = 8.48 -> 17.5
    check('9-hole: 9-hole differential + expected 9-hole differential (HI 14 -> +8.48)', abs(d['d'] - 17.5) < 1e-9 and d['nine'], d)
    d = T("() => T.whsDetail(R(Array.from({length: 9}, () => mk({score: 5}))), null)")
    check('9-hole: no index yet -> not counted', d['d'] is None, d)
    n = T("""() => { const s = T.state; s.whsIndex = null;
        s.rounds = [0, 1, 2, 3].map(k => R(Array.from({length: 18}, () => mk({score: 5})), {id: 'w' + k, date: '2026-11-0' + (k + 1)}));
        s.rounds.push(R(Array.from({length: 9}, () => mk({score: 5})), {id: 'w9', date: '2026-11-09'}));
        return T.whsHistory().map(x => [x.r.id, x.nine, x.d]) }""")
    check('History: 9-hole round counts once 3 18-hole differentials exist', len(n) == 5 and n[-1][1] is True, n)

    # ---------- 2. Penalties: charged to the shot, no allowance ----------
    c = T("() => { const g = T.calc([R([mk({par: 4, score: 4})])], '15').sg; return {pen: g.pen, ok: Math.abs(SUM(g) - g.tot) < 1e-9} }")
    check('Clean hole: Penalties row is 0 (no benchmark allowance credited)', abs(c['pen']) < 1e-12 and c['ok'], c)
    c = T("""() => { const B = T.bench('tour'), h = mk({par: 4, score: 5, pen: 1, ps: 'T', dl: 150, ap: 'd'});
        const r = T.calc([R([h])], 'tour'), g = r.sg, k = r.k;
        const expOtt = T.eTee(B, 4, 400) - 1 - 1 - T.eApp(B, 'F', 150);
        return {split: r.split, pen: g.pen, ott: g.ott / k, expOtt, ok: Math.abs(SUM(g) - g.tot) < 1e-9, penA: r.penA} }""")
    check('Tee penalty: hole is split (was dropped to Unallocated)', c['split'] == 1 and c['penA'] == 1, c)
    check('Tee penalty: off the tee = E(tee) - 1 - penalty - E(approach spot)', abs(c['ott'] - c['expOtt']) < 1e-9 and abs(c['pen']) < 1e-12, c)
    check('Tee penalty: components still sum to total', c['ok'], c)
    c = T("""() => { const a = T.calc([R([mk({par: 4, score: 5, pen: 1, ps: 'A', dl: 150, ap: 'd'})])], 'tour'),
        b = T.calc([R([mk({par: 4, score: 4, dl: 150, ap: 'd'})])], 'tour');
        return {d: (a.sg.app - b.sg.app) / a.k, ott: a.sg.ott - b.sg.ott, pen: a.sg.pen} }""")
    check('Approach penalty: exactly 1 stroke lands in approach, none elsewhere', abs(c['d'] + 1) < 1e-9 and abs(c['ott']) < 1e-9 and abs(c['pen']) < 1e-12, c)
    c = T("""() => { const r = T.calc([R([mk({par: 4, score: 5, pen: 1, dl: 150, ap: 'd'})])], 'tour');
        return {split: r.split, pen: r.sg.pen / r.k, other: r.sg.other, ok: Math.abs(SUM(r.sg) - r.sg.tot) < 1e-9} }""")
    check('Penalty with no shot named: stays in Penalties row as -1, hole unsplit', c['split'] == 0 and abs(c['pen'] + 1) < 1e-9 and c['ok'], c)
    c = T("""() => { const r = T.calc([R([mk({par: 5, score: 6, pen: 1, ps: 'T', an: 3, ap: 'b'})])], 'tour');
        return {split: r.split, ok: Math.abs(SUM(r.sg) - r.sg.tot) < 1e-9, other: r.sg.other} }""")
    check('Par 5 tee penalty: split, tee-to-approach counted off the tee, sums hold', c['split'] == 1 and c['ok'] and abs(c['other']) < 1e-12, c)

    # ---------- 3. Par 4 recovery ----------
    check('apShot: par 4 set to 3rd shot', T("() => T.apShot(mk({par: 4, an: 3}))") == 3)
    b = T("() => T.puttsBounds(mk({par: 4, an: 3, gir: 'L', gct: 1, gc: 1, score: 5}))")
    check('puttsBounds: punch-out, approach 3rd, 1 chip, bogey -> at most 1 putt', b['hi'] == 1, b)
    g = T("() => { const h = mk({par: 4, an: 3, gir: 'L', score: 5, putts: 1, pd: ['a']}); T.autoGc(h); return h.gc }")
    check('autoGc: punch-out, approach 3rd, bogey with 1 putt = 1 chip (was 2, charged to short game)', g == 1, g)
    c = T("""() => { const B = T.bench('tour'), h = mk({par: 4, an: 3, fw: 'R', lie: 'F', dl: 170, ap: 'c', score: 5});
        const r = T.calc([R([h])], 'tour'); return {lay: r.sg.lay / r.k, exp: T.eApp(B, 'R', 170) - 1 - (B.eac + T.lieAdd(B, 'F', 'c')), recN: r.recN,
        ok: Math.abs(SUM(r.sg) - r.sg.tot) < 1e-9} }""")
    check('Recovery with yards left: E(drive spot, rough) - 1 - E(approach spot)', abs(c['lay'] - c['exp']) < 1e-9 and c['recN'] == 1 and c['ok'], c)
    c = T("""() => { const B = T.bench('tour'), h = mk({par: 4, an: 3, fw: 'R', lie: 'F', ap: 'c', score: 5});
        const r = T.calc([R([h])], 'tour'); return {ott: r.sg.ott / r.k, exp: T.eTee(B, 4, 400) - 2 - (B.eac + T.lieAdd(B, 'F', 'c')), lay: r.sg.lay} }""")
    check('Recovery without yards left: counted with the tee shot', abs(c['ott'] - c['exp']) < 1e-9 and abs(c['lay']) < 1e-12, c)

    # ---------- 4. Standard errors and patterns ----------
    c = T("""() => { const hs = Array.from({length: 18}, (_, i) => mk({par: 4, score: 4 + (i % 3 === 0 ? 1 : 0), dl: 150, ap: 'd'}));
        const r = T.calc([R(hs)], 'tour'); return {ci: r.ci, n: r.n} }""")
    check('Range: finite and positive for total and off the tee', c['ci']['tot'] > 0 and c['ci']['ott'] >= 0, c)
    ses = T("() => { const r = T.calc([R(Array.from({length: 18}, () => mk({par: 4, score: 4})))], 'tour'); return r.ci.tot }")
    check('Range: identical holes -> 0', abs(ses) < 1e-9, ses)
    # t multiplier replaces a flat 2 (reference values from Student-t tables)
    tqs = T("() => [4, 9, 11, 20, 30, 100].map(d => T.tq(d))")
    check('t multiplier matches tables', all(abs(a - b) < 0.003 for a, b in zip(tqs, [2.776, 2.262, 2.201, 2.086, 2.042, 1.984])), tqs)
    # One round: per-hole SE x t(n-1). 5 shots: 2.776 x SD / sqrt(5)
    v = T("() => [T.ciMean([1, 2, 3, 4, 5]), 2.776 * Math.sqrt(2.5) / Math.sqrt(5)]")
    check('Per-shot range = t x SE', abs(v[0] - v[1]) < 1e-3, v)
    # A day effect (good and bad rounds) widens the clustered range well beyond the per-hole one
    v = T("""() => { const v = [], g = []; for (let r = 0; r < 10; r++) for (let i = 0; i < 18; i++) { v.push((r % 2 ? 0.3 : -0.3) + ((i * 7 + r * 3) % 5 - 2) * 0.4); g.push('r' + r) }
        return [T.ciMean(v), T.ciMean(v, g)] }""")
    check('Clustered by round: wider when rounds differ', v[1] > 2 * v[0], v)
    # With no day effect, clustering from 8 rounds does not inflate it much
    v = T("""() => { const v = [], g = []; for (let r = 0; r < 12; r++) for (let i = 0; i < 18; i++) { v.push(((i * 7 + r * 5) % 9 - 4) * 0.2); g.push('r' + r) }
        return [T.ciMean(v), T.ciMean(v, g)] }""")
    check('Clustered by round: close to per-hole with no day effect', v[1] < 1.6 * v[0], v)
    # Gap range uses per-hole differences: gap of a component with itself is 0
    v = T("() => { const r = T.calc([R(Array.from({length: 18}, (_, i) => mk({par: 4, score: 4 + (i % 3 === 0 ? 1 : 0), dl: 150, ap: 'd'})))], 'tour'); return [r.ciGap('ott', 'ott'), r.ciGap('ott', 'app') > 0] }")
    check('Gap range: self-gap is 0, real gap positive', abs(v[0]) < 1e-12 and v[1], v)

    # ---------- UI ----------
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state; s.whsIndex = null;
        s.rounds = [{id: 'u', date: '2026-12-04', course: 'UI', nHoles: 18, holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}];
        s.activeId = 'u'; T.act('nav', 'play'); }""")
    pg.click('button[data-a=fw][data-v=R]')
    body = pg.inner_text('body')
    check('UI: par 4 shows "Approach was" after a fairway result', 'Approach was' in body)
    pg.click('button[data-a=an][data-v="3"]')
    check('UI: par 4 approach set to 3rd', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].an") == 3)
    pg.click('button[data-a=pen][data-v="1"]')
    check('UI: penalty source appears once a penalty is logged', pg.locator('button[data-a=ps]').count() == 3)
    pg.click('button[data-a=ps][data-v=T]')
    check('UI: penalty source set', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ps") == 'T')
    pg.click('button[data-a=pen][data-v="0"]')
    check('UI: clearing the penalty clears its source', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ps") is None)
    pg.click('button[data-a=ap][data-v=c]'); pg.select_option('select[data-sel=acs]', '7i')
    check('UI: approach club set', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ac") == '7i')
    pg.locator('button[data-a=bagopen]').first.click(); pg.fill('#f-bagnew', 'Driving iron'); pg.click('button[data-a=bagadd]')
    tb = pg.evaluate("window.__SL_TEST.state.bag")
    check('UI: a club added once goes into the single bag', tb and len(tb) == 15, tb)
    pg.locator('button[data-a=bagopen]').first.click()
    pg.click('button[data-a=gir][data-v=L]')
    pg.click('button[data-a=ss][data-v="1"]')
    check('UI: short-sided set on a missed green', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ss") == 1)
    pg.click('button[data-a=ss][data-v="0"]')
    check('UI: short-sided No stores 0', pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0].ss") == 0)

    # Conditions live in the Finish round sheet, not on the New round screen
    pg.evaluate("() => { const s = window.__SL_TEST.state; s.activeId = null; s.rounds = []; window.__SL_TEST.act('nav', 'play') }")
    check('Setup: no conditions on the New round screen', pg.locator('button[data-a=scond]').count() == 0 and 'Conditions' not in pg.inner_text('main'))
    pg.click('button[data-a=start]'); pg.evaluate("() => { const T = window.__SL_TEST; Object.assign(T.state.rounds[0].holes[0], {done: true, score: 4, putts: 2}); T.render() }")
    pg.click('button[data-a=finish]')
    check('Finish opens a sheet with wind and course', pg.locator('.sheet button[data-a=rcond]').count() == 6 and not pg.evaluate("window.__SL_TEST.state.rounds[0].finished"))
    pg.click('.sheet button[data-a=finishx]')
    check('Keep playing closes the sheet, round still open', pg.locator('.sheet').count() == 0 and pg.evaluate("window.__SL_TEST.state.activeId") is not None)
    pg.click('button[data-a=finish]'); rid = pg.evaluate("window.__SL_TEST.state.activeId")
    pg.click(f'.sheet button[data-a=rcond][data-v="{rid}|w|W"]'); pg.click(f'.sheet button[data-a=rcond][data-v="{rid}|f|F"]')
    check('Sheet chips stay open and show selection', pg.locator('.sheet').count() == 1 and pg.locator(f'.sheet button[data-v="{rid}|w|W"].on').count() == 1)
    pg.click('.sheet button[data-a=finishgo]')
    st = pg.evaluate("(() => { const r = window.__SL_TEST.state.rounds[0]; return [r.cond, r.finished, window.__SL_TEST.state.view] })()")
    check('Finish round saves conditions and finishes', st == [{'w': 'W', 'f': 'F'}, True, 'summary'], st)

    # Analysis screens render with the new panels
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state, mk = """ + H + """, R = """ + RND + """;
        const mkr = (id, date, w, off) => R(Array.from({length: 18}, (_, i) => mk({par: 4, score: 4 + ((i + off) % 4 === 0 ? 1 : 0), dl: 150, ap: 'd', ac: i % 2 ? '7i' : '8i',
            gir: i % 3 ? 'Y' : 'L', gd: 'b', gl: 'R', gc: 1, putts: i % 3 ? 2 : 1, pd: i % 3 ? ['c', 'a'] : ['a'], ss: i % 3 ? null : (i % 2)})), {id, date, cond: {w, f: 'N'}, si: [...Array(18).keys()].map(i => i + 1)});
        s.rounds = [mkr('a', '2026-11-01', 'C', 0), mkr('b', '2026-11-02', 'W', 1), mkr('c', '2026-11-03', 'W', 2)];
        s.activeId = null; s.viewId = 'c'; s.scope = 'all'; s.view = 'summary'; s.sub = 'over'; T.render(); }""")
    body = pg.inner_text('body')
    check('Overview: ± ranges and gap takeaway shown', '±' in body and 'Gap,' in body and 'Largest leak' in body, body[:400])
    check('Overview: method notes collapsed, takeaways visible', '95% range' not in body and 'split covers' not in body and 'Why a range at all' not in body
          and pg.locator('details.how').count() > 0 and pg.locator('details.how[open]').count() == 0)
    pg.locator('details.how', has_text='95% range').first.locator('summary').click()
    check('Opening How this works reveals the method', '95% range' in pg.inner_text('.popb') and pg.locator('details.how[open]').count() == 0)
    pg.locator('.pop button[data-v="stats"]').first.click()
    body = pg.inner_text('body')
    check('How to read ± opens Reference → Reading ±', 'Reading the ± ranges' in body and 'clustered by round' in body and 'Benchmarks' in body)
    check('Reference nav stays highlighted', pg.locator('nav button.on').get_attribute('data-v') == 'bench')
    pg.screenshot(path='/tmp/gaps_stats.png', full_page=True)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.view = 'summary'; T.state.sub = 'over'; T.render() }")
    body = pg.inner_text('body')
    check('Overview: scoring patterns panel', 'Scoring patterns' in body and 'Bounce-back' in body and 'Closing 3' in body)
    check('Overview: scoring by conditions', 'Scoring by conditions' in body and 'Wind: Windy' in body)
    pg.screenshot(path='/tmp/gaps_overview.png', full_page=True)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'break'; T.render() }")
    body = pg.inner_text('body')
    check('Breakdown: approach by club table', 'Approach by club' in body and '7i' in body)
    check('Breakdown: short-sided table', 'short-sided' in body.lower() and 'Not short-sided' in body)
    pg.screenshot(path='/tmp/gaps_breakdown.png', full_page=True)
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.sub = 'work'; T.render() }")
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.scope = 'round'; T.state.sub = 'over'; T.render() }")
    body = pg.inner_text('body')
    check('Single round: logged conditions shown as data, and handicap card shows AGS', 'Conditions' in body and 'Windy' in body and pg.locator('button[data-a=rcond]').count() == 0 and 'Adjusted gross score' in body, body[:200])
    pg.click('button[data-a=condedit]')
    pg.click('button[data-a=rcond][data-v="c|w|C"]')
    check('Single round: Revise, then tapping a condition updates the round', pg.evaluate("window.__SL_TEST.state.rounds.find(r => r.id === 'c').cond.w") == 'C')
    pg.click('button[data-a=condedit][data-v=""]')
    pg.screenshot(path='/tmp/gaps_round.png', full_page=True)
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('nav', 'hist') }")
    body = pg.inner_text('body')
    check('History: handicap table shows AGS column', 'AGS' in body)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()

srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

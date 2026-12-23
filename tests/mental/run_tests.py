"""Mental game optional detail: focus / routine / committed on tee shot, approach, chip and every putt, All ✓ one-tap, guided
cards, saved on the hole as h.mg, and Breakdown → Mental game with Mental SG. Needs: pip install playwright && playwright install
chromium. Usage from the repo root: python3 tests/mental/run_tests.py ."""
import json, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8803', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8803/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(x => x.id === s.activeId); return r.holes[r.cur] })()")
    pg.click('button[data-a=nav][data-v=play]')
    check('Mental game is listed and off by default', pg.locator('.optg .tog:not(.on)[data-v=mental]').count() == 1)
    pg.click('button[data-a=opthide][data-v=mental]')
    check('Turning it on stores the opt-in marker', '+mental' in pg.evaluate("window.__SL_TEST.state.entryHide"))
    pg.click('button[data-a=start]')
    pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=ap][data-v=c]'); pg.click('button[data-a=gir][data-v=L]')
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, h = s.rounds.find(x => x.id === s.activeId).holes[0]; h.score = 5; T.act('putts', '2') }")
    for u in ['T', 'A', 'G']:
        check(f'{u}: three questions and All ✓ on the hole', pg.locator(f'button[data-a=mg][data-v^="{u}::f:"]').count() == 2 and pg.locator(f'button[data-a=mg][data-v="{u}::*:"]').count() == 1)
    check('Putts: one set per putt', pg.locator('button[data-a=mg][data-v="P:0:*:"]').count() == 1 and pg.locator('button[data-a=mg][data-v="P:1:*:"]').count() == 1)
    pg.click('button[data-a=mg][data-v="T::*:"]')
    check('All ✓ sets target / kept / committed', H().get('mg', {}).get('T') == {'f': 'T', 'r': 1, 'c': 1}, H().get('mg'))
    check('...and shows Full process', 'Full process' in pg.inner_text('button[data-a=mg][data-v="T::*:"]'))
    pg.click('button[data-a=mg][data-v="T::*:"]')
    check('All ✓ again clears it', 'T' not in (H().get('mg') or {}), H().get('mg'))
    pg.click('button[data-a=mg][data-v="A::f:S"]'); pg.click('button[data-a=mg][data-v="A::c:0"]')
    check('Single answers: swing focus, not committed', H()['mg']['A'] == {'f': 'S', 'c': 0}, H()['mg'])
    pg.click('button[data-a=mg][data-v="A::c:0"]')
    check('Tapping an answer again clears just that one', H()['mg']['A'] == {'f': 'S'}, H()['mg'])
    pg.click('button[data-a=mg][data-v="P:1:r:0"]')
    check('Second putt stored at P[1]', H()['mg']['P'][1] == {'r': 0} and H()['mg']['P'][0] is None, H()['mg'])
    # Guided cards
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.entryMode = 'guided' }")
    qs = pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(x => x.id === s.activeId); return window.__SL_TEST.gQs ? window.__SL_TEST.gQs(r, r.holes[r.cur]).map(q => q.id) : null })()")
    if qs is not None:
        check('Guided: a mental card after each section', all(x in qs for x in ['xT.mental', 'xA.mental', 'xG.mental']), qs)
    pg.evaluate("() => { window.__SL_TEST.state.entryMode = 'all'; window.__SL_TEST.render() }")
    last = pg.evaluate("[...document.querySelectorAll('.hsec')].map(s => { const b = [...s.querySelectorAll('.optf button[data-a],.optf input,.optf select')].filter(e => !['opthide2', 'optrev'].includes(e.dataset.a)); return !b.length || b[b.length - 1].dataset.a === 'mg' })")
    check('All at once: mental game is the last optional detail in every section', len(last) == 4 and all(last), last)
    # Breakdown with synthetic history: full-process shots gain, lapses lose
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId);
      r.holes.forEach((h, i) => { Object.assign(h, {fw:'H', ap:'c', lie:'F', gir: i % 2 ? 'Y' : 'L', gd:'b', gl:'R', gc:1, score: i % 2 ? 4 : 5, putts:2, pd:['d','a'], done:true,
        mg: i % 2 ? {T:{f:'T',r:1,c:1}, A:{f:'T',r:1,c:1}} : {T:{f:'S',r:0,c:0}, A:{f:'T',r:1,c:0}}}) });
      r.finished = true; s.activeId = null; T.act('nav', 'summary') }""")
    pg.wait_for_timeout(200)
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('nav', 'summary'); T.act('sub', 'break'); T.state.scope = 'all'; T.render() }")
    pg.wait_for_timeout(200)
    txt = pg.inner_text('#app')
    check('Breakdown shows the Mental game table', 'Mental game' in txt and 'Full process' in txt and 'Any lapse' in txt, txt[:300])
    check('Dimension rows shown', 'Swing focus' in txt and 'Routine skipped' in txt and 'Not committed' in txt)
    # Work on: Mental game is an option, off by default
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('sub', 'work') }"); pg.wait_for_timeout(150)
    check('Work on: Mental game toggle, off by default', pg.locator('button[data-a=womental][aria-pressed=false]').count() == 1)
    check('Work on: no mental lines while off', '(vs ' not in pg.inner_text('#app'))
    pg.click('button[data-a=womental]'); pg.wait_for_timeout(150); txt = pg.inner_text('#app')
    pg.locator('details[data-wo=app]').evaluate('e => e.open = true'); pg.wait_for_timeout(100); txt = pg.inner_text('#app')
    check('Work on: top fixes and Every slice show approach lapse lines vs your own shots', 'Approach · Any lapse (vs full process)' in txt and 'Mental game · vs your good-answer shots' in txt and 'Not committed (vs committed)' in txt, txt[:400])
    sl = pg.evaluate("(() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, T.state.tier); return T.mentalSlices(c).map(x => [x.key, +x.per.toFixed(2), x.n]) })()")
    ap = [x for x in sl if x[0] == 'm:app:mp']
    check('Mental slice gap = lapse SG/shot − full-process SG/shot (−1.11 here)', ap and abs(ap[0][1] + 1.11) < 0.01 and ap[0][2] == 9, sl)
    check('No line when there is no lapse/good split (driving focus)', not [x for x in sl if x[0] == 'm:ott:mf' and x[1] != x[1]] )
    check('Top fixes can list a mental line', 'lapse shots' in txt)
    pg.locator('button[data-a=focus][data-v^="m:app:"]').first.click(); pg.wait_for_timeout(150)
    check('Track works on a mental line', 'Practice tracking' in pg.inner_text('#app') and any(f['key'].startswith('m:app:') for f in pg.evaluate("window.__SL_TEST.state.focus")))
    pg.reload(); pg.wait_for_timeout(200)
    check('Toggle survives a reload', pg.evaluate("window.__SL_TEST.state.woMental") is True)
    ex = json.loads(pg.evaluate("window.__SL_TEST.exportText()"))
    check('Export keeps h.mg', any(h.get('mg') for r in ex['rounds'] for h in r['holes'] if h))
    check('Reference sources include both focus papers', pg.evaluate("fetch('/index.html').then(r => r.text()).then(t => t.includes('10.1080/02701367.1999.10608029') && t.includes('10.1080/02701367.2007.10599436'))"))
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

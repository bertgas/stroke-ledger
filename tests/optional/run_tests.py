"""Collapsible optional hole-entry details (clubs, strike, drive distance, short-sided, putt miss reasons): chosen on
New round, remembered, one tap to open on each hole, and never needed to save. Needs: pip install playwright &&
playwright install chromium. Usage from the repo root: python3 tests/optional/run_tests.py ."""
import json, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8729', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
OPT = {'tee club': 'select[data-sel=tc]', 'approach club': 'select[data-sel=acs]', 'strike': 'button[data-a=stk]', 'putt strike': 'button[data-a=pk]',
       'drive distance': 'input[data-hf=dd]', 'short-sided': 'button[data-a=ss]', 'miss reasons': 'button[data-a=pwc]', 'later putt distances': 'button[data-a=pd][data-v^="1:"]', 'yards left (par 4)': 'input[data-hf=dl]'}
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8729/'); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state, r = s.rounds.find(x => x.id === s.activeId); return r.holes[r.cur] })()")
    def setup_hole():  # par 4, missed green, 2 putts: every optional control has a place to appear
        pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=ap][data-v=c]'); pg.click('button[data-a=gir][data-v=L]')
        pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, h = s.rounds.find(x => x.id === s.activeId).holes[0]; h.score = 5; T.act('putts', '2') }")
    visible = lambda: {k: pg.locator(sel).count() > 0 for k, sel in OPT.items()}
    height = lambda: pg.evaluate("document.getElementById('app').scrollHeight")

    pg.click('button[data-a=nav][data-v=play]')
    check('New round: Hole entry panel lists the nine optional groups; all but Shot shape, Dispersion and Mental game shown by default',
          pg.locator('button[data-a=opthide]').count() == 11 and pg.locator('.optg .tog[data-a=opthide].on').count() == 6 and pg.locator('.optg .tog[data-a=opthide]:not(.on)[data-v=mental]').count() == 1 and pg.locator('.optg .tog[data-a=opthide]:not(.on)[data-v=shape]').count() == 1 and pg.locator('.optg .tog[data-a=opthide]:not(.on)[data-v=disp]').count() == 1)
    pg.click('button[data-a=start]'); setup_hole()
    v = visible(); full = height()
    check('Default: every optional control is on the hole; the bar lists the 6 shown (Shot shape, Dispersion, Mental game off by default)', all(v.values()) and pg.locator('.optbar').count() == 1
          and pg.inner_text('.optbar span').startswith('6 of 9 shown') and 'Shot shape' not in pg.inner_text('.optbar span') and pg.locator('button[data-a=shp]').count() == 0, v)

    # Essentials only
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.rounds.find(x => x.id === s.activeId).finished = true; s.activeId = null; T.act('nav', 'play') }")
    pg.click('button[data-a=opthide][data-v="*min"]')
    check('"Essentials only" collapses all six', pg.locator('.optg .tog[data-a=opthide].on').count() == 0 and sorted(pg.evaluate("window.__SL_TEST.state.entryHide")) == ['clubs', 'drive', 'pdx', 'ss', 'strike', 'why'])
    pg.click('button[data-a=start]'); setup_hole()
    v = visible(); short = height()
    check('Essentials: none of the optional controls are on the hole', not any(v.values()), v)
    check('Essentials: hole screen is much shorter', short < full * 0.75, (full, short))
    check('Essentials: one bar says none are shown, with Choose', pg.locator('.optbar').count() == 1 and 'none shown' in pg.inner_text('.optbar') and pg.inner_text('button[data-a=optpanel]') == 'Choose')
    check('Essentials: strokes-gained fields still all there', all(pg.locator(sel).count() for sel in ['button[data-a=fw]', 'button[data-a=ap]', 'button[data-a=lie]', 'button[data-a=gir]', 'button[data-a=gd]', 'button[data-a=gl]', 'button[data-a=gc]', 'button[data-a=pen]', 'button[data-a=putts]', 'button[data-a=pd]']))
    check('Essentials: tee club is not auto-filled when clubs are collapsed', H().get('tc') in (None, ''), H().get('tc'))
    pg.click('button[data-a=optpanel]')
    for g in ['clubs', 'strike', 'drive', 'ss', 'why', 'pdx']: pg.click(f'.optpick button[data-v={g}]')
    pg.click('.optsheet .optdone')
    v = visible()
    check('Picking them on the hole screen puts every optional control in its normal place', all(v.values()), v)
    pg.click('button[data-a=stk][data-v="A:M"]'); pg.select_option('select[data-sel=acs]', '7i')
    check('...and they work (strike, approach club logged)', H().get('sA') == 'M' and H().get('ac') == '7i')
    pg.click('button[data-a=optpanel]')
    for g in ['clubs', 'strike', 'drive', 'ss', 'why', 'pdx']: pg.click(f'.optpick button[data-v={g}]')
    pg.click('.optsheet .optdone')
    check('Turning them off again: gone, values kept', not any(visible().values()) and H().get('sA') == 'M' and H().get('ac') == '7i')
    pg.click('button[data-a=gd][data-v=b]'); pg.click('button[data-a=gl][data-v=R]'); pg.click('button[data-a=pd][data-v="0:d"]')
    pg.click('button[data-a=save]')
    check('Saving needs none of the optional details', pg.evaluate("(() => { const s = window.__SL_TEST.state; return s.rounds.find(x => x.id === s.activeId).cur })()") == 1)

    # Pick and choose; remembered; synced/exported
    pg.evaluate("() => { const T = window.__SL_TEST, s = T.state; s.rounds.find(x => x.id === s.activeId).finished = true; s.activeId = null; T.act('nav', 'play') }")
    check('Choice is remembered on the next New round', pg.locator('.optg .tog[data-a=opthide].on').count() == 0)
    pg.click('button[data-a=opthide][data-v="*all"]'); pg.click('button[data-a=opthide][data-v=strike]'); pg.click('button[data-a=opthide][data-v=why]')
    pg.click('button[data-a=start]'); setup_hole(); v = visible()
    check('Collapse just Strike and Putt miss reasons: only those are hidden',
          not v['strike'] and not v['putt strike'] and not v['miss reasons'] and v['tee club'] and v['approach club'] and v['drive distance'] and v['short-sided'], v)
    pg.reload(); pg.wait_for_timeout(200)
    check('Survives a reload', sorted(pg.evaluate("window.__SL_TEST.state.entryHide")) == ['+disp', '+mental', '+shape', 'strike', 'why'])
    ex = json.loads(pg.evaluate("window.__SL_TEST.exportText()"))
    check('Included in Export (and the synced settings)', sorted(ex.get('entryHide') or []) == ['+disp', '+mental', '+shape', 'strike', 'why'], ex.get('entryHide'))
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

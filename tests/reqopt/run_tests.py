"""Hole entry: required vs optional. Sections Save is waiting on are marked Required (first one glows); finished sections get a check;
optional inputs sit in one blurred, inert block per section until tapped, and open by themselves once they hold an answer.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/reqopt/run_tests.py . [screenshot dir]"""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8733', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}, color_scheme='dark'); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8733/'); pg.evaluate('localStorage.clear()'); pg.reload()
    pg.click('button[data-a=nav][data-v=play]'); pg.click('button[data-a=start]'); pg.wait_for_timeout(100)
    pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds.find(x => x.id === T.state.activeId); r.holes[0].par = 4; T.state.entryMode = 'guided'; T.render() }")
    cls = lambda k: pg.evaluate(f"(document.querySelector('.hsec[data-sec={k}]')||{{}}).className||''")
    check('par 4, nothing entered: Driving is required and glows', 'sreq' in cls('drv') and 'snext' in cls('drv'), cls('drv'))
    check('Approach is required but only the first required section glows', 'sreq' in cls('app') and 'snext' not in cls('app'), cls('app'))
    check('Required label on required sections only', pg.locator('.hsec .rqt').count() == 2)
    check('Around the green with nothing to ask is faded', 'sna' in cls('atg'), cls('atg'))
    if OUT: pg.screenshot(path=str(OUT / 'guided_start.png'))
    pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds.find(x => x.id === T.state.activeId), h = r.holes[0]; h.fw = 'H'; T.render() }")
    check('after the fairway: Driving loses Required, Approach now glows', 'sreq' not in cls('drv') and 'snext' in cls('app'), (cls('drv'), cls('app')))
    # All at once: open Approach; optional block blurred and inert
    pg.evaluate("() => { const T = window.__SL_TEST; T.state.entryMode = 'all'; T.render() }")
    pg.click('.hsec[data-sec=app] .sech'); pg.wait_for_timeout(50)
    check('All: optional approach details are blurred', pg.locator('.hsec[data-sec=app] .optf:not(.open) .optfb[inert]').count() == 1)
    check('All: required approach result is not inside the blur', pg.locator('.optfb #need-gir').count() == 0 and pg.locator('#need-gir').count() == 1)
    if OUT: pg.screenshot(path=str(OUT / 'all_app_blur.png'), full_page=True)
    pg.click('.hsec[data-sec=app] .optfo'); pg.wait_for_timeout(50)
    check('Tap opens the optional block', pg.locator('.hsec[data-sec=app] .optf.open').count() == 1 and pg.locator('.hsec[data-sec=app] .optfb').count() == 0)
    if OUT: pg.screenshot(path=str(OUT / 'all_app_open.png'), full_page=True)
    pg.click('.hsec[data-sec=app] .optf.open button[data-a=stk]'); pg.wait_for_timeout(50)
    pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds.find(x => x.id === T.state.activeId); r.cur = 1; T.render(); r.cur = 0; T.render() }")
    if pg.locator('.hsec[data-sec=app] .optf').count() == 0: pg.click('.hsec[data-sec=app] .sech')
    check('An optional answer keeps its block open after leaving the hole', pg.locator('.hsec[data-sec=app] .optf.open').count() == 1)
    pg.click('.hsec[data-sec=app] .optfh'); pg.wait_for_timeout(50)
    check('Hide re-blurs the block, even with an answer in it', pg.locator('.hsec[data-sec=app] .optf:not(.open) .optfb[inert]').count() == 1)
    check('Hiding keeps the answer', pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds.find(x => x.id === T.state.activeId); return !!r.holes[0].sA }"))
    pg.click('.hsec[data-sec=app] .optfo'); pg.wait_for_timeout(50)
    check('Tap to add opens it again after Hide', pg.locator('.hsec[data-sec=app] .optf.open .optfh').count() == 1)
    pg.evaluate("() => { const T = window.__SL_TEST, r = T.state.rounds.find(x => x.id === T.state.activeId); r.cur = 1; T.render() }")
    if pg.locator('.hsec[data-sec=app] .optf').count() == 0: pg.click('.hsec[data-sec=app] .sech')
    check('Next hole starts blurred again', pg.locator('.hsec[data-sec=app] .optf:not(.open)').count() == 1)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

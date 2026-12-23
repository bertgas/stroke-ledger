"""Caddy: the next input is outlined, explainers are popups, the shot form fits one phone screen, nothing clipped.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/caddynext/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8774', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8774/'); pg.click('nav button[data-v=caddy]'); T = lambda js: pg.evaluate(js)
    def nx():
        pg.wait_for_timeout(40)
        return T("""() => { const L = [...document.querySelectorAll('.nextq')]; if (L.length !== 1) return L.length; const e = L[0]; if (e.matches('.cdclock')) return 'wc'; if (e.matches('.cdavs')) return 'av';
          const c = e.querySelector('input') || e.querySelector('button'); return c.dataset.cs || c.dataset.cc || c.dataset.a }""")
    tap = lambda a, v: pg.click(f'button[data-a={a}][data-v="{v}"]')
    check('Starts on distance', nx() == 'd', nx())
    check('Whole form above the tab bar', T("document.querySelector('.cdform').getBoundingClientRect().bottom <= document.querySelector('nav').getBoundingClientRect().top"))
    pg.locator('#cd-d').press_sequentially('152'); check('Distance typed → lie, box keeps focus', nx() == 'cdlie' and T("document.activeElement.id") == 'cd-d', nx())
    tap('cdlie', 'F'); check('Confirming the default lie → wind direction', nx() == 'wc', nx())
    tap('cdwc', '3'); check('→ wind speed', nx() == 'ws', nx()); pg.fill('input[data-cs=ws]', '10'); check('→ uphill / downhill', nx() == 'cdeu', nx())
    tap('cdeu', 'U'); check('Uphill needs feet', nx() == 'ef', nx()); pg.fill('input[data-cs=ef]', '20'); check('→ slope', nx() == 'cdsl', nx())
    tap('cdsl', 'F'); check('→ green', nx() == 'cdgf', nx()); tap('cdgf', 'M'); check('→ where not to miss', nx() == 'av', nx())
    tap('cdav', 'L:pen'); check('Penalty left: its yards', nx() == 'av:L', nx()); pg.fill('input[data-cs="av:L"]', '15'); check('Done: no outline', nx() == 0, nx())
    pg.fill('#cd-d', '98'); check('New distance = new shot: back to lie', nx() == 'cdlie', nx())
    pg.fill('input[data-cs=ws]', '15'); check('Speed changed, direction left from the last shot: direction', nx() == 'wc', nx())
    tap('cdwc', '6'); check('Speed already in: skips on', nx() == 'cdeu', nx()); tap('cdgf', 'M'); check('Skipping ahead works', nx() == 'av', nx())
    T("() => { const T = window.__SL_TEST, c = T.cdData(); c.cl['7i'] = {c: 155}; T.render() }"); pg.click('button[data-a=cdclear]')
    check('Clear all: every field blank, options gone, outline on distance', T("JSON.stringify(window.__SL_TEST.state.cdSit)") == T("JSON.stringify({d: '', lie: null, ws: '', wc: null, eu: null, ef: '', sl: null, gf: null, av: {S: {k: '', y: ''}, G: {k: '', y: ''}, L: {k: '', y: ''}, R: {k: '', y: ''}}, ok: 1})") and pg.input_value('#cd-d') == '' and pg.locator('.cdopt').count() == 0 and nx() == 'd', T("JSON.stringify(window.__SL_TEST.state.cdSit)"))
    check('...nothing selected anywhere', pg.locator('.cdform button.on').count() == 0)
    pg.fill('#cd-d', '150'); check('Distance alone: asks for the lie', 'Still needed: lie' in pg.inner_text('#cdout') and nx() == 'cdlie', nx())
    tap('cdlie', 'F'); a = pg.inner_text('.cdopt >> nth=0'); check('Distance + lie: options, with what is assumed', 'Assumed until you set them: no wind, level target, flat lie, medium green, no trouble' in pg.inner_text('#cdout'), pg.inner_text('#cdout')[:200])
    pg.fill('input[data-cs=ws]', '10'); check('Speed without direction: asks for it', 'Still needed: wind direction' in pg.inner_text('#cdout') and nx() == 'wc', nx())
    pg.fill('input[data-cs=ws]', '')
    for x, v in (('cdeu', 'L'), ('cdsl', 'F'), ('cdgf', 'M'), ('cdav', 'S:ok')): tap(x, v)
    check('Setting the defaults by hand gives the same advice, nothing assumed but the wind', pg.inner_text('.cdopt >> nth=0') == a and 'Assumed until you set them: no wind.' in pg.inner_text('#cdout'))
    pg.click('button[data-a=cdclear]'); pg.fill('#cd-d', '150'); tap('cdav', 'S:ok'); check('Past the end with the lie blank: back to it', nx() == 'cdlie', nx())
    check('...bag yardages kept', T("window.__SL_TEST.cdData().cl['7i'].c") == 155); T("() => { delete window.__SL_TEST.cdData().cl['7i'] }")
    tap('cdsub', 'bag'); L = T("[...document.querySelectorAll('input[data-cc$=\":c\"]')].map(e => e.dataset.cc)")
    check('My bag: first blank carry', nx() == L[0], nx())
    b = pg.locator(f'input[data-cc="{L[3]}"]'); b.fill('170'); b.dispatch_event('change'); pg.wait_for_timeout(60); check('Then the next club', nx() == L[4], nx())
    b = pg.locator(f'input[data-cc="{L[-1]}"]'); b.fill('80'); b.dispatch_event('change'); pg.wait_for_timeout(60); check('Past the last club: back to the first blank', nx() == L[0], nx())
    tap('cdsub', 'types'); check('Shot types: nothing outlined', nx() == 0, nx())
    T("() => { const T = window.__SL_TEST; T.state.autoNext = false; T.state.cdSub = 'bag'; T.render() }"); check('Auto-next off: no outline', nx() == 0, nx())
    T("() => { const T = window.__SL_TEST; T.state.autoNext = true; T.state.caddy.sh[1].cv = 8; T.state.cdSit.eu = 'U'; T.state.cdSit.av.S.k = 'bad' }")
    for w in (360, 390, 430, 1280):
        pg.set_viewport_size({'width': w, 'height': 844}); bad = []
        for sub in ('shot', 'bag', 'types'):
            T(f"() => {{ const T = window.__SL_TEST; T.state.cdSub = '{sub}'; T.render() }}"); pg.wait_for_timeout(60)
            bad += T("[...document.querySelectorAll('main button,main summary')].filter(e => e.offsetWidth && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2) && !e.matches('.how>summary')).map(e => e.textContent)") + (['page'] if T('document.documentElement.scrollWidth > innerWidth') else [])
        check(f'{w}px: no label clipped, no sideways overflow', not bad, bad)
    pg.set_viewport_size({'width': 390, 'height': 844})
    for sub, n in (('shot', 1), ('bag', 2), ('types', 1)):
        T(f"() => {{ const T = window.__SL_TEST; T.state.cdSub = '{sub}'; T.render() }}"); c = pg.locator('h3.hx details.how summary'); ok = c.count() == n
        for i in range(c.count()): c.nth(i).click(); ok = ok and pg.locator('.pop').count() == 1 and len(pg.inner_text('.popb')) > 80 and pg.inner_text('#pop-h') != ''; pg.click('.popx')
        check(f'{sub}: explainers open as popups', ok, c.count())
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

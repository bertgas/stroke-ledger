"""What the hole screen asks for, by scenario: scorecard with or without yardage, essentials only vs Show all, par 3/4/5,
drove the green, approach not the 2nd shot. Plus: a typed hole length makes par-5 strokes gained split and gives drive distance.
Usage from the repo root: python3 tests/essentials/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8741', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    pg = br.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8741/'); pg.evaluate('localStorage.clear()'); pg.reload()
    def hole(par, yds, mode, extra='{}'):
        pg.evaluate(f"""() => {{ const T = window.__SL_TEST, s = T.state, h = Object.assign(T.newHole({par}), {extra});
          s.rounds = [{{id: 'q', date: '2026-12-07', course: 'Q', nHoles: 18, holes: [h].concat(Array.from({{length: 17}}, () => T.newHole(4))), cur: 0, finished: false, yds: {yds}}}];
          s.activeId = 'q'; s.entryHide = {mode!r} === 'all' ? ['+shape', '+disp'] : ['clubs', 'drive', 'pdx', 'ss', 'strike', 'why']; T.act('nav', 'play') }}""")
        return {k: pg.locator(sel).count() > 0 for k, sel in [('len', 'input[data-hl]'), ('left', 'input[data-hf=dl]'), ('slider', 'input[data-hf=dd]'),
                                                             ('apd', 'button[data-a=ap]'), ('putt2', 'button[data-a=pd][data-v^="1:"]')]}
    CARD = 'Array(18).fill(400)'
    S = [  # (name, par, yardage, mode, extra, expected subset)
        ('Card · par 3 · essentials: approach distance auto from yardage, no driving fields', 3, CARD, 'none', '{}', dict(len=False, left=False, slider=False)),
        ('Card · par 4 · essentials: approach bucket only (yards left optional)', 4, CARD, 'none', "{fw:'H'}", dict(len=False, left=False, slider=False, apd=True)),
        ('Card · par 4 · Show all: yards left and slider, no hole length', 4, CARD, 'all', "{fw:'H'}", dict(len=False, left=True, slider=True)),
        ('Card · par 4 · approach was 3rd shot: yards left becomes essential', 4, CARD, 'none', "{fw:'R',an:3}", dict(left=True)),
        ('Card · par 4 · drove the green: nothing extra', 4, CARD, 'none', "{fw:'G',gir:'Y'}", dict(len=False, left=False)),
        ('Card · par 5 · essentials: yards left essential, no hole length', 5, CARD, 'none', "{fw:'H'}", dict(len=False, left=True, slider=False)),
        ('No yardage · par 3 · essentials: approach distance to tap, no hole length', 3, 'null', 'none', '{}', dict(len=False, left=False, apd=True)),
        ('No yardage · par 4 · essentials: approach bucket only', 4, 'null', 'none', "{fw:'H'}", dict(len=False, left=False, slider=False, apd=True)),
        ('No yardage · par 4 · Show all: hole length, yards left and slider', 4, 'null', 'all', "{fw:'H'}", dict(len=True, left=True, slider=True)),
        ('No yardage · par 4 · drove the green: hole length essential', 4, 'null', 'none', "{fw:'G',gir:'Y'}", dict(len=True, left=False)),
        ('No yardage · par 5 · essentials: hole length and yards left', 5, 'null', 'none', "{fw:'H'}", dict(len=True, left=True, slider=False)),
        ('Essentials · 2 putts: only the first putt distance', 4, CARD, 'none', "{fw:'H',putts:2}", dict(putt2=False)),
        ('Show all · 2 putts: both putt distances', 4, CARD, 'all', "{fw:'H',putts:2}", dict(putt2=True)),
    ]
    for name, par, yds, mode, extra, exp in S:
        got = hole(par, yds, mode, extra)
        check(name, all(got[k] == v for k, v in exp.items()), got)
    # Needed fields are flagged in amber until filled
    hole(5, 'null', 'none', "{fw:'H'}")
    check('No yardage · par 5: both needed labels amber until filled', pg.locator('#need-hl em[style*=amber]').count() == 1 and 'needed for driving strokes gained' in pg.inner_text('.hsec[data-sec=drv]'))
    # Typed hole length: par 5 splits driving / approach and gives drive distance
    pg.evaluate("""() => { const T = window.__SL_TEST, h = T.state.rounds[0].holes[0]; Object.assign(h, {score: 5, putts: 2, pd: ['c', 'b'], ap: 'c', lie: 'F', gir: 'Y', an: 3}); T.render() }""")
    before = pg.evaluate("(() => { const T = window.__SL_TEST, r = T.state.rounds[0]; r.holes[0].done = true; const c = T.calc([Object.assign({}, r, {holes: [r.holes[0]], nHoles: 1})]); r.holes[0].done = false; return c.ott5 })()")
    pg.fill('input[data-hl]', '530'); pg.locator('input[data-hl]').dispatch_event('change')
    pg.fill('input[data-hf=dl]', '250'); pg.locator('input[data-hf=dl]').dispatch_event('change')
    info = pg.evaluate("""(() => { const T = window.__SL_TEST, r = T.state.rounds[0]; r.holes[0].done = true;
        const c = T.calc([Object.assign({}, r, {holes: [r.holes[0]], nHoles: 1})]); r.holes[0].done = false; return [r.yds[0], r.ydsMan[0], c.ott5] })()""")
    check('Typed hole length is stored for the hole and par-5 driving strokes gained now computes', before == 0 and info[0] == 530 and info[1] == 1 and info[2] == 1, (before, info))
    check('...and drive distance shows (530 − 250 = 280)', 'Drive: 280 yds' in pg.inner_text('.hsec[data-sec=drv]'))
    check('...the hole length box stays (typed, not from a scorecard), with the yardage under the hole number', pg.locator('input[data-hl]').input_value() == '530' and '530 yds' in pg.inner_text('.holehead'))
    # iPhone keyboard open while the hole length is entered: the window reports a smaller height. The Score bar must stay on the tab bar.
    pg.evaluate("() => { Object.defineProperty(window, 'innerHeight', {configurable: true, get: () => 420}) }")
    pg.fill('input[data-hl]', '300'); pg.locator('input[data-hl]').dispatch_event('change'); pg.wait_for_timeout(150)
    pg.evaluate("() => { delete window.innerHeight }"); pg.wait_for_timeout(100)
    sb = pg.evaluate("(() => { const s = document.querySelector('.scorebar').getBoundingClientRect(), n = document.querySelector('nav').getBoundingClientRect(); return [Math.round(s.bottom), Math.round(n.top)] })()")
    check('Keyboard open while typing the hole length: Score bar still sits on the tab bar afterwards', abs(sb[0] - sb[1]) <= 1, sb)
    check('Short hole length is flagged (300 yds on a par 5)', 'short for a par 5' in pg.inner_text('.hsec[data-sec=drv]'))
    # Collapsing an optional group never hides a needed field: New round "Essentials only" preset
    pg.evaluate("() => { const T = window.__SL_TEST; T.act('opthide', '*min'); T.state.activeId = 'q'; T.act('nav', 'play') }")
    check('Essentials preset (no Show all): par 5 without card still shows hole length and yards left', pg.locator('input[data-hl]').count() == 1 and pg.locator('input[data-hf=dl]').count() == 1)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

"""Explainers (How this works, Definitions, Sources, ...) open in a popup over a blurred page on every screen, never in place.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/explain/run_tests.py ."""
import re, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
SETUP = re.search(r'SETUP = """(.*?)"""', (REPO / 'tests/slices/run_tests.py').read_text(), re.S).group(1)
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8773', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_BRK_ALL=true;window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8773/'); pg.evaluate(SETUP); T = lambda js: pg.evaluate(js)
    subs = T("[...document.querySelectorAll('.atabs button[data-a=sub]')].map(b => b.dataset.v)"); total = 0
    for view, sub in [('summary', x) for x in subs] + [('caddy', None), ('hist', None), ('bench', None), ('stats', None), ('about', None), ('shot', None)]:
        T(f"() => {{ const T = window.__SL_TEST; T.state.view = '{view}'; {f'T.state.sub = {sub!r};' if sub else ''} T.render() }}")
        r = T("""() => { const bad = [], D = [...document.querySelectorAll('details.how:not([id]):not([data-inline]),details[data-pop]')];
          for (const d of D) { const n = d.querySelector('summary').textContent, h = document.body.scrollHeight; d.querySelector('summary').click(); const p = document.querySelectorAll('.pop');
            const b = p[0] && p[0].querySelector('.popbox').getBoundingClientRect();
            if (p.length !== 1 || d.open || !p[0].querySelector('.popb').textContent.trim() || b.top < 0 || b.bottom > innerHeight || b.right > innerWidth || document.body.scrollHeight !== h) bad.push(n);
            document.querySelector('.popx') && document.querySelector('.popx').click(); if (document.querySelector('.pop')) bad.push('stays open: ' + n) }
          return [D.length, bad, [...document.querySelectorAll('details')].filter(d => /how (this|it|the|backups)|method|definition/i.test(d.querySelector('summary').textContent) && !D.includes(d)).length] }""")
        total += r[0]; check(f'{view} {sub or ""}: {r[0]} explainers, all as popups', not r[1] and r[2] == 0, r)
    check('Explainers were found', total > 20, total)
    T("() => { const T = window.__SL_TEST; T.state.view = 'summary'; T.state.sub = 'dash'; T.render() }")
    s = pg.locator('.dcell details.how summary').first; s.click()
    check('Background blurred, page behind cannot scroll', 'blur' in T("(() => { const c = getComputedStyle(document.querySelector('.popbg')); return c.backdropFilter || c.webkitBackdropFilter })()") and T("getComputedStyle(document.body).overflow") == 'hidden')
    check('Titled with its section', pg.inner_text('#pop-h') not in ('', 'How this works'), pg.inner_text('#pop-h'))
    T("window.__SL_TEST.render()"); check('A redraw behind it leaves it open', pg.locator('.pop').count() == 1)
    pg.mouse.click(195, 20); check('Tap outside closes', pg.locator('.pop').count() == 0 and T("getComputedStyle(document.body).overflow") != 'hidden')
    s.click(); pg.keyboard.press('Escape'); check('Escape closes', pg.locator('.pop').count() == 0)
    s.focus(); pg.keyboard.press('Enter'); check('Opens from the keyboard', pg.locator('.pop').count() == 1); pg.click('.popx')
    T("() => { const T = window.__SL_TEST; T.state.sub = 'break'; T.render() }")
    i = T("[...document.querySelectorAll('details.how')].findIndex(d => d.querySelector('[data-a=src]'))")
    if i >= 0:
        pg.locator('details.how').nth(i).locator('summary').click(); pg.locator('.pop [data-a=src]').first.click()
        check('A source link inside closes it and goes to the source', pg.locator('.pop').count() == 0 and T("window.__SL_TEST.state.view") == 'about')
    # ---------- Buttons and dense layout ----------
    for sub in subs:
        T(f"() => {{ const T = window.__SL_TEST; T.state.scope = 'all'; T.state.view = 'summary'; T.state.sub = '{sub}'; T.render() }}")
        r = T("""() => { const D = [...document.querySelectorAll('details.how:not([id]):not([data-inline])')], cs = D.map(d => getComputedStyle(d.querySelector('summary')));
          const empty = [...document.querySelectorAll('.wcell table,.dcell table')].filter(t => { const R = [...t.querySelectorAll('tbody tr')].filter(r => r.cells.length > 2), z = R.filter(r => { const c = [...r.cells].map(x => x.textContent.trim()), e = v => !v || v === '–'; return c[1] === '0' && e(c[2]) && e(c.at(-1)) }); return z.length < R.length && z.some(r => r.offsetHeight) }).length;
          return [D.every(d => /^Explain/.test(d.querySelector('summary').textContent)), cs.every(c => c.borderTopWidth === '1px' && c.backgroundColor !== 'rgba(0, 0, 0, 0)'), empty, (e => e.scrollWidth - e.clientWidth)(document.querySelector('.atabs .seg')), document.documentElement.scrollWidth <= innerWidth] }""")
        check(f'{sub}: explainers look like buttons, no zero-shot rows, all tabs fit', r == [True, True, 0, 0, True], r)
    # ---------- Green / red only when clear of the ± ----------
    for th in ('light', 'dark'):
        pg.emulate_media(color_scheme=th); bad = []; nzn = 0
        for sub in subs:
            T(f"() => {{ const T = window.__SL_TEST; T.state.sub = '{sub}'; T.render() }}")
            r = T("""() => { const o = [], N = s => parseFloat(s.replace('−', '-').replace('+', '')); let n = 0;
              document.querySelectorAll('main .cn').forEach(c => { const t = c.textContent; if (!t.startsWith('±')) return; const e = N(t.slice(1)), p = c.closest('td,.bv,b'), v = Math.abs(N(p.textContent)); if (!isFinite(v)) return;
                const col = /good|bad/.test(p.className); if (v < e && col && p.closest('table,.brow,.head')) o.push(p.textContent); if (p.classList.contains('nz')) n++;
                if (v < e && p.tagName === 'TD' && p.nextElementSibling === p.parentElement.lastElementChild && /good|bad/.test(p.nextElementSibling.className)) o.push('per 18: ' + p.parentElement.textContent) });
              return [o, n] }"""); bad += r[0]; nzn += r[1]
        check(f'{th}: nothing inside its ± is green or red, per-18 columns included', not bad and nzn > 3, (bad[:5], nzn))
        w = T("""() => { const L = c => { const [r, g, b] = c.match(/[\\d.]+/g).map(Number).map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b }, bg = L(getComputedStyle(document.body).backgroundColor);
          return ['good', 'bad', 'nz'].map(k => { const e = document.createElement('span'); e.className = k; document.querySelector('main').append(e); const s = getComputedStyle(e), l = L(s.color), fw = +s.fontWeight; e.remove(); return [(Math.max(l, bg) + .05) / (Math.min(l, bg) + .05), fw] }) }""")
        check(f'{th}: all readable (4.5:1+), green and red bold, grey light', all(x[0] >= 4.5 for x in w) and w[0][1] >= 700 and w[1][1] >= 700 and w[2][1] == 400, w)
    # ---------- Row tint = direction, any sample ----------
    ROWS = """() => { const N = s => parseFloat(s.replace('−', '-').replace('+', '')), out = []; const lab = {'rgb(169, 229, 192)': 'up', 'rgb(255, 189, 189)': 'dn', 'rgb(15, 94, 56)': 'up', 'rgb(126, 32, 38)': 'dn', 'rgba(0, 0, 0, 0)': ''};
      document.querySelectorAll('.wcell table:not(.shm) tbody tr').forEach(r => { if (!r.offsetHeight || r.cells.length < 3 || ['disp', 'puttwhy', 'miss', 'holes', 'focus', 'trend', 'drive', 'query'].includes(r.closest('[data-wid]').dataset.wid)) return;
        const V = [...r.cells].filter(c => /good|bad|nz|neu/.test(c.className) && !/^–?$/.test(c.textContent.trim())); if (!V.length) return; const c = V.at(-1), v = N(c.textContent);
        out.push([v, lab[getComputedStyle(r.cells[0]).backgroundColor] ?? 'odd', r.closest('[data-wid]').dataset.wid + ' ' + r.textContent]) }); return out }"""
    def rows_ok():
        bad = []; seen = set()
        for sub in ('over', 'break', 'work'):
            T(f"() => {{ const T = window.__SL_TEST; T.state.sub = '{sub}'; T.render() }}")
            for v, t, txt in T(ROWS): seen.add(t); bad += [(v, t, txt)] if (v > .051 and t != 'up') or (v < -.051 and t != 'dn') or (v == 0 and t) else []
        return bad, seen
    for th in ('light', 'dark'):
        pg.emulate_media(color_scheme=th); bad, seen = rows_ok(); check(f'{th}: every compared row tinted by its sign, none in line', not bad and seen >= {'up', 'dn'}, (bad[:4], seen))
        for sub in ('dash', 'work', 'over', 'break'):
            T(f"() => {{ const T = window.__SL_TEST; T.state.sub = '{sub}'; T.render() }}")
            w = T("""() => { const L = c => { const [r, g, b] = c.match(/[\\d.]+/g).map(Number).map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b }; let m = 99, w = '';
          document.querySelectorAll('tr.rup td, tr.rdn td, tr.rup td b, tr.rdn td b, tr.rup .cn, tr.rdn .cn, .brow.rup .bv, .brow.rdn .bv, .brow.rup .cn, .brow.rdn .cn, .brow.rup > div:first-child, .dstat.rup *, .dstat.rdn *, .hrow.rdn .sub, .hrow.rdn .bad, details.rup > summary span, details.rdn > summary span').forEach(e => { if (!e.offsetHeight || !e.textContent.trim()) return; const a = L(getComputedStyle(e).color), b = L(getComputedStyle(e.closest('td') || e.closest('.rup,.rdn')).backgroundColor), c = (Math.max(a, b) + .05) / (Math.min(a, b) + .05); if (c < m) { m = c; w = e.textContent } }); return [m, w] }""")
            check(f'{th} {sub}: all text on tinted rows readable (4.5:1+)', w[0] >= 4.45, w)
    # ---------- Under 5 shots: never green or red (as in a 3-hole round) ----------
    T("""() => { const T = window.__SL_TEST, s = T.state, h = (o) => Object.assign(T.newHole(4), {done: true, fw: 'H', lie: 'F', lt: 1, at: 1, putts: 2, pt: 1, pd: ['d', 'a'], tc: 'D', ac: '7i', sT: 'S', sA: 'S', dl: 150, score: 4, gir: 'Y'}, o);
      s.rounds = [{id: 'x', date: '2026-12-01', course: 'C', nHoles: 18, yds: Array(18).fill(400), cur: 3, finished: false, holes: [h({ap: 'b', gir: 'S', gd: 'b', gl: 'R', score: 6}), h({ap: 'c', lie: 'R', fw: 'L', score: 3, putts: 1, pd: ['d']}), h({ap: 'd'})].concat(Array.from({length: 15}, () => T.newHole(4)))}]; s.scope = 'all'; s.tier = 'tour' }""")
    bad = []
    for sub in ('over', 'break', 'work', 'expl'):
        bad += T(f"() => {{ const T = window.__SL_TEST; T.state.sub = '{sub}'; T.render(); return [...document.querySelectorAll('.wcell td.good,.wcell td.bad,.wcell .grp .good,.wcell .grp .bad')].filter(e => !/scoring mistakes/.test(e.closest('.wcell').textContent)).map(e => '{sub}: ' + e.closest('.wcell').querySelector('h3').textContent.slice(0, 30) + ' / ' + e.parentElement.textContent.slice(0, 40)) }}")
    check('3 holes logged: no number is bold green or red in any table', not bad, bad[:8])
    T("() => { const T = window.__SL_TEST; T.state.sub = 'break'; T.render() }")
    op = T("[...document.querySelectorAll('.wcell tr.dim, .wcell .dim')].every(e => getComputedStyle(e).opacity === '1')")
    check('Small-sample rows stay readable (grey, not faded)', op)
    for th in ('light', 'dark'):
        pg.emulate_media(color_scheme=th); bad, seen = rows_ok(); check(f'{th}: 3 holes: rows tinted by sign all the same', not bad and seen >= {'up', 'dn'}, (bad[:4], seen))
    T("() => { const T = window.__SL_TEST; T.state.sub = 'break' }")
    # Enough shots: color returns, and GIR and SG agree on the rule
    T("""() => { const T = window.__SL_TEST, s = T.state; s.rounds = [1, 2, 3].map(k => ({id: 'y' + k, date: '2026-12-0' + k, course: 'C', nHoles: 18, yds: Array(18).fill(400), cur: 18, finished: true,
      holes: Array.from({length: 18}, (_, i) => Object.assign(T.newHole(4), {done: true, fw: 'H', lie: 'F', lt: 1, at: 1, ap: 'c', dl: 130, putts: 2, pt: 1, pd: [i % 3 ? 'd' : 'e', 'a'], score: i % 9 ? 4 : 5, gir: i % 9 ? 'Y' : 'S', gd: i % 9 ? null : 'b', gl: i % 9 ? null : 'F'}))})); T.render() }""")
    g = T("(() => { const t = [...document.querySelectorAll('.wcell h3')].find(h => h.textContent.startsWith('Approach by distance')).nextElementSibling, c = [...t.querySelectorAll('tbody tr')].find(r => !r.hidden).cells; return [c[2].className, c[c.length - 1].className, c[c.length - 1].textContent] })()")
    check('54 greens hit 89%: GIR and SG both green, with a ±', g[0] == 'good' and g[1] == 'good' and '±' in g[2], g)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

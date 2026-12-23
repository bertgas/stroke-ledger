"""Caddy: ball-flight model fit and validation against published wind/elevation figures, calibration, defaults, logged dispersion,
ranking, the three Caddy screens, sync/export and Sources. Needs: pip install playwright && playwright install chromium.
Usage from the repo root: python3 tests/caddy/run_tests.py ."""
import subprocess, sys, time, pathlib, json
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8741', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8741/'); pg.evaluate('localStorage.clear()'); pg.reload()
    T = lambda js: pg.evaluate(js)
    # ---------- Model vs Trackman PGA TOUR averages (the data it was fitted to) ----------
    fit = T("""() => { const T = window.__SL_TEST, M = 0.44704;
      const tour = [['D',167,10.9,2686,32,38,275],['3W',158,9.2,3655,30,43,243],['5W',152,9.4,4350,31,47,230],['HY',146,10.2,4437,29,47,225],['3i',142,10.4,4630,27,46,212],['4i',137,11.0,4836,28,48,203],['5i',132,12.1,5361,31,49,194],['6i',127,14.1,6231,30,50,183],['7i',120,16.3,7097,32,50,172],['8i',115,18.1,7998,31,50,160],['9i',109,20.4,8647,30,51,148],['PW',102,24.2,9304,29,52,136]];
      return tour.map(([c,b,la,sp,ap,ld,ca]) => { const f = T.cdFly({v: b*M, la, sp}); return [c, f.x-ca, f.apex-ap, f.land-ld] }) }""")
    worst = lambda i: max(fit, key=lambda r: abs(r[i]))
    check('Trackman fit: carry within 14 yds every club (driver worst)', all(abs(r[1]) <= 14 for r in fit), worst(1))
    check('Trackman fit: irons 4i–PW carry within 9 yds', all(abs(r[1]) <= 9 for r in fit[5:]), [r[:2] for r in fit[5:]])
    check('Trackman fit: apex within 5 yds', all(abs(r[2]) <= 5 for r in fit), worst(2))
    check('Trackman fit: land angle within 7°', all(abs(r[3]) <= 7 for r in fit), worst(3))
    # ---------- Wind: validation against published figures (model calibrated to calm carry) ----------
    w = T("""() => { const T = window.__SL_TEST, M = 0.44704, c = T.cdCal(16.3, 7097, 172, 0), f = m => T.cdFly({v: c.v, la: 16.3, sp: 7097, w: [m*M, 0]}).x - 172;
      const d = T.cdCal(10.9, 2686, 300, 0), g = m => T.cdFly({v: d.v, la: 10.9, sp: 2686, w: [m*M, 0]}).x;
      const a = T.cdCal(15.4, 5600, 145, 0), h = m => T.cdFly({v: a.v, la: 15.4, sp: 5600, w: [m*M, 0]}).x - 145;
      return {h10: f(-10), t10: f(10), h20: f(-20), t20: f(20), h30: f(-30), t30: f(30), dh: g(-20), dt: g(20), ah10: h(-10), at10: h(10), ah20: h(-20)} }""")
    check('7i 10 mph headwind ≈ −17 (Foresight) / −16 (Golf Australia)', -21 <= w['h10'] <= -14, w['h10'])
    check('7i 10 mph tailwind ≈ +13 / +15', 10 <= w['t10'] <= 17, w['t10'])
    check('7i 20 mph headwind ≈ −40 (Golf Australia)', -46 <= w['h20'] <= -35, w['h20'])
    check('7i 30 mph headwind ≈ −64 / −69', -75 <= w['h30'] <= -58, w['h30'])
    check('7i 30 mph tailwind ≈ +25 / +34', 20 <= w['t30'] <= 36, w['t30'])
    check('Headwind hurts about twice what a tailwind helps at 20 mph (Trackman)', 1.5 <= -w['h20'] / w['t20'] <= 2.6, -w['h20'] / w['t20'])
    check('300-yd drive, 20 mph: 259 head / 333 tail (documented: driver ~5% too wind-sensitive)', 236 <= w['dh'] <= 262 and 325 <= w['dt'] <= 350, (w['dh'], w['dt']))
    check('Amateur 7i (145): 10 mph headwind ≈ −10 (Rice/Broadie rule)', -13 <= w['ah10'] <= -6, w['ah10'])
    check('Amateur 7i: 20 mph headwind ≈ −20', -27 <= w['ah20'] <= -15, w['ah20'])
    # ---------- Elevation, crosswind, calibration ----------
    e = T("""() => { const T = window.__SL_TEST, c = T.cdCal(15.4, 5600, 145, 0), f = ft => T.cdFly({v: c.v, la: 15.4, sp: 5600, h: ft*0.3048});
      const k = T.cdCal(15.4, 5600, 145, 8), cw = T.cdFly({v: c.v, la: 15.4, sp: 5600, w: [0, 10*0.44704]});
      const p = T.cdCal(24, 7000, 60, 0);
      return {up: f(30).x - 145, dn: f(-30).x - 145, never: f(300), cal: c.calm.x, curve: k.calm.y, ccarry: k.calm.x, cw: cw.y, pw: p.calm.x} }""")
    check('Uphill 30 ft costs more than the ft/3 rule (10)', -20 <= e['up'] <= -11, e['up'])
    check('Downhill 30 ft gains about ft/3, less than uphill costs', 8 <= e['dn'] <= 14 and e['dn'] < -e['up'], e['dn'])
    check('A target higher than the apex is unreachable', e['never'] is None)
    check('Calibration hits the calm carry', abs(e['cal'] - 145) < 0.6, e['cal'])
    check('Curved calibration: 8 yds of curve and the carry', abs(e['curve'] - 8) < 0.6 and abs(e['ccarry'] - 145) < 0.6, (e['curve'], e['ccarry']))
    check('10 mph crosswind from the right moves a 7i 5–15 yds left', 5 <= e['cw'] <= 15, e['cw'])
    check('Short wedge calibrates', abs(e['pw'] - 60) < 0.6, e['pw'])
    # ---------- Defaults, names, hand, logged dispersion ----------
    d = T("""() => { const T = window.__SL_TEST, s = T.state; s.caddy = null; s.clubNames = {a1: '3 wood', a2: '4 Hybrid', a3: '52°', a4: 'Lob wedge', a5: '6 iron', a6: 'Mystery'};
      const ty = ['a1','a2','a3','a4','a5','a6','D','PW'].map(T.cdType);
      const car = s.bag ? null : ['D','3W','5W','HY','4i','5i','6i','7i','8i','9i','PW','GW','SW','LW'].map(k => T.cdClub(k).carry);
      s.hand = 'R'; const st = T.cdData().sh.find(x => x.id === 'dr'), cb = T.cdClub('7i'), r = T.cdPlan(cb, st).calm.y;
      s.hand = 'L'; const l = T.cdPlan(cb, st).calm.y; s.hand = 'R';
      return {ty, car, r, l, lv: T.cdClub('7i').la, d: T.cdClub('7i')} }""")
    check('Club names map to Tour rows', d['ty'] == ['3W', 'HY', 'GW', 'LW', '6i', '7i', 'D', 'PW'], d['ty'])
    check('Default carries run longest to shortest', d['car'] == sorted(d['car'], reverse=True), d['car'])
    check('Default level Cat 2: 7i carry 142, launch 15.4', d['d']['carry'] == 142 and abs(d['lv'] - 15.4) < 0.11, (d['d']['carry'], d['lv']))
    check('Righty draw curves left, lefty draw curves right', d['r'] > 5 and d['l'] < -5, (d['r'], d['l']))
    lg = T("""() => { const T = window.__SL_TEST, s = T.state;
      const mk = i => Object.assign(T.newHole(4), {done: true, fw: 'H', lie: 'F', dl: 150, ap: 'd', gir: 'Y', putts: 2, score: 4, ac: '7i', xA: [-6, 0, 6, 12][i % 4], yA: [-10, -4, 2][i % 3]});
      s.rounds = [{id: 'L1', date: '2026-11-01', course: 'C', nHoles: 18, holes: Array.from({length: 9}, (_, i) => mk(i)), cur: 9, finished: true}];
      const few = T.cdClub('7i'); s.rounds[0].holes = Array.from({length: 12}, (_, i) => mk(i)); const many = T.cdClub('7i');
      return {few: few.ds, fewN: few.logN, many: many.ds, n: many.logN, bx: many.bx, by: many.by, sx: many.sx} }""")
    check('Logged dispersion used from 8 shots', lg['fewN'] == 9 and lg['many'] == 'logged' and lg['n'] == 12, lg)
    check('Logged bias: 3 right, 4 short', abs(lg['bx'] - 3) < 0.01 and abs(lg['by'] + 4) < 0.01, lg)
    # ---------- Ranking ----------
    rk = T("""() => { const T = window.__SL_TEST, s = T.state; s.rounds = []; s.caddy = null; s.cdSit = null;
      const q = T.cdSit(); q.d = '150'; const calm = T.cdAdvise(), top = calm.list[0];
      q.av.R = {k: 'pen', y: '8'}; const pen = T.cdAdvise().list.find(o => o.k === top.k && o.s.id === top.s.id);
      q.av.R = {k: 'ok', y: ''}; q.ws = '15'; q.wc = 12; const into = T.cdAdvise();
      q.wc = 6; const down = T.cdAdvise(); q.ws = ''; q.wc = 12;
      q.eu = 'U'; q.ef = '30'; const up = T.cdAdvise(); q.eu = 'L'; q.ef = '';
      q.lie = 'D'; const deep = T.cdAdvise().list.map(o => o.cb.t); q.lie = 'F'; const fw = T.cdAdvise(), q2 = T.cdSit(); q2.d = '230'; const long = T.cdAdvise().list.map(o => o.cb.t); q2.lie = 'T'; const tee = T.cdAdvise().list.map(o => o.cb.t); q2.lie = 'F'; q2.d = '150';
      return {topAim: top.aim, topMu: top.mu, penAim: pen.aim, plIn: into.pl.all, plDn: down.pl.all, inClub: into.list[0].cb.carry, calmClub: top.cb.carry, plUp: up.pl.all, elev: up.pl.elev, deep, long, tee, n: calm.list.length,
        cost: T.cdCost(0, 6, 5, {S: {k: 'ok'}, G: {k: 'ok'}, L: {k: 'ok'}, R: {k: 'pen', y: '5'}}, 5)} }""")
    check('Calm, no trouble: aim at the target, finish near it', abs(rk['topAim']) < 0.6 and abs(rk['topMu']) <= 10, (rk['topAim'], rk['topMu']))
    check('Penalty 8 yds right: aim shifts left', rk['penAim'] < -1, rk['penAim'])
    check('15 mph into: plays longer, more club', rk['plIn'] > 160 and rk['inClub'] > rk['calmClub'], (rk['plIn'], rk['inClub'], rk['calmClub']))
    check('15 mph behind: plays shorter, by less than into adds', rk['plDn'] < 150 and 150 - rk['plDn'] < rk['plIn'] - 150, rk['plDn'])
    check('30 ft uphill: plays longer, all from elevation', rk['plUp'] > 155 and abs(rk['plUp'] - 150 - rk['elev']) < 0.01, (rk['plUp'], rk['elev']))
    check('Deep rough: no driver or fairway woods', not any(t in ('D', '3W', '5W') for t in rk['deep']), rk['deep'])
    check('Driver only from the tee', 'D' not in rk['long'] and 'D' in rk['tee'], (rk['long'][:5], rk['tee'][:5]))
    check('Cost: penalty side pushes the aim away', rk['cost']['shift'] < 0 and rk['cost']['p']['R'] < 0.2, rk['cost'])
    # ---------- Feel shot ----------
    fs = T("""() => { const T = window.__SL_TEST, s = T.state; s.rounds = []; s.caddy = null; s.cdSit = null; const q = T.cdSit(); q.d = '40';
      const a = T.cdAdvise(), f = a.feel; q.av.S = {k: 'pen', y: '6'}; const ps = T.cdAdvise().feel; q.av.S = {k: 'ok', y: ''}; q.av.G = {k: 'pen', y: '6'}; const pl = T.cdAdvise().feel;
      q.av.G = {k: 'ok', y: ''}; q.av.L = {k: 'pen', y: '4'}; const pL = T.cdAdvise().feel; q.av.L = {k: 'ok', y: ''}; q.ws = '15'; q.wc = 12; const into = T.cdAdvise().feel; q.ws = '';
      q.d = '150'; const none = T.cdAdvise().feel; q.d = '40';
      return {club: f && f.cb.t, mu: f && f.mu, short: f && f.shortest.tot, psm: ps.m, psmu: ps.mu, plm: pl.m, pLaim: pL.aim, inC: into.calmCarry, inK: into.f.carry, none} }""")
    check('40 yds (shorter than every shot type): feel shot with the shortest club', fs['club'] == 'LW' and fs['short'] > 40, fs)
    check('Feel shot finishes at the target with no trouble', abs(fs['mu']) < 1.5, fs['mu'])
    check('Penalty short: feel shot played long', fs['psm'] > 0 and fs['psmu'] > 0, (fs['psm'], fs['psmu']))
    check('Penalty long: feel shot played short', fs['plm'] < 0, fs['plm'])
    check('Penalty left: feel shot aims right', fs['pLaim'] > 0, fs['pLaim'])
    check('Into the wind: swing for a longer calm carry', fs['inC'] > fs['inK'], (fs['inC'], fs['inK']))
    check('No feel shot when a full shot type reaches', fs['none'] is None)
    # ---------- Screens ----------
    T("() => { const T = window.__SL_TEST; T.state.caddy = null; T.state.cdSit = null; T.state.hand = 'R'; T.render() }")
    pg.click('nav button[data-v=caddy]')
    body = pg.inner_text('#app')
    check('Caddy tab opens on This shot', 'Distance' in body and pg.locator('#cd-d').count() == 1 and pg.locator('nav button.on').inner_text().strip().lower() == 'caddy')
    check('Estimate warning until carries are entered', 'Some carries are estimates' in body)
    check('No options before a distance', 'Still needed: distance, lie' in pg.inner_text('#cdout')); pg.click('button[data-a=cdlie][data-v=F]')
    pg.fill('#cd-d', '150')
    check('Typing a distance shows three options without re-rendering the form', pg.locator('.cdopt').count() == 3 and pg.locator('#cd-d').evaluate('e => e === document.activeElement'))
    check('Plays-like shown', 'Plays like' in pg.inner_text('#cdout'))
    pg.fill('#cd-d', '35'); ft = pg.locator('.cdopt').first.inner_text()
    check('Short distance: first card is labelled Feel shot, then full-swing options numbered after it', 'Feel shot' in ft and '1.' in ft and (pg.locator('.cdopt').count() == 1 or '2.' in pg.locator('.cdopt').nth(1).inner_text()), ft)
    pg.fill('#cd-d', '150')
    pg.click('button[data-a=cdwc][data-v="3"]'); pg.fill('input[data-cs=ws]', '10')
    check('Wind text: 10 mph from your right, pushing left', '10 mph from your right' in pg.inner_text('#cdwt') and 'pushing left' in pg.inner_text('#cdwt'), pg.inner_text('#cdwt'))
    check('Right-to-left wind: top option aims right', 'yds right of the target' in pg.locator('.cdopt').first.inner_text(), pg.locator('.cdopt').first.inner_text())
    pg.click('button[data-a=cdav][data-v="L:pen"]')
    check('Marked side shows a yards box and trouble odds', pg.locator('input[data-cs="av:L"]').count() == 1 and 'left' in pg.locator('.cdopt').first.inner_text().split('Chance of trouble')[1].lower())
    pg.click('button[data-a=cdsl][data-v=A]')
    check('Lie-slope rule of thumb shown', 'Ball above your feet' in pg.inner_text('#cdout'))
    T("() => { window.__SL_TEST.state.cdSit.ws = ''; window.__SL_TEST.render() }")
    # My yardages
    pg.click('button[data-a=cdsub][data-v=bag]')
    pg.fill('input[data-cc="7i:c"]', '155'); pg.locator('input[data-cc="7i:c"]').dispatch_event('change'); pg.wait_for_timeout(50)
    cd = T("window.__SL_TEST.state.caddy")
    check('Carry saved and stamped', cd['cl']['7i']['c'] == 155 and cd.get('u', 0) > 0, cd.get('cl'))
    check('Carry flows into the club', T("window.__SL_TEST.cdClub('7i').carry") == 155)
    pg.fill('input[data-cc="7i:t"]', '160'); pg.locator('input[data-cc="7i:t"]').dispatch_event('change'); pg.wait_for_timeout(50)
    check('Total sets roll', T("window.__SL_TEST.cdClub('7i').roll") == 5)
    pg.fill('input[data-cc="7i:c"]', ''); pg.locator('input[data-cc="7i:c"]').dispatch_event('change'); pg.wait_for_timeout(50)
    check('Clearing returns to the estimate', 'c' not in T("window.__SL_TEST.state.caddy.cl['7i']"))
    pg.click('button[data-a=cdlv][data-v="T"]')
    check('Level Tour: 7i defaults 172 / 16.3° / 7097', T("(()=>{const c=window.__SL_TEST.cdClub('7i');return [c.carry,c.la,c.sp]})()") == [172, 16.3, 7100])
    # Shot types
    pg.click('button[data-a=cdsub][data-v=types]')
    check('Eight default shot types', pg.locator('.cdtype').count() == 8)
    pg.click('button[data-a=cdcf][data-v="0:0"]')
    check('Comfort Off hides Stock from options', T("window.__SL_TEST.cdAdvise ? (window.__SL_TEST.cdSit().d='150', window.__SL_TEST.cdAdvise().list.every(o => o.s.id !== 'st')) : false"))
    pg.click('button[data-a=cdcf][data-v="0:5"]')
    pg.click('button[data-a=cdshadd]')
    check('Add a custom shot type', pg.locator('.cdtype').count() == 9 and pg.locator('button[data-a=cdshdel]').count() == 1)
    pg.fill('#ct_8_n', 'Bump'); pg.locator('#ct_8_n').dispatch_event('change'); pg.wait_for_timeout(50)
    check('Rename custom shot', T("window.__SL_TEST.state.caddy.sh[8].n") == 'Bump')
    pg.click('button[data-a=cdshdel]')
    check('Remove custom shot', pg.locator('.cdtype').count() == 8)
    T("() => { const c = window.__SL_TEST.cdData(); c.ov.lo = {'7i': 133}; }")
    check('Per-club yardage override used for that shot', abs(T("window.__SL_TEST.cdPlan(window.__SL_TEST.cdClub('7i'), window.__SL_TEST.cdData().sh.find(x=>x.id==='lo')).calm.x") - 133) < 0.6)
    fits = T("[...document.querySelectorAll('.cdtype button[data-a=cdsh], .cdtype button[data-a=cdcf]')].every(b => b.scrollWidth <= b.clientWidth + 1)")
    check('Shape and comfort labels fit at 390px (Straight not cut off)', fits)
    check('Signed fields (carry %, launch, spin) use a keyboard with a minus key on iPhone', T("['cp','la','sp'].every(k => !document.getElementById('ct_1_'+k).hasAttribute('inputmode'))") and T("document.getElementById('ct_1_rf').getAttribute('inputmode')") == 'decimal')
    pg.click('button[data-a=cdsh][data-v="0:fd"]')
    check('Shape Fade on Stock sets 8 yds curve', T("window.__SL_TEST.state.caddy.sh[0].cv") == 8 and pg.locator('#ct_0_cv').count() == 1)
    pg.click('button[data-a=cdshreset]')
    check('Reset restores defaults', T("window.__SL_TEST.state.caddy.sh[0].sh") == 'st' and T("Object.keys(window.__SL_TEST.state.caddy.ov).length") == 0)
    # ---------- Sync / export / sources ----------
    ex = json.loads(T("window.__SL_TEST.exportText()"))
    check('Export carries caddy data', ex.get('caddy') and ex['caddy'].get('lv') == 'T')
    T("() => { const T = window.__SL_TEST; T.state.cdSit = {d:'99'}; T.act('nav','caddy') }")
    check('Older saved situation fills in missing fields', T("window.__SL_TEST.cdSit().av.L.k") == '' and T("window.__SL_TEST.cdSit().d") == '99')
    T("() => window.__SL_TEST.act('nav','bench')"); pg.click('button[data-a=nav][data-v=about]')
    ab = pg.inner_text('#app')
    check('Sources list the caddy references', all(x in ab for x in ['PGA TOUR Averages', 'R22-01', 'Bearman & Harvey', 'Lyu, Kensrud', 'Rules of Equipment, Part 4', 'Normalization feature', 'Foresight', 'Golf Australia', 'Rice', 'CaddieHQ']))
    check('Own-methods note covers the caddy', 'in the Caddy' in ab)
    pg.click('nav button[data-v=caddy]'); pg.click('button[data-a=cdsub][data-v=shot]'); pg.click('summary[data-t^="How the caddy works"]')
    pg.locator('.pop button.cite').first.click()
    check('Caddy citation jumps to Sources', T("window.__SL_TEST.state.view") == 'about' and T("window.__SL_TEST.state.srcHl") == 'cdtour')
    # ---------- − / + steppers ----------
    T("() => { const T = window.__SL_TEST; T.state.caddy = null; T.state.cdSit = null; T.state.view = 'caddy'; T.state.cdSub = 'shot'; T.cdSit().lie = 'F'; T.render() }")
    up = lambda sel: pg.locator(sel).locator('xpath=..').locator('.cdsb[data-sdir="1"]').click()
    dn = lambda sel: pg.locator(sel).locator('xpath=..').locator('.cdsb[data-sdir="-1"]').click()
    check('Every caddy number box on This shot has − / +', pg.locator('#app input[type=number]').count() == pg.locator('#app .cdnum input').count() and pg.locator('.cdnum').count() >= 2)
    up('#cd-d')
    check('Distance blank: + starts at 5', pg.input_value('#cd-d') == '5' and T("window.__SL_TEST.state.cdSit.d") == '5')
    pg.fill('#cd-d', '147'); up('#cd-d')
    check('147 + → 150 (snaps to 5s) and options refresh', pg.input_value('#cd-d') == '150' and 'Plays like' in pg.inner_text('#cdout'))
    pg.fill('#cd-d', '147'); dn('#cd-d')
    check('147 − → 145', pg.input_value('#cd-d') == '145')
    pg.fill('#cd-d', '153.5')
    check('Exact numbers can still be typed', T("window.__SL_TEST.state.cdSit.d") == '153.5')
    pg.fill('#cd-d', '0'); dn('#cd-d')
    check('Distance never goes below 0', pg.input_value('#cd-d') == '0')
    pg.click('button[data-a=cdwc][data-v="12"]'); up('input[data-cs=ws]'); up('input[data-cs=ws]')
    check('Wind + twice → 10 mph, wind text updates', pg.input_value('input[data-cs=ws]') == '10' and '10 mph' in pg.inner_text('#cdwt'))
    pg.click('button[data-a=cdsub][data-v=bag]')
    up('input[data-cc="7i:c"]')
    check('Carry blank: + steps from the estimate (142 → 145) and saves', T("window.__SL_TEST.state.caddy.cl['7i'].c") == 145, T("window.__SL_TEST.state.caddy.cl['7i']"))
    up('input[data-cc="7i:c"]')
    check('Carry + again → 150 (re-rendered box still steps)', T("window.__SL_TEST.state.caddy.cl['7i'].c") == 150)
    pg.wait_for_timeout(50); pg.locator('#cdk_7i summary').click(); up('input[data-cc="7i:sp"]'); pg.wait_for_timeout(50)
    check('Stepping inside Launch/spin keeps the section open', pg.locator('#cdk_7i').evaluate('d => d.open'))
    check('Spin steps 250 rpm', T("window.__SL_TEST.state.caddy.cl['7i'].sp") % 250 == 0 and T("window.__SL_TEST.state.caddy.cl['7i'].sp") > 5000)
    pg.click('button[data-a=cdsub][data-v=types]')
    dn('#ct_4_cp')
    check('Shot carry % steps to −10 from −6 (signed)', T("window.__SL_TEST.state.caddy.sh[4].cp") == -10)
    up('#ct_1_rf')
    check('Roll × steps 0.1 (1.25 → 1.3)', T("window.__SL_TEST.state.caddy.sh[1].rf") == 1.3)
    fit = T("[...document.querySelectorAll('.cdnum input')].every(i => i.getBoundingClientRect().width >= 44)")
    check('Every number box keeps room to read at 390px', fit)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)

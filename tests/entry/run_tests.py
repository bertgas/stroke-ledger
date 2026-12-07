"""Hole entry without a scorecard: approach result vs green in regulation, putts logic, and saving.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/entry/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8725', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8725/'); pg.evaluate('localStorage.clear()'); pg.reload()
    R = lambda: pg.evaluate("(() => { const s = window.__SL_TEST.state; return s.rounds.find(r => r.id === s.activeId) })()")
    H = lambda: (lambda r: r['holes'][r['cur']])(R())
    putts = lambda: pg.evaluate("[...document.querySelectorAll('button[data-a=putts]')].map(b => +b.dataset.v)")
    # New round, no scorecard
    pg.click('button[data-a=nav][data-v=play]'); pg.fill('#f-course', 'No Card GC'); pg.click('button[data-a=start]')
    check('No scorecard: round starts on hole 1, par 4 default', R()['cur'] == 0 and H()['par'] == 4)

    # ---- Your par 5: approach (2nd) long-left, chip on in 3, one putt for birdie ----
    pg.click('button[data-a=par][data-v="5"]'); pg.click('button[data-a=step][data-v="-1"]')
    pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=an][data-v="2"]'); pg.click('button[data-a=ap][data-v=c]')
    check('Field is labelled "Approach result", with "On green" (not "Green in regulation" / "Hit")',
          'Approach result' in pg.inner_text('body') and 'Green in regulation <' not in pg.content() and pg.locator('button[data-a=gir][data-v=Y]').inner_text() == 'On green')
    pg.click('button[data-a=gir][data-v=OL]')
    check('Long-left approach + birdie: putts can only be 0 or 1, and it picks 1', putts() == [0, 1] and H()['putts'] == 1, (putts(), H()['putts']))
    check('GIR worked out from score and putts: Yes, on in 3', 'Green in regulation: Yes' in pg.inner_text('body') and 'on in 3' in pg.inner_text('body'))
    check('No "score − putts suggests a GIR" warning any more', 'suggests a GIR' not in pg.inner_text('body'))
    # Save is blocked only by the short-game detail; message is above the button and names it
    miss = pg.inner_text('.savemiss')
    check('Save names exactly what is missing, above the button', 'chip distance' in miss and 'lie' in miss and 'first putt distance' in miss, miss)
    top = pg.evaluate("(() => { const m = document.querySelector('.savemiss'), s = document.querySelector('.scorebar'); return [m.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING ? 1 : 0, document.querySelector('.top button[data-a=save]').classList.contains('muted')] })()")
    check('...the message sits at the end of the hole, just above Score; the top Save is dimmed', top == [1, True], top)
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); y0 = pg.evaluate("scrollY")
    pg.click('button[data-a=save]'); pg.wait_for_timeout(700)
    check('Tapping Save with gaps: stays on the hole and scrolls up to the first gap', R()['cur'] == 0 and pg.evaluate("scrollY") < y0 - 200 and pg.locator('.field.pulse').count() == 1, (y0, pg.evaluate("scrollY")))
    pg.click('button[data-a=gd][data-v=b]'); pg.click('button[data-a=gl][data-v=R]')
    check('After chip distance and lie, only first putt distance is left', 'first putt distance' in pg.inner_text('.savemiss') and 'lie' not in pg.inner_text('.savemiss'))
    pg.click('button[data-a=pd][data-v="0:c"]')
    check('All filled: no missing list', pg.locator('.savemiss').count() == 0)
    pg.click('button[data-a=save]')
    check('Save moves to the next hole', R()['cur'] == 1, R()['cur'])
    h1 = pg.evaluate("window.__SL_TEST.state.rounds[0].holes[0]")
    c = pg.evaluate("(() => { const T = window.__SL_TEST, c = T.calc(T.state.rounds, 'tour'); return {gir: c.cnt.gir, scr: c.cnt.scr, ppg: c.cnt.ppg, gmY: c.gm.Y, gmOL: c.gm.OL} })()")
    check('Stats: the hole is a GIR (not a scramble), approach still recorded as long-left',
          c['gir'] == [1, 1] and c['scr'] == [0, 0] and c['ppg'] == [1, 1] and c['gmY'] == 0 and c['gmOL'] == 1, c)

    # ---- Approach on the green: putts follow exactly ----
    pg.click('button[data-a=fw][data-v=H]'); pg.click('button[data-a=an][data-v="3"]'); pg.click('button[data-a=step][data-v="1"]')
    pg.click('button[data-a=gir][data-v=Y]')
    check('Par 4, approach was the 3rd shot and finished on the green, bogey: putts must be 2', putts() == [2] and H()['putts'] == 2, (putts(), H()['putts']))
    check('...no "cannot be a green in regulation" warning', 'cannot be a green in regulation' not in pg.inner_text('body'))
    check('...and GIR shows No (on in 3 on a par 4)', 'Green in regulation: No' in pg.inner_text('body'))
    pg.click('button[data-a=save]')
    check('Hole 2 saves and moves on', R()['cur'] == 2)

    # ---- Save without short-game detail still works ----
    pg.click('button[data-a=fw][data-v=L]'); pg.click('button[data-a=gir][data-v=S]')
    pg.click('button[data-a=argskip]')
    check('"Save without short-game detail" saves and moves on', R()['cur'] == 3)

    # ---- Missing fairway / approach result ----
    m = pg.inner_text('.savemiss')
    check('Untouched par 4: Save lists fairway and approach result', 'fairway' in m and 'approach result' in m, m)
    pg.click('button[data-a=save]'); pg.wait_for_timeout(300)
    check('...and does not save', R()['cur'] == 3)
    # Exhaustive: every par / fairway / approach result / putts / filled combination either saves and advances, or names what
    # is missing AND that field is on screen (so tapping Save can always take you there).
    bad = pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state, out = [];
      for (const par of [3,4,5]) for (const fw of par===3?[null]:[null,'H','L','R','G']) for (const gir of [null,'Y','L','S','OR']) for (const putts of [0,1,2,3]) for (const filled of [false,true]) {
        if (fw==='G' && par!==4) continue;
        const h = Object.assign(T.newHole(par), {score: par + 1, fw, gir, putts, pd: Array(putts).fill(filled?'c':null)}); if (filled) Object.assign(h, {gd: 'b', gl: 'R', ap: 'c'});
        s.rounds = [{id:'x', date:'2026-12-04', course:'No Card', nHoles:18, holes:[h].concat(Array.from({length:17},()=>T.newHole(4))), cur:0, finished:false}];
        s.activeId='x'; s.view='play'; T.render();
        const miss = T.saveMissing(s.rounds[0].holes[0]), unreach = miss.filter(([id]) => { const e = document.getElementById(id); return !e || !e.getClientRects().length });
        T.act('save'); const cur = s.rounds[0].cur;
        if ((!miss.length && cur !== 1) || (miss.length && cur !== 0) || unreach.length) out.push({par, fw, gir, putts, filled, miss, cur});
      } return out }""")
    check('Every hole state: Save advances, or the missing field is on screen', not bad, bad[:3])
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

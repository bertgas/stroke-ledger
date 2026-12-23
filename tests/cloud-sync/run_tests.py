"""Browser tests for Stroke Ledger cloud sync (needs: pip install playwright && playwright install chromium).
Usage from the repo root: python3 tests/cloud-sync/run_tests.py .
Covers: app unchanged without config; real Firebase SDK loads and fails gracefully offline; full sync flow against an in-memory mock."""
import json, shutil, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(sys.argv[1]).resolve()
WORK = pathlib.Path('/tmp/sltest'); shutil.rmtree(WORK, ignore_errors=True)
DUMMY = 'window.SL_FIREBASE_CONFIG={apiKey:"AIzaTEST",authDomain:"demo-sl.firebaseapp.com",projectId:"demo-sl",appId:"1:1:web:1"};'

def site(name, config=None, mock=False):
    d = WORK / name; shutil.copytree(REPO, d, ignore=shutil.ignore_patterns('.git'))
    if config: (d / 'firebase-config.js').write_text(config)
    if mock:
        vd = d / 'vendor/firebase/13.4.0'
        (vd / 'firebase-app-compat.js').write_text(pathlib.Path(__file__).with_name('fbmock.js').read_text())
        (vd / 'firebase-auth-compat.js').write_text('')
        (vd / 'firebase-firestore-compat.js').write_text('')
    return d

dirs = {'plain': site('plain', 'window.SL_FIREBASE_CONFIG = null;'), 'real': site('real', DUMMY), 'mock': site('mock', DUMMY, mock=True)}
procs = [subprocess.Popen([sys.executable, '-m', 'http.server', str(p), '--bind', '127.0.0.1', '-d', str(d)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for p, d in zip((8701, 8702, 8703), dirs.values())]
time.sleep(1.2)
URL = {'plain': 'http://127.0.0.1:8701/', 'real': 'http://127.0.0.1:8702/', 'mock': 'http://127.0.0.1:8703/'}
results = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail and not ok else ''))

SEED = """() => {
  const T = window.__SL_TEST, s = T.state;
  const mk = (id, course, date) => { const holes = Array.from({length: 18}, () => Object.assign(T.newHole(4), {done: true, score: 5, putts: 2, fw: 'H', gir: 'M'}));
    return {id, course, date, nHoles: 18, holes, cur: 17, finished: true}; };
  s.rounds.push(mk('r1', 'Test Links', '2026-10-01'), mk('r2', 'Pine Valley Muni', '2026-10-08'));
  T.act('nav', 'hist');
}"""

def page_errors(page):
    errs = []; page.on('pageerror', lambda e: errs.append(str(e))); return errs

def hist(page):
    page.click('nav button[data-v=hist]')

def wait_text(page, text, timeout=8000):
    page.wait_for_function('t => document.body.innerText.includes(t)', arg=text, timeout=timeout)

with sync_playwright() as pw:
    br = pw.chromium.launch()

    # 1. No config: app behaves as before, no account panel, no errors.
    ctx = br.new_context(); pg = ctx.new_page(); errs = page_errors(pg)
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto(URL['plain']); pg.evaluate(SEED); pg.reload(); hist(pg)
    body = pg.inner_text('body')
    check('plain: loads without JS errors', not errs, '; '.join(errs))
    check('plain: rounds persist across reload', 'Test Links' in body and 'Pine Valley Muni' in body)
    check('plain: no account panel without config', 'Account & cloud sync' not in body)
    check('plain: original backup text kept', 'no account sync in this version' in body)
    ctx.close()

    # 2. Real Firebase SDK with a dummy project (network to Google is unavailable here).
    ctx = br.new_context(); pg = ctx.new_page(); errs = page_errors(pg)
    pg.goto(URL['real']); hist(pg)
    try:
        wait_text(pg, 'Create account', 15000); ok = True
    except Exception as e:
        ok = False
    check('real SDK: loads, initialises, reports signed-out state', ok, pg.inner_text('body')[-400:])
    check('real SDK: firebase global + persistence call did not throw', pg.evaluate('typeof firebase') == 'object' and not errs, '; '.join(errs))
    pg.fill('#a-email', 'brett@example.com'); pg.fill('#a-pass', 'secret123'); pg.click('button[data-v=signup]')
    try:
        pg.wait_for_function("() => !document.querySelector('button[data-v=signup]').disabled && /failed|connection|Sign-in/.test(document.body.innerText.split('Account & cloud sync')[1]||'')", timeout=30000)
        msg = pg.inner_text('body').split('Account & cloud sync')[1][:600]; ok = True
    except Exception:
        msg = pg.inner_text('body')[-600:]; ok = False
    check('real SDK: sign-up without network shows a readable error, app keeps working', ok, msg)
    print('   real SDK message:', [l for l in msg.splitlines() if 'connection' in l or 'failed' in l][:1])
    check('real SDK: still no uncaught errors', not errs, '; '.join(errs))
    ctx.close()

    # 3. Full sync flow against the in-memory mock.
    ctx = br.new_context(); pg = ctx.new_page(); errs = page_errors(pg)
    pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true')
    pg.goto(URL['mock']); pg.evaluate(SEED); pg.reload(); hist(pg)
    wait_text(pg, 'Create account')
    check('mock: signed-out panel offers upload of existing rounds', 'uploaded the first time you sign in' in pg.inner_text('body'))
    pg.fill('#a-email', 'bad'); pg.fill('#a-pass', '1'); pg.click('button[data-v=signup]')
    wait_text(pg, 'not valid'); check('mock: invalid email message', True)
    fp = pg.locator('button.linkbtn[data-v=reset]')
    check('mock: "Forgot password?" is a link under the password box, not in the button row', fp.count() == 1 and pg.locator('.acts button[data-v=reset]').count() == 0)
    pg.fill('#a-email', ''); fp.click(); wait_text(pg, 'Enter your email first'); check('mock: reset with no email asks for it', True)
    pg.fill('#a-email', 'nobody@example.com'); pg.locator('button.linkbtn[data-v=reset]').click(); wait_text(pg, 'No account with that email'); check('mock: reset for unknown email (enumeration protection off) says so', True)
    pg.screenshot(path='/tmp/sl_signin.png', clip={'x': 0, 'y': 0, 'width': 1280, 'height': 2000}, full_page=True)
    pg.fill('#a-email', 'brett@example.com'); pg.fill('#a-pass', 'secret123'); pg.click('button[data-v=signup]')
    wait_text(pg, 'Signed in as'); wait_text(pg, 'Synced')
    store = pg.evaluate('window.__fbMock.store')
    rk = sorted(k for k in store if '/rounds/' in k)
    check('mock: first sign-in uploads local rounds', rk == ['users/uid_brettexamplecom/rounds/r1', 'users/uid_brettexamplecom/rounds/r2'], rk)
    r1 = store.get('users/uid_brettexamplecom/rounds/r1', {})
    check('mock: round stored as JSON text with readable fields', isinstance(r1.get('j'), str) and json.loads(r1['j'])['course'] == 'Test Links' and r1.get('course') == 'Test Links', r1.keys())
    check('mock: settings document written', 'users/uid_brettexamplecom/meta/main' in store)

    # Another device adds a round: it appears here live.
    r3 = json.loads(r1['j']); r3.update(id='r3', course='Remote Ridge', date='2026-10-15', u=int(time.time()*1000))
    pg.evaluate('([p, d]) => window.__fbMock.remoteSet(p, d)', ['users/uid_brettexamplecom/rounds/r3', {'j': json.dumps(r3), 'u': r3['u'], 'course': 'Remote Ridge'}])
    wait_text(pg, 'Remote Ridge'); check('mock: round added on another device appears live', True)

    # Backup before deleting, via the Export button (also checks the in-app help renders).
    pg.click('button[data-a=export]'); backup = pg.input_value('#io')
    check('backup: export contains both rounds', '"id":"r1"' in backup and '"id":"r2"' in backup)
    pg.click('details summary'); body = pg.inner_text('body'); pg.keyboard.press('Escape')
    check('help: explanation and steps shown in History', all(t in body for t in ['Where your data is kept', 'Back up manually', 'Recover your data', 'Deleting syncs too', 'Import from file']))
    pathlib.Path('/tmp/sltest/backup.json').write_text(backup)
    # Delete a round here: removed from the cloud and recorded in settings.
    pg.click('button[data-a=del][data-v=r2]'); pg.click('button[data-a=del][data-v=r2]')
    pg.wait_for_function("() => !('users/uid_brettexamplecom/rounds/r2' in window.__fbMock.store)", timeout=8000)
    try:
        pg.wait_for_function("() => JSON.parse(window.__fbMock.store['users/uid_brettexamplecom/meta/main'].j).deleted.includes('r2')", timeout=8000); ok = True
    except Exception:
        ok = False
    check('mock: delete removes cloud copy and records tombstone', ok)

    # Offline edit: queued after 5 s, then sent when back online.
    pg.evaluate("() => { window.__fbMock.online = false; const s = window.__SL_TEST.state; s.rounds.find(r => r.id === 'r1').holes[0].score = 3; window.__SL_TEST.act('nav', 'hist'); }")
    wait_text(pg, 'will sync when back online', 12000); check('mock: offline edit shows queued status', True)
    pg.evaluate('window.__fbMock.goOnline()')
    wait_text(pg, 'Synced', 8000)
    j = json.loads(pg.evaluate("window.__fbMock.store['users/uid_brettexamplecom/rounds/r1'].j"))
    check('mock: queued edit reaches cloud when back online', j['holes'][0]['score'] == 3, j['holes'][0]['score'])

    # Sign out keeps local rounds.
    pg.click('button[data-v=signout]'); wait_text(pg, 'Create account')
    body = pg.inner_text('body')
    check('mock: sign-out keeps rounds on device', 'Test Links' in body and 'Remote Ridge' in body)
    check('mock: no uncaught errors (device 1)', not errs, '; '.join(errs))

    # Second device (fresh browser storage, same "server"): sign in pulls everything down.
    server = pg.evaluate("[localStorage.getItem('__mockStore'), localStorage.getItem('__mockUsers')]")
    ctx2 = br.new_context(); p2 = ctx2.new_page(); errs2 = page_errors(p2)
    p2.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); p2.add_init_script(f"if(!localStorage.getItem('__mockStore')){{localStorage.setItem('__mockStore', {json.dumps(server[0])});localStorage.setItem('__mockUsers', {json.dumps(server[1])});}}")
    p2.goto(URL['mock']); hist(p2); wait_text(p2, 'Create account')
    p2.fill('#a-email', 'brett@example.com'); p2.fill('#a-pass', 'wrongpass'); p2.click('button[data-v=signin]')
    wait_text(p2, 'Email or password is wrong'); check('mock: wrong password message', True)
    p2.fill('#a-pass', 'secret123'); p2.click('button[data-v=signin]')
    wait_text(p2, 'Remote Ridge'); body = p2.inner_text('body')
    check('mock: new device pulls rounds from cloud, deleted round stays deleted', 'Test Links' in body and 'Remote Ridge' in body and 'Pine Valley Muni' not in body)
    p2.set_input_files('#io-file', '/tmp/sltest/backup.json')
    p2.wait_for_function("() => (document.getElementById('io')||{}).value.startsWith('Imported 1 round')", timeout=8000); wait_text(p2, 'Pine Valley Muni')
    try:
        p2.wait_for_function("() => 'users/uid_brettexamplecom/rounds/r2' in window.__fbMock.store", timeout=8000)
    except Exception:
        print('DEBUG', p2.evaluate("({log: window.__fbMock.log.slice(-8), sync: document.getElementById('sync').textContent, deleted: window.__SL_TEST && window.__SL_TEST.state.deleted, io: document.getElementById('io') && document.getElementById('io').value.slice(0,80)})")); raise
    check('restore: Import from file brings back a deleted round and uploads it', True)
    try:
        p2.wait_for_function("() => !JSON.parse(window.__fbMock.store['users/uid_brettexamplecom/meta/main'].j).deleted.includes('r2')", timeout=8000); ok = True
    except Exception:
        ok = False
    check('restore: deletion record cleared in the cloud', ok)
    server = p2.evaluate("[localStorage.getItem('__mockStore'), localStorage.getItem('__mockUsers')]")
    check('mock: no uncaught errors (device 2)', not errs2, '; '.join(errs2))
    ctx2.close()

    # Device 1 still remembers deleting r2. On sign-in, the restored copy must win and stay in the cloud.
    pg.evaluate("([a, b]) => { localStorage.setItem('__mockStore', a); localStorage.setItem('__mockUsers', b); }", server)
    pg.reload(); hist(pg); wait_text(pg, 'Create account')
    pg.fill('#a-email', 'brett@example.com'); pg.fill('#a-pass', 'secret123'); pg.click('button[data-v=signin]')
    wait_text(pg, 'Synced'); time.sleep(1.5)
    body = pg.inner_text('body'); st = pg.evaluate('window.__fbMock.store')
    check('restore: other device keeps the restored round instead of deleting it again', 'Pine Valley Muni' in body and 'users/uid_brettexamplecom/rounds/r2' in st)
    pg.click('button[data-v=signout]'); wait_text(pg, 'Create account')

    # Different account on device 1: asks before replacing local rounds.
    dialogs = []
    pg.on('dialog', lambda d: (dialogs.append(d.message), d.accept()))
    pg.fill('#a-email', 'other@example.com'); pg.fill('#a-pass', 'secret456'); pg.click('button[data-v=signup]')
    wait_text(pg, 'Signed in as'); time.sleep(0.5)
    body = pg.inner_text('body')
    check('mock: switching account asks first', dialogs and 'different account' in dialogs[0], dialogs)
    check('mock: after confirming, other account sees only its own rounds', 'Test Links' not in body and 'No rounds yet' in body)
    store = pg.evaluate('window.__fbMock.store')
    check("mock: previous account's cloud data untouched", 'users/uid_brettexamplecom/rounds/r1' in store and not any(k.startswith('users/uid_otherexamplecom/rounds/') for k in store))
    check('mock: no uncaught errors (account switch)', not errs, '; '.join(errs))

    # Account deletion. Still signed in as other@: give it rounds, then delete with "erase this device" ticked.
    pg.evaluate(SEED); wait_text(pg, 'Synced')
    pg.wait_for_function("() => 'users/uid_otherexamplecom/rounds/r1' in window.__fbMock.store", timeout=8000)
    pg.click('button[data-v=delopen]'); wait_text(pg, 'Delete account permanently?')
    pg.click('button[data-v=delete]'); wait_text(pg, 'Enter your password to confirm')
    check('delete: asks for password before doing anything', 'users/uid_otherexamplecom/rounds/r1' in pg.evaluate('window.__fbMock.store'))
    pg.fill('#a-delpass', 'nope123'); pg.click('button[data-v=delete]'); wait_text(pg, 'Email or password is wrong')
    st = pg.evaluate('window.__fbMock.store')
    check('delete: wrong password deletes nothing and keeps syncing', 'users/uid_otherexamplecom/rounds/r1' in st and 'Signed in as' in pg.inner_text('body'))
    pg.fill('#a-delpass', 'secret456'); pg.check('#a-dellocal'); pg.click('button[data-v=delete]')
    wait_text(pg, 'Account deleted'); time.sleep(0.6)
    st = pg.evaluate('window.__fbMock.store'); body = pg.inner_text('body')
    check('delete: all cloud documents for the account removed', not any(k.startswith('users/uid_otherexamplecom/') for k in st), [k for k in st if 'other' in k])
    check("delete: other accounts' data untouched", 'users/uid_brettexamplecom/rounds/r1' in st)
    check('delete: sign-in record removed', 'other@example.com' not in pg.evaluate('window.__fbMock.users'))
    check('delete: "erase this device" empties local rounds', 'No rounds yet' in body and 'Create account' in body)
    pg.fill('#a-email', 'other@example.com'); pg.fill('#a-pass', 'secret456'); pg.click('button[data-v=signin]')
    wait_text(pg, 'Email or password is wrong'); check('delete: deleted account can no longer sign in', True)

    # Brett: connection drops mid-delete -> stops, signs out, keeps local rounds. Then delete for real, keeping local rounds.
    pg.fill('#a-email', 'brett@example.com'); pg.fill('#a-pass', 'secret123'); pg.click('button[data-v=signin]')
    wait_text(pg, 'Test Links'); wait_text(pg, 'Synced')
    pg.click('button[data-v=delopen]'); pg.fill('#a-delpass', 'secret123')
    pg.evaluate('window.__fbMock.online = false'); pg.click('button[data-v=delete]')
    wait_text(pg, 'Deletion stopped partway'); body = pg.inner_text('body')
    check('delete: interrupted delete signs out and keeps local rounds', 'Create account' in body and 'Test Links' in body)
    check('delete: interrupted delete leaves account intact', 'brett@example.com' in pg.evaluate('window.__fbMock.users'))
    pg.evaluate('window.__fbMock.online = true')
    pg.fill('#a-email', 'brett@example.com'); pg.fill('#a-pass', 'secret123'); pg.click('button[data-v=signin]'); wait_text(pg, 'Synced')
    pg.click('button[data-v=delopen]'); pg.fill('#a-delpass', 'secret123'); pg.click('button[data-v=delete]')
    wait_text(pg, 'Account deleted'); time.sleep(0.8)
    st = pg.evaluate('window.__fbMock.store'); body = pg.inner_text('body')
    check('delete: without the box ticked, rounds stay on this device', 'Test Links' in body and 'Rounds on this device were kept' in body)
    check('delete: nothing re-uploads after deletion', not any(k.startswith('users/uid_brettexamplecom/') for k in st), [k for k in st if 'brett' in k])
    pg.click('nav button[data-v=bench]'); pg.click('button[data-v=about]'); body = pg.inner_text('body')
    check('legal: Sources & legal links to privacy policy and terms', 'Privacy Policy' in body and 'Terms of Use' in body)
    check('mock: no uncaught errors (delete)', not errs, '; '.join(errs))
    ctx.close(); br.close()

for p in procs: p.terminate()
failed = [r for r in results if not r[1]]
print(f'\n{len(results) - len(failed)}/{len(results)} passed')
sys.exit(1 if failed else 0)

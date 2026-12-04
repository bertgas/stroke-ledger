"""App updates: version label, "newer version" banner, and the service worker loading the latest page on one reload
(network first) while still opening offline. Needs: pip install playwright && playwright install chromium.
Usage from the repo root: python3 tests/update/run_tests.py ."""
import re, shutil, subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
SITE = pathlib.Path('/tmp/slupd'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(REPO, SITE, ignore=shutil.ignore_patterns('.git', 'tests'))
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8726', '--bind', '127.0.0.1', '-d', str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
build = re.search(r"const BUILD='([^']+)'", (REPO / 'index.html').read_text()).group(1)
URL = 'http://127.0.0.1:8726/'
with sync_playwright() as pw:
    br = pw.chromium.launch(); ctx = br.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(2500)
    check('Version label shown in History', f'App version {build}' in (pg.click('button[data-a=nav][data-v=hist]') or pg.inner_text('body')))
    check('Same version live: no update banner', pg.locator('#upd').is_hidden())
    # The live site gets a newer build: the check (bypassing caches) sees it and offers a reload
    ctx.route('**/index.html?sl-check=*', lambda r: r.fulfill(status=200, content_type='text/html', body=(SITE / 'index.html').read_text().replace(f"const BUILD='{build}'", "const BUILD='2099-01-01.1'")))
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(800)
    check('Newer version live: banner appears when the app comes back to the screen', pg.locator('#upd').is_visible() and 'newer version' in pg.inner_text('#upd'))
    ctx.unroute('**/index.html?sl-check=*')
    # Service worker: register it (the app only registers on https), then change the live page and reload once
    pg.evaluate("navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready)"); pg.reload(); pg.wait_for_timeout(1500)
    ctl = pg.evaluate("!!navigator.serviceWorker.controller")
    check('Service worker installed and controlling the page', ctl)
    html = (SITE / 'index.html').read_text(); (SITE / 'index.html').write_text(html.replace(f"const BUILD='{build}'", "const BUILD='2099-01-02.1'"))
    pg.reload(); pg.wait_for_timeout(800)
    got = pg.evaluate("document.documentElement.outerHTML.match(/const BUILD='([^']+)'/)[1]")
    check('With the service worker: ONE reload loads the newest page (no "reopen twice")', got == '2099-01-02.1', got)
    ctx.set_offline(True); pg.reload(); pg.wait_for_timeout(800)
    check('Offline: the app still opens from the cache', 'Stroke Ledger' in pg.title() or pg.locator('nav').count() == 1)
    check('Offline: no update banner', pg.locator('#upd').is_hidden())
    ctx.set_offline(False)
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)

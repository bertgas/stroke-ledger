// Light / dark: follows the device until the toggle is used, then keeps that choice on this device (not synced).
// Loaded in <head> before anything is drawn, so a saved choice never flashes the other theme. Shared by the app and the legal pages.
(function () {
  var KEY = 'sl-theme', root = document.documentElement, mq = window.matchMedia('(prefers-color-scheme: dark)');
  function saved() { try { var v = localStorage.getItem(KEY); return v === 'dark' || v === 'light' ? v : null; } catch (e) { return null; } }
  function current() { return root.dataset.theme || (mq.matches ? 'dark' : 'light'); }
  var BG = { dark: '#000000', light: '#FFFFFF' };
  function apply(v) {
    if (v) root.dataset.theme = v; else delete root.dataset.theme;
    // A plain color on the page itself (not a CSS variable) and new theme-color tags: what iOS and other browsers read for the bar.
    var bg = BG[current()];
    root.style.colorScheme = current(); // the browser's own parts (scroll blur, pickers, scrollbars) follow the app's theme, not the device's
    root.style.backgroundColor = bg; if (document.body) document.body.style.backgroundColor = bg;
    document.querySelectorAll('meta[name=theme-color]').forEach(function (m) {
      var n = m.cloneNode(); n.content = v ? BG[v] : BG[/dark/.test(m.media) ? 'dark' : 'light']; m.replaceWith(n);
    });
  }
  // iOS 26+ ignores theme-color. It colors the strip behind the clock and battery from an element pinned to the top of the page, and once the
  // page is scrolled with none there it draws its own blur, which can keep the other theme. WebKit (LocalFrameView::fixedContainerEdges) wants
  // that element fixed or sticky, over 10px tall and at least 90% as wide as the screen, and reads its background-color, not what is painted.
  // So one is always there, on top of everything: background-clip:text paints nothing and taps pass through. Each theme change puts in a new
  // element, because changing the color of the same one may not be noticed.
  var strip = null;
  function pin() {
    if (!document.body) return;
    var s = document.createElement('div'), old = strip; strip = s;
    s.id = 'sl-strip'; s.setAttribute('aria-hidden', 'true');
    s.style.cssText = 'position:fixed;top:0;left:0;right:0;height:max(12px,env(safe-area-inset-top,0px));z-index:2147483647;pointer-events:none;-webkit-background-clip:text;background-clip:text;background-color:' + BG[current()];
    document.body.appendChild(s); if (old) old.remove();
  }
  // A 1px scroll and back also makes iOS look again.
  function resample() {
    if (!document.body) return;
    pin();
    var y = window.scrollY, d = y > 0 ? -1 : 1;
    window.scrollTo(0, y + d);
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      if (window.scrollY === y + d) window.scrollTo(0, y); // not if the person has scrolled meanwhile
    }); });
  }
  // On iPhone and iPad the strip is only sure to be read when a page opens. So there the toggle reopens the
  // page (from the copy on the device, see sw.js) and puts everything back. The app saves its place through window.slLeave, which returns
  // null when now is a bad time (something is loading, or storage is off); then only the colors change.
  var ios = 'standalone' in navigator && navigator.maxTouchPoints > 1, BACK = 'sl-back', leaving = false;
  function reopen() {
    if (!ios || leaving || window.claude) return leaving;
    try {
      var app = window.slLeave ? window.slLeave() : {};
      if (!app) return false;
      sessionStorage.setItem(BACK, JSON.stringify({ y: window.scrollY, app: app }));
      var u = new URL(location.href); u.searchParams.set('sl-theme', '1'); leaving = true; location.replace(u.href); return true;
    } catch (e) { leaving = false; return false; }
  }
  try {
    var here = new URL(location.href);
    if (here.searchParams.has('sl-theme')) {
      here.searchParams.delete('sl-theme'); history.replaceState(history.state, '', here.href);
      window.slBack = JSON.parse(sessionStorage.getItem(BACK) || 'null');
    }
    sessionStorage.removeItem(BACK);
  } catch (e) {}
  if (window.slBack) window.addEventListener('load', function () { if (!document.getElementById('app')) window.scrollTo(0, window.slBack.y); });
  apply(saved());
  document.addEventListener('DOMContentLoaded', function () { apply(saved()); pin(); });
  window.slTheme = function () {
    var v = current() === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem(KEY, v); } catch (e) {}
    apply(v);
    if (!reopen()) { resample(); setTimeout(resample, 400); }
  };
  function follow() { apply(saved()); resample(); }
  if (mq.addEventListener) mq.addEventListener('change', follow);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) follow(); }); // the device may have switched while away
  window.addEventListener('storage', function (e) { if (e.key === KEY) follow(); });
  document.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('[data-theme-toggle]')) window.slTheme(); });
})();

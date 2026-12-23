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
    root.style.backgroundColor = bg; if (document.body) document.body.style.backgroundColor = bg;
    document.querySelectorAll('meta[name=theme-color]').forEach(function (m) {
      var n = m.cloneNode(); n.content = v ? BG[v] : BG[/dark/.test(m.media) ? 'dark' : 'light']; m.replaceWith(n);
    });
  }
  // iOS 26+ ignores theme-color and tints the strip behind the clock and battery by sampling the page (its background, or whatever is
  // fixed at the top), but may not sample again when only colors change, leaving the old theme's strip (WebKit bug 301108). A layout
  // change and a scroll make it look again: for a moment, put a thin fixed strip in the new color at the top and scroll by 1px and back.
  var strip = null;
  function resample() {
    if (!document.body) return;
    if (strip) strip.remove();
    var s = strip = document.createElement('div'), y = window.scrollY, d = y > 0 ? -1 : 1;
    s.setAttribute('aria-hidden', 'true');
    s.style.cssText = 'position:fixed;top:0;left:0;right:0;height:6px;z-index:4;background-color:' + BG[current()];
    document.body.appendChild(s); window.scrollTo(0, y + d);
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      if (window.scrollY === y + d) window.scrollTo(0, y); // not if the person has scrolled meanwhile
      setTimeout(function () { s.remove(); }, 150);
    }); });
  }
  // On iPhone and iPad even that is not reliable: the strip is only sure to be read when a page opens. So there the toggle reopens the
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
  document.addEventListener('DOMContentLoaded', function () { apply(saved()); });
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

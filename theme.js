// Light / dark: follows the device until the toggle is used, then keeps that choice on this device (not synced).
// Loaded in <head> before anything is drawn, so a saved choice never flashes the other theme. Shared by the app and the legal pages.
(function () {
  var KEY = 'sl-theme', root = document.documentElement, mq = window.matchMedia('(prefers-color-scheme: dark)');
  function saved() { try { var v = localStorage.getItem(KEY); return v === 'dark' || v === 'light' ? v : null; } catch (e) { return null; } }
  function current() { return root.dataset.theme || (mq.matches ? 'dark' : 'light'); }
  function apply(v) {
    if (v) root.dataset.theme = v; else delete root.dataset.theme;
    // Browser bar color: the two media-specific tags follow the device, so a chosen theme overrides both.
    document.querySelectorAll('meta[name=theme-color]').forEach(function (m) {
      m.content = (v || (/dark/.test(m.media) ? 'dark' : 'light')) === 'dark' ? '#000000' : '#FFFFFF';
    });
  }
  apply(saved());
  window.slTheme = function () {
    var v = current() === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem(KEY, v); } catch (e) {}
    apply(v);
  };
  window.addEventListener('storage', function (e) { if (e.key === KEY) apply(saved()); });
  document.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('[data-theme-toggle]')) window.slTheme(); });
})();

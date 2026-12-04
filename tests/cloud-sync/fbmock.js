// In-memory stand-in for the Firebase compat SDK surface Stroke Ledger uses (auth + firestore), for local tests only.
(function(){
  const M = window.__fbMock = window.__fbMock || {};
  const store = M.store = JSON.parse(localStorage.getItem('__mockStore') || '{}'); // shared "server" across reloads
  const users = M.users = JSON.parse(localStorage.getItem('__mockUsers') || '{}');
  M.online = true; M.pending = []; M.log = [];
  const persist = () => { localStorage.setItem('__mockStore', JSON.stringify(store)); localStorage.setItem('__mockUsers', JSON.stringify(users)); };
  const listeners = [];
  const parentOf = p => p.split('/').slice(0, -1).join('/');
  const snap = (path, pending) => ({ id: path.split('/').pop(), exists: path in store, metadata: { hasPendingWrites: !!pending },
    data: () => store[path] === undefined ? undefined : JSON.parse(JSON.stringify(store[path])) });
  function notify(path, type, pending){
    listeners.filter(l => l.col === parentOf(path)).forEach(l => {
      const d = snap(path, pending); if (type === 'removed') d.exists = false;
      l.cb({ docChanges: () => [{ type, doc: d }], docs: [] });
    });
  }
  function apply(op){
    const existed = op.path in store;
    if (op.kind === 'set') store[op.path] = JSON.parse(JSON.stringify(op.data)); else delete store[op.path];
    persist(); M.log.push(op.kind + ' ' + op.path);
    return existed;
  }
  function write(op){
    // Local write: listeners see it immediately with pending writes; the server applies it when online.
    const existedLocally = op.path in store;
    return new Promise((res, rej) => {
      if (op.path.indexOf('/users/') === -1 && !op.path.startsWith('users/')) { rej({ code: 'permission-denied' }); return; }
      const uid = op.path.split('/')[1];
      if (!M.auth.currentUser || M.auth.currentUser.uid !== uid) { rej({ code: 'permission-denied' }); return; }
      const done = () => { apply(op); notify(op.path, op.kind === 'set' ? (existedLocally ? 'modified' : 'added') : 'removed', true); res(); };
      if (M.online) setTimeout(done, 20); else M.pending.push(done);
    });
  }
  M.goOnline = () => { M.online = true; const p = M.pending.splice(0); p.forEach(f => f()); };
  M.remoteSet = (path, data) => { const existed = apply({ kind: 'set', path, data }); notify(path, existed ? 'modified' : 'added', false); };
  M.remoteDelete = path => { apply({ kind: 'delete', path }); notify(path, 'removed', false); };

  const fs = {
    enablePersistence: () => Promise.resolve(),
    doc: path => ({
      get: () => new Promise((res, rej) => setTimeout(() => res(snap(path)), 10)),
      set: data => write({ kind: 'set', path, data }),
      delete: () => write({ kind: 'delete', path })
    }),
    collection: col => ({
      get: () => new Promise((res, rej) => M.online ? setTimeout(() => res({ docs: Object.keys(store).filter(k => parentOf(k) === col).map(k => snap(k)) }), 10) : setTimeout(() => rej({ code: 'unavailable' }), 10)),
      onSnapshot: (cb, err) => {
        const l = { col, cb }; listeners.push(l);
        setTimeout(() => cb({ docChanges: () => Object.keys(store).filter(k => parentOf(k) === col).map(k => ({ type: 'added', doc: snap(k) })) }), 5);
        return () => { const i = listeners.indexOf(l); if (i >= 0) listeners.splice(i, 1); };
      }
    })
  };
  const authCbs = [];
  // User objects carry the methods the app calls on them (reauthenticate, delete).
  const decorate = u => u && Object.assign(u, {
    providerData: [{ providerId: 'password' }],
    reauthenticateWithCredential: c => new Promise((res, rej) => { const r = users[u.email]; (r && c && c.email === u.email && c.p === r.p) ? res() : rej({ code: 'auth/invalid-credential' }); }),
    reauthenticateWithPopup: () => Promise.reject({ code: 'auth/popup-blocked' }),
    delete: () => { M.log.push('deleteUser ' + u.uid); delete users[u.email]; persist(); setUser(null); return Promise.resolve(); }
  });
  const setUser = u => { u = decorate(u); M.auth.currentUser = u; localStorage.setItem('__mockSession', u ? JSON.stringify(u) : ''); authCbs.forEach(cb => cb(u)); };
  M.auth = {
    currentUser: null,
    onAuthStateChanged: cb => { authCbs.push(cb); const s = localStorage.getItem('__mockSession'); M.auth.currentUser = s ? decorate(JSON.parse(s)) : null; setTimeout(() => cb(M.auth.currentUser), 5); },
    signInWithEmailAndPassword: (e, p) => new Promise((res, rej) => { const u = users[e]; if (!u || u.p !== p) return rej({ code: 'auth/invalid-credential' }); setUser({ uid: u.uid, email: e }); res({ user: M.auth.currentUser }); }),
    createUserWithEmailAndPassword: (e, p) => new Promise((res, rej) => {
      if (!/@/.test(e)) return rej({ code: 'auth/invalid-email' }); if ((p || '').length < 6) return rej({ code: 'auth/weak-password' });
      if (users[e]) return rej({ code: 'auth/email-already-in-use' });
      users[e] = { uid: 'uid_' + e.replace(/\W/g, ''), p }; persist(); setUser({ uid: users[e].uid, email: e }); res({ user: M.auth.currentUser }); }),
    sendPasswordResetEmail: e => users[e] ? Promise.resolve() : Promise.reject({ code: 'auth/user-not-found' }),
    signInWithPopup: () => Promise.reject({ code: 'auth/popup-blocked' }),
    signOut: () => { setUser(null); return Promise.resolve(); }
  };
  function GoogleAuthProvider(){}
  const authFn = () => M.auth; authFn.GoogleAuthProvider = GoogleAuthProvider;
  authFn.EmailAuthProvider = { credential: (email, p) => ({ email, p }) };
  window.firebase = { initializeApp: cfg => { M.config = cfg; }, firestore: () => fs, auth: authFn };
})();

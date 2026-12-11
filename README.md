# Stroke Ledger

Golf stat tracker with strokes-gained output, as a standalone web app.

- Open the GitHub Pages URL in Safari, then Share → Add to Home Screen.
- Rounds are stored in the browser on that device. With cloud sync turned on (below), they are also saved to your account.
- Works offline after the first load (service worker).
- **Caddy** tab: enter your carries, shot types and the shot in front of you (distance, lie, wind, elevation, where not to miss) and it ranks club + shot options with an aim point. Wind and elevation come from a ball-flight model fitted to Trackman's Tour averages and checked against published wind tests; sources are in Reference → Sources and `NOTICE.md`.

- **GPS distances** (optional, off by default; New round screen or the hole's Optional details → Choose): a "GPS to green" button on yards left, approach distance and chip distance. Phone location to the center of the green, with front and back, from OpenStreetMap hole and green outlines (Overpass API, cached on the device for 90 days). About ±3–5 yds: it refuses a weak fix (over ±15 yds) and never fills a distance inside 30 yds. Distances it fills are tagged `src: {field: "g"}` on the hole; typing or tapping the field by hand clears the tag.
- **Hole map** (with GPS distances on, ⌖ Map next to the hole number): the hole drawn tee to green from OpenStreetMap (fairway, tees, bunkers, water, green), you on it, green front/center/back, and a table of bunkers and water ahead with front and carry yards. Tap anywhere for the yardage to that spot and from it to the green. **Dispersion zone:** pick a club to overlay a 2-SD ellipse (inner ring 1 SD) at its carry along the hole; drag it to aim, resize it by hand, and see the estimated landing split (green / fairway / bunker / water / other). It's sized from your logged dispersion with that club (approach and tee shots) once there are 8 shots, offset by your average miss; until then from the caddy's spread for that club.
- **Published course maps** (`maps/`): the Course maps GitHub Action downloads OpenStreetMap data for the courses in `maps/courses.json` (on change, monthly, or Actions → Course maps → Run workflow) and commits it. The app loads those courses from this site first, so they don't depend on the public Overpass servers. See `maps/README.md`.
- **Map relay** (`worker/map-relay.js`, Cloudflare Workers free plan): fetches course maps from OpenStreetMap for the app, so courses not in `maps/` load even when the phone can't get an answer from the public Overpass servers. Set `MAP_RELAY` in `index.html` to its URL; empty = not used. It only answers this site, stores nothing, and tries three Overpass servers with 45 s each. Deploy: Cloudflare dashboard → Workers & Pages → Create → Start with Hello World → Deploy → Edit code → paste the file → Deploy.

## Cloud sync (optional, Firebase free plan)

With `firebase-config.js` left as `null`, nothing changes: rounds stay on the device and History → Export is the backup.

To turn sync on (about 10 minutes, once):

1. **Create the project.** Go to https://console.firebase.google.com, add a project (Google Analytics not needed). Stay on the free Spark plan.
2. **Register a web app.** Project settings → Your apps → Web (`</>`). Copy the `firebaseConfig` object into `firebase-config.js` in place of `null`.
3. **Turn on sign-in.** Build → Authentication → Get started → Sign-in method:
   - enable **Email/Password**;
   - optionally enable **Google**. On iPhone, Google sign-in can fail inside the Home Screen app; email and password always works.
4. **Allow the site.** Authentication → Settings → Authorized domains → add `bertgas.github.io`.
5. **Create the database.** Build → Firestore Database → Create database (Standard edition, production mode, a US location).
6. **Lock it down.** Firestore → Rules → replace the contents with `firestore.rules` from this repo → Publish. Without this step the database refuses every read and write.
7. Commit `firebase-config.js`, wait for GitHub Pages to update, then open the app and go to **History → Account & cloud sync**. Create an account. Rounds already on the device upload the first time you sign in.

How it works:

- Each round is one document at `users/{uid}/rounds/{roundId}`; settings (bag, courses, benchmark edits, deletions) are at `users/{uid}/meta/main`. The rules let each account read and write only its own data.
- The local copy is kept, so the app opens and records holes with no signal. Firestore's on-device queue sends the changes when the phone is back online. If the same round is edited on two devices, the newest edit wins.
- Signing out keeps the rounds on the device. Signing in to a different account on the same device asks before replacing them.
- **Delete account** (History → Account & cloud sync) asks for the password again, deletes every document under `users/{uid}/`, then the Firebase Auth user. It optionally erases the device copy too. If the connection drops partway, it signs out so local rounds don't re-upload, and the person can sign in and finish.

## Privacy, terms and licensing
- [privacy.html](privacy.html) and [terms.html](terms.html) are linked from the sign-in panel and Reference → Sources & legal. Update them if the data collected or the services used change.
- Sources and licenses: [NOTICE.md](NOTICE.md) and the in-app **Reference → Sources** tab.

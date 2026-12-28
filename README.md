# Stroke Ledger

Golf stat tracker with strokes-gained output, as a standalone web app.

- Open the GitHub Pages URL in Safari, then Share → Add to Home Screen.
- Rounds are stored in the browser on that device. With cloud sync turned on (below), they are also saved to your account.
- Works offline after the first load (service worker).
- **Caddy** tab: enter your carries, shot types and the shot in front of you (distance, lie, wind, elevation, where not to miss) and it ranks club + shot options with an aim point. Wind and elevation come from a ball-flight model fitted to Trackman's Tour averages and checked against published wind tests; sources are in Reference → Sources and `NOTICE.md`.

- **Mental game** (optional detail, off by default; turn on in New round → Hole entry or Optional details · Choose): on each shot and putt, focus (target / swing), routine (kept / skipped) and committed (yes / no), with an **All ✓** one-tap for a full-process shot. Stored on the hole as `mg` (`{T,A,G:{f,r,c}, P:[…]}`). Breakdown → **Mental game** splits strokes gained per shot by each answer and estimates **Mental SG** per 18: (SG/shot with a lapse − SG/shot with the full process) × lapse shots. **Work on → + Mental game** (off by default, synced) adds lapse lines (any lapse, swing focus, routine skipped, not committed) to Top fixes and Every slice, measured against your own good-answer shots rather than the benchmark; Track works on them.
- **GPS distances** (always on in hole entry, no setting; location is asked for on the first GPS tap): a "GPS to green" button on yards left, approach distance and chip distance. Phone location to the center of the green, with front and back, from OpenStreetMap hole and green outlines (Overpass API, cached on the device for 90 days). About ±3–5 yds: it refuses a weak fix (over ±15 yds) and never fills a distance inside 30 yds. Distances it fills are tagged `src: {field: "g"}` on the hole; typing or tapping the field by hand clears the tag.
- **Hole map** (green ⌖ GPS map button next to the hole number, always shown): the hole drawn tee to green from OpenStreetMap (fairway, tees, bunkers, water, green), you on it, green front/center/back, and a table of bunkers and water ahead with front and carry yards. Tap anywhere for a custom yardage to that spot and from it to the green (a "Tap anywhere for yardage" label sits on the map until you do; the line is white with a dark edge so it reads on the outline and satellite views). **Dispersion zone:** pick a club to overlay a 2-SD ellipse (inner ring 1 SD) at its carry along the hole; drag it to aim, resize it by hand, and see the estimated landing split (green / fairway / bunker / water / other). It's sized from your logged dispersion with that club (approach and tee shots) once there are 8 shots, always centered on the aim point, with your average miss given in words (drives log left/right only, so a tee club's depth stays the caddy's spread); until then from the caddy's spread for that club.
- **Auto-next** (All at once only; on by default, switch under Optional details · Choose and on New round): outlines the next open field in green, required or optional, in screen order from the last one you touched. When the last open field of a section is answered, the section folds and the next one opens at the top of the screen. Touching or scrolling only pauses that; it folds once you let go. A section held open only by fields Save doesn't need lists them (Not selected: club), with Ignore and close to leave them blank and move on.
- **Row tint** (`tintRows`): every row, bar and tile compared with the benchmark is tinted by direction (green ahead, red behind, none in line), whatever the sample. Certainty shows in the number: bold and colored = clear, thin and grey = not yet. A cell pointing the other way from its row's strokes gained keeps its own tint.
- **Green, red, grey numbers**: green / red = the gap is larger than its ± (95% range); grey and light, with a hollow bar = the range includes zero, too close to call, or fewer than 5 shots / holes behind it (`clsE`, `clsP` for percentages, `metCls` for the Comparison table and tiles; class `nz`). Per-18 and total figures take the same verdict as their per-shot average.
- **Enough data** (switch at the top of Analysis; synced; not on Explorer or Holes): hides rows, tiles and sections that are neither a clear gap nor precise enough to say "about level" (`LIM`, class `few`, `solidFilter`), and names what it hid.
- **Caddy next input**: same green outline and switch as Auto-next. This shot: a new distance restarts it, then it steps down the form from the last input touched. My bag: the next blank Carry.
- **Explainers** (How this works, Definitions, Sources, How the caddy works, How backups work): green buttons that open a popup over a blurred page. Any `details.how` is one unless it has an id (holds inputs) or `data-inline`. On Analysis they become a green Explain button in the section's heading row (`tidyAnalysis`), which also hides table rows with no shots and puts each Explorer filter on one sideways-scrolling row.
- **Light / dark** (`theme.js`): the half-circle button in the tab bar on every screen, in the full-screen map and on the privacy and terms pages. Follows the device until used, then keeps your choice on that device.
- **Hole yardage correction**: tap the yardage under the hole number (✎) to fix it when the printed card differs from what was pulled in. It updates the round and the saved scorecard for that tee; the original figure is kept. The hole map treats it as the source of truth for the tee: tee to green center along the hole line is made to match the card by moving the tee up or back the line (a different tee box), never by scaling. Over 120 yds apart it is flagged as a mapping problem instead. Distances from where you stand stay measured.
- **Satellite imagery** (optional, needs a Google key in `maps-config.js`; see below): Google satellite tiles under the hole map, turned so the tee is at the bottom and lined up with the OpenStreetMap outlines. Display only: yardages still come from the outlines and your phone's GPS. A **Satellite** button under the map turns it off on that device.
- **Published course maps** (`maps/`): the Course maps GitHub Action downloads OpenStreetMap data for the courses in `maps/courses.json` (on change, monthly, or Actions → Course maps → Run workflow) and commits it. The app loads those courses from this site first, so they don't depend on the public Overpass servers. See `maps/README.md`.
- **Map relay** (`worker/map-relay.js`, Cloudflare Workers free plan): fetches course maps from OpenStreetMap for the app, so courses not in `maps/` load even when the phone can't get an answer from the public Overpass servers. Set `MAP_RELAY` in `index.html` to its URL; empty = not used. It only answers this site, stores nothing, and tries three Overpass servers with 45 s each. Deploy: Cloudflare dashboard → Workers & Pages → Create → Start with Hello World → Deploy → Edit code → paste the file → Deploy.

## Satellite imagery (optional, Google Map Tiles API)

With `maps-config.js` left as `null`, the hole map is the outline map only. To add imagery (about 10 minutes, once):

1. Go to https://console.cloud.google.com, create a project and attach a billing account. Google requires one, but each Map Tiles API SKU includes 100,000 free requests a month. One hole view is roughly 15–60 tile requests, depending on hole length and zoom.
2. **APIs & Services → Library →** search **Map Tiles API → Enable**.
3. **APIs & Services → Credentials → Create credentials → API key**, then edit the key:
   - Application restrictions: **Websites**, add `https://bertgas.github.io/*`
   - API restrictions: **Restrict key → Map Tiles API**
4. Optional but recommended: **Billing → Budgets & alerts**, set a $1 budget with email alerts. Also cap **Map Tiles API → Quotas** at about 3,000 requests a day.
5. Paste the key into `maps-config.js` in place of `null` and commit. Open the app twice: the first open still uses the cached copy.

How it works: the app asks Map Tiles API for a satellite session (the token is kept on the device until it expires, about two weeks), reads the viewport info for Google's data credit and the deepest zoom with imagery, then draws only the tiles inside the map's view, at zoom 15–19. Tiles go straight from Google to the browser. The service worker doesn't cache them, and nothing is traced from them, as Google's Map Tiles API policies require. The credit ("Google Maps · imagery ©…") sits at the bottom right of the map, separate from the OpenStreetMap credit.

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

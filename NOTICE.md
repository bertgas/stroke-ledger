# Third-party notices

Stroke Ledger is independent and is not affiliated with, sponsored by, or endorsed by any organization or person named below. Names are used only to identify the source of a fact, method or dataset. The in-app **Reference → Sources** tab carries the same list with links.

## Methods and published data
1. Mark Broadie (2012). "Assessing Golfer Performance on the PGA TOUR." *Interfaces* 42(2): 146–165. https://doi.org/10.1287/inte.1120.0626 (strokes-gained method)
2. Mark Broadie (2008). "Assessing Golfer Performance Using Golfmetrics." *Science and Golf V*, 253–262.
3. Mark Broadie (2014). *Every Shot Counts*. Gotham Books. (Tour putting table and Table A-23; values hand-entered and bucket-averaged by this app)
4. PGA TOUR statistics: Putts Per Round (119), 3-Putt Avoidance (426). https://www.pgatour.com/stats
5. Golf Monthly, Tour putts per round (secondary).
6. GOLF.com, scratch golfer stats citing Jon Sherman (secondary).
7. Arccos Golf, 50% green-hit distances by handicap.
8. Golf Monthly, GIR by handicap (Arccos data, secondary).
9. MyGolfSpy, Shot Scope three-putt case study (secondary). Handicap 3-putt benchmark: derived by this app from its expected putts (Shot Scope make rates, Arccos three-putt rates by distance), checked against one figure from Lou Stagner's newsletter, Jan 31, 2025: https://newsletter.loustagnergolf.com/p/do-you-three-putt-more-than-others-at-your-skill-level
10. USGA / The R&A, Rules of Handicapping, Rule 5.2 and Definitions.
11. USGA, Rules of Handicapping Rule 1.2 (trademarks; authorization).
12. DECADE Golf (Scott Fawcett), "Five Stats Every Golfer Should Be Tracking" (vendor material). Shown in the app as "Big 5 scoring mistakes".

### Caddy (ball-flight model and validation)
13. Trackman, "PGA TOUR Averages" by club (launch, spin, apex, land angle, carry). Flight-model coefficients fitted to it; default launch and spin. Cross-checked against GolfMagic and Golf Monthly copies.
14. The R&A and USGA (2019), "Launch conditions of male and female golfers of different skill levels," report R22-01. Amateur-to-Tour ratios for default launch, spin and carry.
15. Crabill, Witherden & Jameson (2018), *Sports Engineering*, quoting Bearman & Harvey (1976), *The Aeronautical Quarterly* 27: 112–122. Drag and lift coefficient check.
16. Lyu, Kensrud, Smith & Tosaya (2018), "Aerodynamics of Golf Balls in Still Air," *Proceedings* 2(6): 238. Spin decay 4%/s.
17. The R&A / USGA, Rules of Equipment Part 4 (ball mass and size).
18. Validation only: Trackman, "Normalization feature explained"; Golf Digest (Foresight Sports GCQ wind simulations); Golf Australia (Feb 2020) wind test; GOLF.com (2019) Andrew Rice Trackman study; Golf Digest (2023) Rice/Broadie wind formula.
19. Rules of thumb shown for comparison: CaddieHQ and Livestrong on elevation and sloping lies (secondary).

### Mental game
20. Wulf, Lauterbach & Toole (1999), "The learning advantages of an external focus of attention in golf," *Research Quarterly for Exercise and Sport* 70(2): 120–126. https://doi.org/10.1080/02701367.1999.10608029
21. Wulf & Su (2007), "An external focus of attention enhances golf shot accuracy in beginners and experts," *Research Quarterly for Exercise and Sport* 78(4): 384–389. https://doi.org/10.1080/02701367.2007.10599436
Basis for the target vs swing focus question. The Mental SG lapse cost is this app's own method.

Values marked **E** in Reference → Benchmarks, and the methods listed under "This app's own methods" in Reference → Sources, are this app's own estimates.

## Data licenses
- Course data: **OpenGolf (OpenGolfAPI)**, https://courses.opengolfapi.org, built on **© OpenStreetMap contributors** (https://www.openstreetmap.org/copyright). Available under the **Open Database License (ODbL) v1.0**: https://opendatacommons.org/licenses/odbl/1-0/
- GPS distances (optional): golf hole lines and green outlines from **© OpenStreetMap contributors**, read through the Overpass API (https://overpass-api.de) and cached on the device. Available under the **ODbL v1.0**.
  - Satellite imagery under the hole map (optional, only when a key is set in `maps-config.js`): **Google Maps Platform, Map Tiles API** (2D satellite tiles), Google LLC, under the Google Maps Platform Terms of Service (https://cloud.google.com/maps-platform/terms) and Map Tiles API policies (https://developers.google.com/maps/documentation/tile/policies). For display only: not cached, traced or used for any distance. Google Maps credit and data attribution are shown on the map.
  - Course maps published in `maps/` are extracts of OpenStreetMap data and remain under the ODbL v1.0 (see `maps/README.md`).
  - If this app ever publishes a shared course database derived from this data, ODbL share-alike terms apply to that database.

## Software
- Firebase JavaScript SDK 13.4.0 (app, auth and firestore compat builds), © Google LLC, Apache License 2.0. Copied unmodified into `vendor/firebase/13.4.0/` with the license text.

## Cloud sync and personal data
- If cloud sync is turned on, sign-in email addresses and round data are stored in the app owner's Google Firebase project (Firebase Authentication and Cloud Firestore).

## Fonts
- Bricolage Grotesque, © 2022 The Bricolage Grotesque Project Authors, SIL Open Font License 1.1.
- Instrument Sans, © 2022 The Instrument Sans Project Authors, SIL Open Font License 1.1.

## Trademarks
World Handicap System™, WHS™, Handicap Index®, Score Differential™, Low Handicap Index™, Course Handicap™, Playing Handicap™, Course Rating™, Course Rating System™, SLOPE®, Bogey Rating™ and Slope Rating™ are trademarks or service marks owned or licensed by the USGA and The R&A. GHIN® is a trademark of the USGA. PGA TOUR and ShotLink are trademarks of PGA TOUR, Inc. Trackman is a trademark of Trackman A/S. All other names are trademarks of their respective owners.

## Handicap notice
The app's handicap figure is an unofficial estimate, not a Handicap Index®. Only an authorized golf association can issue a Handicap Index®, Course Rating™ or Slope Rating™.

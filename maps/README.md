# Course maps

`courses.json` lists the courses whose maps are published with the app. The **Course maps** GitHub Action
(`.github/workflows/course-maps.yml`) downloads each one from OpenStreetMap and writes `<slug>.json` plus `index.json`.
The app loads a course from here when the round's course, or your position, is within 2 km of an entry; otherwise it asks
the public Overpass servers.

To add a course: add `{"name": "...", "q": "Full club name, City, State"}` to `courses.json` and commit. To refresh after
editing a course in FairwayMapper or another OSM editor: Actions → Course maps → Run workflow (it also runs monthly).

Data © OpenStreetMap contributors, available under the Open Database License (ODbL) 1.0:
https://www.openstreetmap.org/copyright

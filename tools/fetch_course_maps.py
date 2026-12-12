"""Download OpenStreetMap golf data for the courses in maps/courses.json and publish it with the app.

Runs in GitHub Actions (see .github/workflows/course-maps.yml). For each course: find it on Nominatim (unless maps/index.json
already has its location, or courses.json gives lat/lon), then ask Overpass for the same data the app asks for live (golf holes,
greens, fairways, tees, bunkers, water hazards and pond outlines within 2 km, clipped to a 4 km box). Writes maps/<slug>.json
(raw Overpass JSON) and maps/index.json. Data: (c) OpenStreetMap contributors, ODbL 1.0.
Usage from the repo root: python3 tools/fetch_course_maps.py"""
import json, math, pathlib, re, sys, time, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
MAPS = ROOT / 'maps'
UA = 'StrokeLedger/1.0 (golf stat tracker; strokeledger@gmail.com)'
OVPS = ['https://overpass-api.de/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.private.coffee/api/interpreter']
R = 2000

def get(url, data=None, timeout=90):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))

def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def locate(q):
    L = get('https://nominatim.openstreetmap.org/search?format=jsonv2&limit=8&q=' + urllib.parse.quote(q), timeout=30)
    time.sleep(1.1)  # Nominatim usage policy: at most one request per second
    for e in L:
        if e.get('type') == 'golf_course' or (e.get('category') == 'leisure' and 'golf' in (e.get('display_name') or '').lower()):
            return round(float(e['lat']), 5), round(float(e['lon']), 5)
    return None

def query(lat, lon):
    c = (round(lat, 3), round(lon, 3)); dl = R / 111195; dn = dl / math.cos(math.radians(c[0]))
    A = f'(around:{R},{c[0]:.3f},{c[1]:.3f})'; bb = ','.join(f'{x:.4f}' for x in (c[0] - dl, c[1] - dn, c[0] + dl, c[1] + dn))
    q = f'[out:json][timeout:120];(way["golf"~"^(hole|green|bunker|fairway|tee|water_hazard|lateral_water_hazard)$"]{A};way["natural"="water"]{A};);out geom({bb});'
    errs = []
    for attempt in range(2):
        for url in OVPS:
            try:
                j = get(url, data=urllib.parse.urlencode({'data': q}).encode(), timeout=150)
                if not isinstance(j, dict) or 'elements' not in j: raise RuntimeError('not map data')
                return j, url
            except Exception as e:
                errs.append(f'{url}: {e}'); time.sleep(5)
    raise RuntimeError('; '.join(errs))

def main():
    courses = json.loads((MAPS / 'courses.json').read_text())
    idx_path = MAPS / 'index.json'
    old = {e['slug']: e for e in (json.loads(idx_path.read_text()) if idx_path.exists() else [])}
    out, failed = [], []
    for c in courses:
        name = c['name']; s = slug(name); prev = old.get(s, {})
        loc = (c['lat'], c['lon']) if 'lat' in c and 'lon' in c else ((prev['lat'], prev['lon']) if 'lat' in prev else locate(c.get('q') or name))
        if not loc:
            print(f'NOT FOUND on Nominatim: {name}'); failed.append(name)
            if prev: out.append(prev)
            continue
        try:
            j, src = query(*loc)
        except Exception as e:
            print(f'OVERPASS FAILED {name}: {e}'); failed.append(name)
            if prev: out.append(prev)
            continue
        els = [{k: v for k, v in e.items() if k in ('type', 'id', 'tags', 'geometry', 'members')} for e in j.get('elements', [])]
        holes = sorted({int(e['tags']['ref']) for e in els if e.get('tags', {}).get('golf') == 'hole' and str(e['tags'].get('ref', '')).isdigit()})
        (MAPS / f'{s}.json').write_text(json.dumps({'elements': els}, separators=(',', ':')))
        out.append({'slug': s, 'name': name, 'lat': loc[0], 'lon': loc[1], 'file': f'{s}.json', 'holes': holes, 'features': len(els), 't': time.strftime('%Y-%m-%d')})
        print(f'{name}: {loc} · {len(els)} features · holes {holes} · via {src}')
    idx_path.write_text(json.dumps(out, indent=1) + '\n')
    if failed: print('Failed:', ', '.join(failed))
    return 1 if failed and not out else 0

if __name__ == '__main__':
    sys.exit(main())

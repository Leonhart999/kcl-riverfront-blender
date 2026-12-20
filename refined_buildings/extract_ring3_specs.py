"""Extract the next 18 buildings; pass --ring 4 or higher for subsequent rings."""
import argparse
from pathlib import Path
from math import cos, hypot, radians, sin
import json, sys, zipfile
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'versions'
OUT_DIR = ROOT / 'refined_buildings' / 'specs'
OUT_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(CACHE / 'geo256_lib'))
import shapely as sh
from shapely import Polygon, LineString, Point

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--ring', type=int, default=3)
ring = parser.parse_args().ring
manifest_path = OUT_DIR / 'manifest.json'
ring_path = OUT_DIR / f'manifest_ring{ring}.json'
manifest = json.loads(manifest_path.read_text(encoding='utf8'))
start_rank = 18 * (ring - 1) + 1
if ring_path.exists():
    saved = json.loads(ring_path.read_text(encoding='utf8'))
    if len(saved) != 18 or saved != manifest[start_rank-1:start_rank+17]:
        raise ValueError(f'Check inconsistent {ring_path.name} before rebuilding')
    print(f'Ring {ring} already extracted, leaving all ranks unchanged.')
    sys.exit(0)
if ring < 3 or [row['rank'] for row in manifest] != list(range(1, start_rank)):
    parser.error('The requested ring must immediately follow the last complete ring.')

# Exact terrain model matching updated prepare_district.py
lidar = np.load(CACHE / 'height256/ea_lidar_1m.npz')
xs, ys = lidar['x'], lidar['y']
x0, y0 = xs[0], ys[0]
surface = lidar['surface']
dtm = lidar['ground']
idx = ndimage.distance_transform_edt(~np.isfinite(dtm), return_indices=True, return_distances=False)
zmap = ndimage.gaussian_filter(np.clip(dtm[tuple(idx)] - 1.35, 3.12, 38), 4)
X, Y = xs[None, :], ys[:, None]

def ease(x):
    a = np.clip(x, 0, 1)
    return a * a * (3 - 2 * a)

def blend(x1, y1, x2, y2, z, pad):
    k = ease(1 - np.maximum(np.maximum(x1 - X, X - x2), np.maximum(y1 - Y, Y - y2)) / pad)
    zmap[:] += k * (z - zmap)

blend(-320, -640, 255, -340, 3.16, 45)
blend(-240, -100, 247, -14, 2.86, 21)
blend(-171, -12, 58, 121, 2.4, 8)
blend(-175, 124, 165, 195, 12.01, 28)
blend(155, 152, 205, 196, 13.62, 18)
blend(205, 152, 352, 207, 13.62 - np.clip((X - 190) / 155, 0, 1) * 2.15, 16)
blend(55, 0, 183, 139, 2.95 + np.clip(Y / 143, 0, 1) * 9.1, 14)
blend(-204, -13, -157, 98, 2.82, 10)
blend(-176, 5, -159, 112, 11.8, 11)
blend(-112, -520, -90, -353, 3.07, 10)
blend(-195, 120, -132, 186, 12.42, 18)

def grade(x, y):
    i = min(len(xs) - 2, max(0, int(x - x0)))
    j = min(len(ys) - 2, max(0, int(y - y0)))
    u = max(0.0, min(1.0, x - x0 - i))
    v = max(0.0, min(1.0, y - y0 - j))
    return float((zmap[j, i] * (1 - u) + zmap[j, i + 1] * u) * (1 - v) + (zmap[j + 1, i] * (1 - u) + zmap[j + 1, i + 1] * u) * v)

def lidar_heights(p):
    a, b, c, d = p.bounds
    i, j = np.searchsorted(xs, [a, c])
    k, l = np.searchsorted(ys, [b, d])
    sel = sh.contains_xy(p, xs[None, i:j], ys[k:l, None])
    vals = surface[k:l, i:j][sel]
    return vals[np.isfinite(vals)] - 1.35

def building_shell(vertices, faces):
    # prepare_district.facade emits the outer wall loop before panel details.
    points = []
    for face in faces:
        if len(face) != 4:
            break
        a, b, c, d = (vertices[i] for i in face)
        if a[:2] != d[:2] or b[:2] != c[:2] or (points and a[:2] != points[-1]):
            break
        if not points:
            points.append(a[:2])
        points.append(b[:2])
        if points[-1] == points[0]:
            return Polygon(points)
    return None

raw = json.loads((CACHE / 'site256.json').read_text(encoding='utf8'))
osm_tags = {}
osm_polys = {}
streets = []
for kind, oid, t, g in raw:
    if kind == 'l' and t.get('highway') and t.get('name') and len(g) > 1:
        streets.append((t['name'], LineString(g)))
    elif kind not in ('n', 'l'):
        polys = [sh.orient_polygons(Polygon(r[0], r[1:]).buffer(0)) for r in g]
        polys = [p for p in polys if not p.is_empty and p.area > 0.5]
        osm_tags[str(oid)] = t
        osm_polys[str(oid)] = polys

old = sh.union_all([Polygon(r).buffer(0) for r in json.loads((CACHE / 'roofs256.json').read_text())]).buffer(0.55)

KX, KY = 35.0, 75.0
ang_rad = radians(23.73)
ca, sa = cos(ang_rad), sin(ang_rad)
def xy_to_latlon(x, y):
    dx, dy = x - 21.47, y - 80.15
    E = dx * ca - dy * sa
    N = dx * sa + dy * ca
    return round(N / 111250.0 + 51.5115, 6), round(E / 69448.0 - 0.1163, 6)

existing_ids = {p.stem.replace('bldg_', '') for p in (ROOT / 'refined_buildings').glob('bldg_*.py')}
manifest_ids = {str(m['osm_id']) for m in manifest}
base_zip = CACHE / 'district256_before_refined.zip'
if not base_zip.exists():
    base_zip = CACHE / 'district256.zip'
items = []
with zipfile.ZipFile(base_zip) as zf:
    for name in zf.namelist():
        if not name.startswith('mesh/'):
            continue
        label, v, f, ids, mats = json.loads(zf.read(name))
        if not label.startswith('10 London | '):
            continue
        oid = label.split(' | ')[1].split(' ')[0]
        if oid in existing_ids or oid in manifest_ids:
            continue
        vxs = [p[0] for p in v]; vys = [p[1] for p in v]; vzs = [p[2] for p in v]
        cx, cy = (min(vxs) + max(vxs)) / 2, (min(vys) + max(vys)) / 2
        dist = hypot(cx - KX, cy - KY)
        items.append((dist, oid, label, cx, cy, min(vzs), max(vzs), name, len(f)))

batch = sorted(items)[:18]
batch_ids = {item[1] for item in batch}
if len(batch_ids) != 18:
    raise ValueError('Expected 18 distinct unrefined mesh IDs')

# Keep the already-clipped R256 foundation for nested or overlapping OSM lots.
# In particular, 196657751 is a narrow infill beside 196657749, not a second full terrace.
with zipfile.ZipFile(base_zip) as zf:
    for _, oid, _, _, _, _, _, key, _ in batch:
        _, v, f, _, _ = json.loads(zf.read(key))
        shell = building_shell(v, f)
        bounds = sh.union_all(osm_polys[oid])
        if (shell is not None and shell.is_valid and shell.area < bounds.area * .98
                and shell.difference(bounds.buffer(.15)).area < .01
                and bounds.difference(shell).intersection(old).area < .01):
            osm_polys[oid] = [shell]
all_bldg_polys = [(bid, p) for bid, tags in osm_tags.items()
                  if tags.get('building') not in ('no', None, 'boat', 'ship')
                  for p in osm_polys[bid]]
street_tree = sh.STRtree([line for _, line in streets])
batch_manifest = []
specs = {}
for offset, (dist, oid, label, cx, cy, z0, z1, zkey, orig_faces) in enumerate(batch):
    rank = start_rank + offset
    polys = osm_polys.get(oid, [])
    processed = []
    for p in polys:
        if old.intersects(p):
            cov = p.intersection(old).area / p.area
            if cov > 0.01 and cov <= 0.55:
                p = p.difference(old.buffer(0.08))
        if int(oid) in (183993052, 148523746, 161487163):
            p = p.buffer(-0.45)
        if p.is_empty:
            continue
        sub = [p] if p.geom_type == 'Polygon' else [g for g in p.geoms if g.geom_type == 'Polygon']
        for sp in sub:
            sp = sh.orient_polygons(sp.simplify(0.08, preserve_topology=True))
            if sp.area >= 1.5:
                processed.append(sp)

    others = [p for boid, p in all_bldg_polys if boid != oid and p.distance(Point(cx, cy)) < 120]
    others_u = sh.union_all(others) if others else Polygon()
    sh.prepare(others_u)

    poly_specs = []
    all_gz = []
    all_lidar = []
    for sp in processed:
        vals = lidar_heights(sp)
        if vals.size:
            all_lidar.append(vals)
        ext = list(sp.exterior.coords)
        ints = [list(r.coords) for r in sp.interiors]
        edges = []
        for a, b in zip(ext, ext[1:]):
            L = hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.15:
                continue
            dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, ny = dy, -dx
            mx, my = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            probe_x, probe_y = mx + nx * 0.55, my + ny * 0.55
            is_party = bool(sh.contains_xy(others_u, probe_x, probe_y) or sh.contains_xy(old, probe_x, probe_y))
            pt_m = Point(mx, my)
            near_st, street_line = streets[street_tree.nearest(pt_m)]
            min_sd = street_line.distance(pt_m)
            g0, g1 = grade(a[0], a[1]), grade(b[0], b[1])
            all_gz.extend([g0, g1])
            edges.append({
                'p0': [round(a[0], 3), round(a[1], 3)],
                'p1': [round(b[0], 3), round(b[1], 3)],
                'length': round(L, 3),
                'dir': [round(dx, 5), round(dy, 5)],
                'normal': [round(nx, 5), round(ny, 5)],
                'is_party_wall': is_party,
                'nearest_street': near_st if min_sd < 35 else '',
                'street_dist': round(min_sd, 2),
                'z_ground_0': round(g0, 3),
                'z_ground_1': round(g1, 3),
            })
        poly_specs.append({
            'area': round(sp.area, 2),
            'exterior': [[round(p[0], 3), round(p[1], 3)] for p in ext],
            'interiors': [[[round(p[0], 3), round(p[1], 3)] for p in r] for r in ints],
            'edges': edges,
        })

    lidar_cat = np.concatenate(all_lidar) if all_lidar else np.array([])
    lat, lon = xy_to_latlon(cx, cy)
    pt = Point(cx, cy)
    near_streets = sorted(set(sn for sn, sl in streets if sl.distance(pt) < 45))[:6]

    spec = {
        'rank': rank,
        'osm_id': oid,
        'label': label,
        'zip_key': zkey,
        'dist_from_kcl_m': round(dist, 1),
        'center_xy': [round(cx, 2), round(cy, 2)],
        'lat_lon': [lat, lon],
        'osm_tags': osm_tags.get(oid, {}),
        'nearby_streets': near_streets,
        'orig_faces': orig_faces,
        'z_current_min': round(z0, 2),
        'z_current_max': round(z1, 2),
        'z_ground_min': round(min(all_gz), 2) if all_gz else round(z0, 2),
        'z_ground_max': round(max(all_gz), 2) if all_gz else round(z0, 2),
        'z_ground_avg': round(sum(all_gz) / len(all_gz), 2) if all_gz else round(z0, 2),
        'lidar_p50': round(float(np.percentile(lidar_cat, 50)), 2) if lidar_cat.size else None,
        'lidar_p75': round(float(np.percentile(lidar_cat, 75)), 2) if lidar_cat.size else None,
        'lidar_p95': round(float(np.percentile(lidar_cat, 95)), 2) if lidar_cat.size else None,
        'polygons': poly_specs,
    }
    if not poly_specs:
        raise ValueError(f'No usable footprint for {oid}')
    specs[oid] = spec
    entry = {
        'rank': rank,
        'osm_id': oid,
        'label': label,
        'lat_lon': [lat, lon],
        'nearby_streets': near_streets,
        'z_ground_min': spec['z_ground_min'],
        'z_ground_max': spec['z_ground_max'],
        'z_current_max': spec['z_current_max'],
        'lidar_p75': spec['lidar_p75'],
        'total_area': round(sum(p['area'] for p in poly_specs), 1),
    }
    batch_manifest.append(entry)
    manifest.append(entry)

lots = {oid: sh.union_all([Polygon(p['exterior'], p['interiors']) for p in spec['polygons']])
        for oid, spec in specs.items()}
for oid, lot in lots.items():
    for other, q in lots.items():
        if oid < other and lot.intersection(q).area > .15:
            raise ValueError(f'Overlapping footprints: {oid}, {other}')
for oid, spec in specs.items():
    (OUT_DIR / f'{oid}.json').write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding='utf8')
ring_path.write_text(json.dumps(batch_manifest, indent=2, ensure_ascii=False), encoding='utf8')
manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf8')
print(f"Extracted {len(batch_manifest)} Ring-{ring} building specs (total manifest: {len(manifest)})")
for m in batch_manifest:
    print(f"  #{m['rank']:2d} OSM={m['osm_id']:>10s} | area={m['total_area']:6.1f}m2 | z_g=[{m['z_ground_min']:.2f},{m['z_ground_max']:.2f}] top={m['z_current_max']:.2f} lidar75={m['lidar_p75']} | {m['label']} | streets={m['nearby_streets']}")

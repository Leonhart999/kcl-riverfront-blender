"""Validate a single refined building module refined_buildings/bldg_<OSM_ID>.py."""
from pathlib import Path
import importlib.util, json, sys
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'versions' / 'geo256_lib'))
from refined_buildings.common import VALID_MATERIALS

def validated_mesh(osm_id: str) -> tuple[dict, list]:
    spec_path = ROOT / 'refined_buildings' / 'specs' / f'{osm_id}.json'
    mod_path = ROOT / 'refined_buildings' / f'bldg_{osm_id}.py'
    if not spec_path.exists():
        raise FileNotFoundError(f"Spec not found: {spec_path}")
    if not mod_path.exists():
        raise FileNotFoundError(f"Module not found: {mod_path}")

    spec = json.loads(spec_path.read_text(encoding='utf8'))
    mod_spec = importlib.util.spec_from_file_location(f'bldg_{osm_id}', mod_path)
    mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(mod)

    payload = mod.build_refined(spec)
    assert isinstance(payload, list) and len(payload) == 5, "build_refined(spec) must return [label, vertices, faces, material_indices, palette]"
    label, verts, faces, mat_ids, palette = payload
    assert label == spec['label'] and label.startswith(f'10 London | {osm_id} '), f'Unexpected building label: {label}'
    v = np.asarray(verts, dtype=float)
    assert v.ndim == 2 and v.shape[1] == 3 and len(v) >= 20, f"Invalid vertices shape: {v.shape}"
    assert np.all(np.isfinite(v)), "Vertices contain NaN or Inf"
    assert len(faces) >= 40, f"Too few faces ({len(faces)}) for a refined building"
    assert len(mat_ids) == len(faces), f"mat_ids ({len(mat_ids)}) != faces ({len(faces)})"
    for m in palette:
        assert m in VALID_MATERIALS, f"Invalid material '{m}'"
    max_v = len(v) - 1
    for fi, face in enumerate(faces):
        assert len(face) >= 3, f"Degenerate face {fi}"
        for vi in face:
            assert 0 <= vi <= max_v, f"Face {fi} vertex index {vi} out of range [0, {max_v}]"
    for mi in mat_ids:
        assert 0 <= mi < len(palette), f"Material index {mi} out of range"

    # Bounds check against footprint + generous 3.0m overhang margin
    all_pts = [pt for p in spec['polygons'] for pt in p['exterior']]
    fx0 = min(p[0] for p in all_pts); fx1 = max(p[0] for p in all_pts)
    fy0 = min(p[1] for p in all_pts); fy1 = max(p[1] for p in all_pts)
    vx0, vy0, vz0 = v.min(axis=0)
    vx1, vy1, vz1 = v.max(axis=0)
    margin = 3.5
    assert vx0 >= fx0 - margin and vx1 <= fx1 + margin, f"X bounds [{vx0:.1f},{vx1:.1f}] exceed footprint [{fx0:.1f},{fx1:.1f}]"
    assert vy0 >= fy0 - margin and vy1 <= fy1 + margin, f"Y bounds [{vy0:.1f},{vy1:.1f}] exceed footprint [{fy0:.1f},{fy1:.1f}]"
    assert vz0 <= spec['z_ground_min'] + 0.5, f"Building base z={vz0:.2f} floats above ground z_ground_min={spec['z_ground_min']:.2f}"
    assert vz1 >= spec['z_ground_max'] + 4.0, f"Building top z={vz1:.2f} too low"

    # 从第四圈起按真实地块而非矩形包围盒限制悬挑，凹形地块也要检查。
    if spec['rank'] >= 55:
        import shapely as sh
        lot = sh.union_all([sh.Polygon(p['exterior'], p['interiors']) for p in spec['polygons']])
        allowed = lot.buffer(3.001, quad_segs=48)
        sh.prepare(allowed)
        assert sh.intersects_xy(allowed, v[:, 0], v[:, 1]).all(), f'{osm_id}: overhang exceeds 3 m'
        assert vz0 <= spec['z_ground_min'] - 1.49, f'{osm_id}: foundation too shallow'

    info = {
        'osm_id': osm_id,
        'label': label,
        'vertices': int(len(v)),
        'faces': int(len(faces)),
        'materials': palette,
        'z_range': [round(float(vz0), 2), round(float(vz1), 2)],
        'xy_size': [round(float(vx1 - vx0), 2), round(float(vy1 - vy0), 2)],
    }
    print(f"OK {osm_id}: {info['faces']} faces, {info['vertices']} verts, z={info['z_range']}, mats={len(palette)} {palette}")
    return info, payload


def validate(osm_id: str) -> dict:
    return validated_mesh(osm_id)[0]


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python refined_buildings/test_building.py <OSM_ID>")
        sys.exit(1)
    validate(sys.argv[1])
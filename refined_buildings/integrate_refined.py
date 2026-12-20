"""Replace the district's proxy buildings with the complete, validated manifest."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'versions'
REFINED = ROOT / 'refined_buildings'
sys.path.insert(0, str(ROOT))
from refined_buildings.test_building import validated_mesh


def main():
    manifest = json.loads((REFINED / 'specs/manifest.json').read_text(encoding='utf8'))
    ranks = {str(e['osm_id']): e['rank'] for e in manifest}
    if not ranks or len(ranks) != len(manifest) or sorted(ranks.values()) != list(range(1, len(manifest) + 1)):
        raise ValueError('Empty or inconsistent building manifest')
    missing = [oid for oid in ranks if not (REFINED / f'bldg_{oid}.py').is_file()]
    if missing:
        raise FileNotFoundError(f'Missing modules: {missing}. District unchanged.')

    zip_path = CACHE / 'district256.zip'
    backup_path = CACHE / 'district256_before_refined.zip'
    # 每次重建底包后自动更新基线，避免新道路被过期备份覆盖。
    with zipfile.ZipFile(zip_path) as current:
        is_base = not json.loads(current.read('stats.json')).get('refined_buildings')
    if is_base:
        shutil.copy2(zip_path, backup_path)
    elif not backup_path.exists():
        raise FileNotFoundError('Rebuild the unrefined base with prepare_district.py first')

    summary = {}
    total_faces = 0
    with tempfile.TemporaryDirectory(dir=CACHE) as work:
        tmp_zip = Path(work) / zip_path.name
        with zipfile.ZipFile(backup_path) as zin, zipfile.ZipFile(tmp_zip, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as zout:
            stats = json.loads(zin.read('stats.json'))
            if stats.get('refined_buildings'):
                raise ValueError('Expected a clean base archive')
            for name in zin.namelist():
                if name == 'stats.json':
                    continue
                raw = zin.read(name)
                if name.startswith('mesh/'):
                    data = json.loads(raw)
                    label = data[0]
                    if label.startswith('10 London | '):
                        oid = label.split(' | ')[1].split(' ')[0]
                        if oid in ranks:
                            if oid in summary:
                                raise ValueError(f'Duplicate district mesh: {oid}')
                            info, data = validated_mesh(oid)
                            if label != data[0]:
                                raise ValueError(f'Wrong district mesh: {label} vs {data[0]}')
                            summary[oid] = info
                            raw = json.dumps(data, separators=(',', ':'), allow_nan=False).encode()
                    total_faces += len(data[2])
                zout.writestr(name, raw)
            if ranks.keys() != summary.keys():
                raise ValueError(f'Missing district meshes: {ranks.keys() - summary.keys()}')
            stats.update(faces=total_faces, refined_buildings=len(summary))
            zout.writestr('stats.json', json.dumps(stats))
        with zipfile.ZipFile(tmp_zip) as patched:
            bad = patched.testzip()
            if bad:
                raise ValueError(f'Corrupted member: {bad}')
        tmp_zip.replace(zip_path)
    report_path = REFINED / 'integration_report.json'
    report_path.write_text(json.dumps({
        'replaced_count': len(summary),
        'total_faces': total_faces,
        'buildings': [summary[str(entry['osm_id'])] for entry in manifest],
    }, indent=2, ensure_ascii=False), encoding='utf8')
    print(f'SUCCESS: Patched {len(summary)}/{len(manifest)} refined buildings into {zip_path} (total faces: {total_faces})')


if __name__ == '__main__':
    main()

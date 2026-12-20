"""Shared selection for the R255a2 district extension; leave source scenes intact."""
from pathlib import Path
import json
import bpy

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'versions'

def include(o):
    if o.type not in {'MESH','FONT','CURVE'} or o.hide_render:
        return False
    return not o.name.startswith((
        'Context proxy /', 'R14 West | Embankment contiguous', 'R14 West | Belvedere',
        'N11 | base.001','South district backing only', 'R14 | Temple gardens · Cathedral',
        'R253_', 'R255a2 |', 'Atmosphere |', 'N11 | ashlar.002','N11 | roof.002',
        'N11 | trim.002','N11 | glass.001','N11 | brick.002',
    ))

if __name__ == '__main__':
    shells=[]
    caps=[]
    tree_cells=set()
    deck_block_cells=set()
    clement_z={}
    TREE_KW=('tree','plane','bark','crown','winter','shrub','foliage','silhouettes','hedge','bush','tufts')
    BLOCK_DECK_KW=('r14 | gallery','r12 | theatre avenue','r14 | a301','waterloo approach')
    for o in bpy.context.scene.objects:
        if not include(o) or o.type!='MESH' or o.dimensions.z+o.location.z < -2:
            continue
        mat=o.matrix_world
        nm=o.name.lower()
        col=' '.join(c.name.lower() for c in o.users_collection)
        if any(k in nm or k in col for k in TREE_KW):
            step=max(1, len(o.data.vertices)//40000)
            for idx in range(0, len(o.data.vertices), step):
                p=mat @ o.data.vertices[idx].co
                tree_cells.add((int(p.x//2), int(p.y//2)))
        if any(k in nm for k in BLOCK_DECK_KW):
            step=max(1, len(o.data.vertices)//20000)
            for idx in range(0, len(o.data.vertices), step):
                p=mat @ o.data.vertices[idx].co
                deck_block_cells.add((int(p.x//2), int(p.y//2)))
        if 'r16 clement | support' in nm or 'r16 clement | paving' in nm:
            for v in o.data.vertices:
                p=mat @ v.co
                key=f'{int(p.x//2)},{int(p.y//2)}'
                if key not in clement_z or p.z > clement_z[key]:
                    clement_z[key]=round(p.z, 2)
        if len(o.data.polygons)>80000:
            continue
        for face in o.data.polygons:
            if face.area<3 or abs(face.normal.z)<.4: continue
            pts=[mat @ o.data.vertices[i].co for i in face.vertices]
            if min(v.z for v in pts)>16:
                shells.append([(round(v.x,2),round(v.y,2)) for v in pts])
                if max(v.z for v in pts)-min(v.z for v in pts)<.015 and face.normal.z>.9 and face.area>9 and pts[0].z>18:
                    caps.append([o.name,round(pts[0].z,2),shells[-1]])
    (CACHE/'caps256.json').write_text(json.dumps(caps))
    print('Roof polygons:', len(shells), 'Tree cells:', len(tree_cells), 'Deck block cells:', len(deck_block_cells), 'Clement cells:', len(clement_z))
    (CACHE/'roofs256.json').write_text(json.dumps(shells))
    (CACHE/'orig_trees_and_decks256.json').write_text(json.dumps({
        'tree_cells': sorted(tree_cells),
        'deck_block_cells': sorted(deck_block_cells),
        'clement_z': clement_z,
    }))

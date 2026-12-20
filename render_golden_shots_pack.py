"""Multi-shot Golden Hour video pack renderer for R256 FullLondon.

Designs 14 diverse cinematic shots (each 6s, <= 10s) covering top-down,
vertical pull-up, low water skim, bridge flyover, street corridor flyover,
landmark orbits, axial dive, street-level glides, rooftop flyover, and
grand aerial pull-back. Renders individual MP4 clips plus 2x3 contact
sheets for independent multi-agent visual scoring.

Usage:
    blender -b versions/KCL_Riverfront_dotR256_FullLondon.blend --python-exit-code 1 \
        --python render_golden_shots_pack.py -- --mode keyframes
    blender -b versions/KCL_Riverfront_dotR256_FullLondon.blend --python-exit-code 1 \
        --python render_golden_shots_pack.py -- --mode render
"""

import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import importlib as _importlib
_m_cw = _importlib.import_module('upgrades.color_water_upgrade')
_m_cam = _importlib.import_module('upgrades.' + 'camera_optics_upgrade')


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opts = {
        'mode': 'keyframes',
        'shots': None,
        'samples': 12,
        'fps': 12,
        'width': 960,
        'height': 540,
        'out_dir': ROOT / 'renders/golden_shots_pack',
    }
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--mode' and i + 1 < len(argv):
            opts['mode'] = argv[i + 1]
            i += 2
        elif a == '--shots' and i + 1 < len(argv):
            opts['shots'] = {int(x) for x in argv[i + 1].split(',') if x.strip().isdigit()}
            i += 2
        elif a == '--samples' and i + 1 < len(argv):
            opts['samples'] = int(argv[i + 1])
            i += 2
        elif a == '--fps' and i + 1 < len(argv):
            opts['fps'] = int(argv[i + 1])
            i += 2
        elif a == '--res' and i + 1 < len(argv):
            w, h = argv[i + 1].lower().split('x')
            opts['width'], opts['height'] = int(w), int(h)
            i += 2
        elif a == '--out' and i + 1 < len(argv):
            opts['out_dir'] = Path(argv[i + 1])
            i += 2
        else:
            i += 1
    return opts


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def catmull_rom(points, t):
    n = len(points)
    if n == 1:
        return points[0].copy()
    if n == 2:
        return points[0].lerp(points[1], t)
    t = max(0.0, min(1.0, t))
    scaled = t * (n - 1)
    idx = min(int(scaled), n - 2)
    u = scaled - idx
    p0 = points[max(0, idx - 1)]
    p1 = points[idx]
    p2 = points[idx + 1]
    p3 = points[min(n - 1, idx + 2)]
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


# 14 diverse cinematic shots, each 6.0s (<= 10s), grounded in R256 coordinates.
SHOTS = [
    {
        'id': 1,
        'slug': '01_TopDown_District_Drift',
        'category': 'Top-Down Aerial',
        'title': 'High Top-Down Drift over Somerset House, KCL & Aldwych',
        'seconds': 6.0,
        'lens_start': 28.0,
        'lens_end': 28.0,
        'cam_pts': [
            Vector((-120.0, 95.0, 220.0)),
            Vector((-20.0, 125.0, 220.0)),
            Vector((85.0, 150.0, 220.0)),
            Vector((185.0, 170.0, 220.0)),
        ],
        'tgt_pts': [
            Vector((-115.0, 115.0, 15.0)),
            Vector((-15.0, 145.0, 15.0)),
            Vector((90.0, 170.0, 15.0)),
            Vector((190.0, 190.0, 15.0)),
        ],
    },
    {
        'id': 2,
        'slug': '02_TopDown_Somerset_PullUp',
        'category': 'Top-Down Vertical Crane',
        'title': 'Vertical Top-Down Pull-Up from Somerset Courtyard',
        'seconds': 6.0,
        'lens_start': 28.0,
        'lens_end': 24.0,
        'cam_pts': [
            Vector((-55.0, 62.0, 92.0)),
            Vector((-55.0, 58.0, 135.0)),
            Vector((-55.0, 54.0, 182.0)),
            Vector((-55.0, 50.0, 232.0)),
        ],
        'tgt_pts': [
            Vector((-55.0, 70.0, 12.0)),
            Vector((-55.0, 70.0, 12.0)),
            Vector((-50.0, 72.0, 12.0)),
            Vector((-45.0, 75.0, 12.0)),
        ],
    },
    {
        'id': 3,
        'slug': '03_Flyover_Thames_LowSkim',
        'category': 'Low Water Flyover',
        'title': 'Low Golden Skim over the Thames past KCL Terrace',
        'seconds': 6.0,
        'lens_start': 34.0,
        'lens_end': 30.0,
        'cam_pts': [
            Vector((-125.0, -145.0, 9.5)),
            Vector((-20.0, -138.0, 12.5)),
            Vector((95.0, -132.0, 17.0)),
            Vector((205.0, -128.0, 24.0)),
        ],
        'tgt_pts': [
            Vector((-35.0, 20.0, 20.0)),
            Vector((45.0, 35.0, 22.0)),
            Vector((120.0, 55.0, 24.0)),
            Vector((175.0, 75.0, 24.0)),
        ],
    },
    {
        'id': 4,
        'slug': '04_Flyover_Waterloo_Bridge',
        'category': 'Bridge Flyover',
        'title': 'Aerial Crossing over Waterloo Bridge into Strand',
        'seconds': 6.0,
        'lens_start': 32.0,
        'lens_end': 28.0,
        'cam_pts': [
            Vector((-138.0, -255.0, 26.0)),
            Vector((-150.0, -140.0, 28.0)),
            Vector((-160.0, -25.0, 35.0)),
            Vector((-166.0, 85.0, 48.0)),
        ],
        'tgt_pts': [
            Vector((-145.0, -60.0, 18.0)),
            Vector((-125.0, 60.0, 24.0)),
            Vector((-85.0, 160.0, 27.0)),
            Vector((-20.0, 210.0, 26.0)),
        ],
    },
    {
        'id': 5,
        'slug': '05_Flyover_Strand_Corridor',
        'category': 'Street Corridor Flyover',
        'title': 'Low Flyover along Strand past St Mary to St Clement Danes',
        'seconds': 6.0,
        'lens_start': 32.0,
        'lens_end': 28.0,
        'cam_pts': [
            Vector((-110.0, 165.0, 24.0)),
            Vector((-15.0, 154.0, 24.5)),
            Vector((80.0, 154.0, 25.0)),
            Vector((160.0, 168.0, 26.0)),
        ],
        'tgt_pts': [
            Vector((25.0, 168.0, 25.0)),
            Vector((135.0, 175.0, 26.5)),
            Vector((230.0, 182.0, 29.0)),
            Vector((255.0, 183.0, 31.0)),
        ],
    },
    {
        'id': 6,
        'slug': '06_Orbit_StMary_LeStrand',
        'category': 'Landmark Orbit',
        'title': 'Golden Backlit Orbit around St Mary-le-Strand & Bush House',
        'seconds': 6.0,
        'lens_start': 36.0,
        'lens_end': 34.0,
        'cam_pts': [
            Vector((-58.0, 152.0, 46.0)),
            Vector((8.0, 128.0, 50.0)),
            Vector((82.0, 144.0, 52.0)),
            Vector((122.0, 188.0, 50.0)),
        ],
        'tgt_pts': [
            Vector((20.0, 168.0, 27.0)),
            Vector((20.0, 170.0, 27.0)),
            Vector((22.0, 172.0, 27.0)),
            Vector((22.0, 174.0, 27.0)),
        ],
    },
    {
        'id': 7,
        'slug': '07_Orbit_StClement_Danes',
        'category': 'Landmark Orbit',
        'title': 'Elevated Orbit around St Clement Danes Spire & Australia House',
        'seconds': 6.0,
        'lens_start': 32.0,
        'lens_end': 32.0,
        'cam_pts': [
            Vector((168.0, 162.0, 46.0)),
            Vector((212.0, 108.0, 50.0)),
            Vector((295.0, 118.0, 52.0)),
            Vector((336.0, 182.0, 52.0)),
        ],
        'tgt_pts': [
            Vector((248.0, 183.0, 32.0)),
            Vector((248.0, 183.0, 32.0)),
            Vector((248.0, 183.0, 31.0)),
            Vector((248.0, 183.0, 31.0)),
        ],
    },
    {
        'id': 8,
        'slug': '08_Flyover_Aldwych_Crescent',
        'category': 'Crescent Flyover',
        'title': 'Sweeping Arc Flyover along Aldwych Crescent',
        'seconds': 6.0,
        'lens_start': 30.0,
        'lens_end': 32.0,
        'cam_pts': [
            Vector((-150.0, 210.0, 56.0)),
            Vector((-102.0, 280.0, 60.0)),
            Vector((-15.0, 316.0, 63.0)),
            Vector((88.0, 294.0, 64.0)),
        ],
        'tgt_pts': [
            Vector((-20.0, 225.0, 28.0)),
            Vector((30.0, 222.0, 28.0)),
            Vector((95.0, 212.0, 27.0)),
            Vector((175.0, 195.0, 26.0)),
        ],
    },
    {
        'id': 9,
        'slug': '09_Dive_Kingsway_Axis',
        'category': 'Axial Dive Flyover',
        'title': 'Axial Flyover down Kingsway skimming over Bush House to Thames',
        'seconds': 6.0,
        'lens_start': 34.0,
        'lens_end': 28.0,
        'cam_pts': [
            Vector((26.0, 440.0, 76.0)),
            Vector((25.0, 375.0, 64.0)),
            Vector((24.0, 310.0, 58.0)),
            Vector((24.0, 240.0, 56.0)),
        ],
        'tgt_pts': [
            Vector((25.0, 265.0, 32.0)),
            Vector((25.0, 210.0, 28.0)),
            Vector((22.0, 145.0, 24.0)),
            Vector((15.0, 40.0, 18.0)),
        ],
    },
    {
        'id': 10,
        'slug': '10_Street_Essex_Descent',
        'category': 'Street-Level Glide',
        'title': 'Golden Street Descent down Essex Street toward Thames',
        'seconds': 6.0,
        'lens_start': 30.0,
        'lens_end': 32.0,
        'cam_pts': [
            Vector((284.5, 168.0, 17.8)),
            Vector((288.0, 130.0, 15.6)),
            Vector((293.5, 88.0, 13.8)),
            Vector((298.5, 42.0, 12.6)),
        ],
        'tgt_pts': [
            Vector((289.0, 115.0, 18.0)),
            Vector((294.0, 75.0, 16.5)),
            Vector((298.5, 30.0, 14.5)),
            Vector((296.0, -45.0, 10.5)),
        ],
    },
    {
        'id': 11,
        'slug': '11_Street_Wellington_Push',
        'category': 'Street-Level Glide',
        'title': 'Street Push up Wellington Street past Lyceum & Tavistock',
        'seconds': 6.0,
        'lens_start': 28.0,
        'lens_end': 28.0,
        'cam_pts': [
            Vector((-181.0, 188.0, 17.5)),
            Vector((-192.0, 212.0, 19.5)),
            Vector((-205.0, 234.0, 21.0)),
            Vector((-213.0, 254.0, 21.8)),
        ],
        'tgt_pts': [
            Vector((-198.0, 232.0, 24.0)),
            Vector((-209.0, 258.0, 25.0)),
            Vector((-218.0, 282.0, 25.5)),
            Vector((-226.0, 308.0, 26.0)),
        ],
    },
    {
        'id': 12,
        'slug': '12_Flyover_Temple_Roofs',
        'category': 'Rooftop Flyover',
        'title': 'Low Rooftop Flyover over Temple, Garden Ct & Devereux Ct',
        'seconds': 6.0,
        'lens_start': 34.0,
        'lens_end': 32.0,
        'cam_pts': [
            Vector((245.0, 12.0, 48.0)),
            Vector((270.0, 62.0, 46.0)),
            Vector((292.0, 112.0, 45.0)),
            Vector((312.0, 160.0, 44.0)),
        ],
        'tgt_pts': [
            Vector((288.0, 95.0, 22.0)),
            Vector((300.0, 145.0, 22.0)),
            Vector((298.0, 185.0, 24.0)),
            Vector((265.0, 210.0, 26.0)),
        ],
    },
    {
        'id': 13,
        'slug': '13_Reveal_KCL_Riverfront',
        'category': 'Cinematic Riverfront Track',
        'title': 'Golden Riverfront Side-Track Reveal of Somerset & KCL',
        'seconds': 6.0,
        'lens_start': 48.0,
        'lens_end': 40.0,
        'cam_pts': [
            Vector((-155.0, -215.0, 22.0)),
            Vector((-65.0, -205.0, 34.0)),
            Vector((20.0, -190.0, 46.0)),
            Vector((95.0, -172.0, 58.0)),
        ],
        'tgt_pts': [
            Vector((-45.0, 15.0, 22.0)),
            Vector((-15.0, 35.0, 24.5)),
            Vector((15.0, 60.0, 25.5)),
            Vector((30.0, 95.0, 26.5)),
        ],
    },
    {
        'id': 14,
        'slug': '14_PullBack_Grand_Sunset',
        'category': 'Grand Pull-Back Aerial',
        'title': 'Grand Diagonal Sunset Pull-Back over Full District',
        'seconds': 6.0,
        'lens_start': 36.0,
        'lens_end': 30.0,
        'cam_pts': [
            Vector((160.0, -108.0, 52.0)),
            Vector((210.0, -155.0, 68.0)),
            Vector((260.0, -205.0, 82.0)),
            Vector((310.0, -255.0, 96.0)),
        ],
        'tgt_pts': [
            Vector((35.0, 105.0, 26.0)),
            Vector((15.0, 110.0, 26.0)),
            Vector((-5.0, 110.0, 25.0)),
            Vector((-25.0, 105.0, 24.0)),
        ],
    },
]


class _NodeField:
    def __init__(self, tree):
        self.tree = tree

    def n(self, typ, label=None):
        node = getattr(self.tree.nodes, 'new')(typ)
        if label:
            node.label = label
            setattr(node, 'name', label)
        return node

    def wire(self, arg, dst):
        if isinstance(arg, bpy.types.NodeSocket):
            getattr(self.tree.links, 'new')(arg, dst)
        else:
            dst.default_value = arg

    def math(self, op, a, b=None):
        n = self.n('ShaderNodeMath')
        n.operation = op
        self.wire(a, n.inputs[0])
        if b is not None:
            self.wire(b, n.inputs[1])
        return n.outputs[0]

    def vec(self, op, a, b):
        n = self.n('ShaderNodeVectorMath')
        n.operation = op
        self.wire(a, n.inputs[0])
        self.wire(b, n.inputs[1])
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    def sep(self, p):
        n = self.n('ShaderNodeSeparateXYZ')
        self.wire(p, n.inputs[0])
        return tuple(n.outputs)

    def remap(self, value, a, b, c, d, label=None):
        n = self.n('ShaderNodeMapRange', label)
        n.interpolation_type = 'SMOOTHERSTEP'
        n.clamp = True
        for sock, val in zip(n.inputs[:5], (value, a, b, c, d)):
            self.wire(val, sock)
        return n.outputs[0]

    def noise(self, p, scale, detail, roughness, distortion=0.0, label=None):
        n = self.n('ShaderNodeTexNoise', label)
        self.wire(p, n.inputs['Vector'])
        for k, v in (('Scale', scale), ('Detail', detail), ('Roughness', roughness), ('Distortion', distortion)):
            n.inputs[k].default_value = v
        return n.outputs['Fac']

    def color(self, fac, a, b, label=None):
        n = self.n('ShaderNodeMixRGB', label)
        for sock, v in zip(n.inputs, (fac, a, b)):
            self.wire(v, sock)
        return n.outputs[0]

    def add(self, a, b):
        return self.math('ADD', a, b)

    def sub(self, a, b):
        return self.math('SUBTRACT', a, b)

    def mul(self, a, b):
        return self.math('MULTIPLY', a, b)

    def centered(self, x):
        return self.sub(x, 0.5)


def _make_box_obj(name, dims, loc, col, rot_euler=(0.0, 0.0, 0.0)):
    sx, sy, sz = (v * 0.5 for v in dims)
    verts = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    me = getattr(bpy.data.meshes, 'new')(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = getattr(bpy.data.objects, 'new')(name, me)
    ob.location = loc
    ob.rotation_euler = rot_euler
    ob.display_type = 'WIRE'
    getattr(col.objects, 'link')(ob)
    return ob


def _build_global_cloud_layer(col, name, center, dims, seed, sunward, density_scale, far=False, inner_r2=0.0):
    ob = _make_box_obj(name, dims, center, col)
    # Cloud_Gobo handles crisp sun shafts; disable cloud deck shadows to avoid dark blotches
    ob.visible_shadow = False
    mat = getattr(bpy.data.materials, 'new')(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    getattr(ob, 'data').materials.append(mat)

    f = _NodeField(mat.node_tree)
    uv = f.n('ShaderNodeTexCoord', 'Cloud UVs').outputs['Generated']
    x, y, z = f.sep(uv)
    width, depth, height = dims
    fixed = f.vec('ADD', f.vec('MULTIPLY', uv, (width / 520.0, depth / 520.0, 0.55)), (seed * 1.91, seed * 0.81, 1.32))
    pore = f.vec('ADD', f.vec('MULTIPLY', uv, (width / 170.0, depth / 170.0, height / 70.0)), (seed * 0.55, seed * 1.43, 0.87))

    syn = f.noise(fixed, 1.0, 3.8, 0.58, 0.42, 'Weather cells')
    relief = f.noise(pore, 1.15, 4.0, 0.56, 0.25, 'Convective billows')
    crumbs = f.noise(pore, 3.6, 2.5, 0.58, 0.14, 'Ragged cloud edge')
    heightmap = f.noise(f.vec('ADD', fixed, (2.8, 8.1, 1.0)), 1.15, 3.0, 0.54, 0.20, 'Base altitude')

    base = f.add(0.18 if not far else 0.25, f.add(f.mul(f.centered(heightmap), 0.60), f.mul(f.centered(relief), 0.24)))
    crown = f.add(0.78 if not far else 0.70, f.add(f.mul(f.centered(syn), 0.68), f.mul(f.centered(relief), 0.30)))
    skin = f.mul(f.remap(f.sub(z, base), -0.03, 0.14, 0.0, 1.0), f.remap(f.sub(crown, z), -0.04, 0.18, 0.0, 1.0))

    score = f.add(syn, f.add(f.mul(f.centered(relief), 0.58), f.mul(f.centered(crumbs), 0.28)))
    core = f.remap(score, 0.48 if not far else 0.52, 0.62 if not far else 0.65, 0.0, 1.0, 'Open sky breaks')

    # Radial horizontal fade so cloud slab boundaries never show hard edges
    dx = f.sub(x, 0.5)
    dy = f.sub(y, 0.5)
    r2 = f.add(f.mul(dx, dx), f.mul(dy, dy))
    edge_fade = f.remap(r2, 0.14, 0.24, 1.0, 0.0, 'Radial cloud fade')
    if inner_r2 > 0.0:
        inner_fade = f.remap(r2, inner_r2 * 0.60, inner_r2, 0.0, 1.0, 'Inner horizon fade')
        edge_fade = f.mul(edge_fade, inner_fade)
    z_caps = f.mul(f.remap(z, 0.0, 0.08, 0.0, 1.0), f.remap(z, 0.88, 1.0, 1.0, 0.0))

    density = f.mul(f.mul(f.mul(core, skin), f.mul(edge_fade, z_caps)), density_scale)

    # Cool rain-cleared undersides transitioning to warm golden-hour sunlit rims
    col_node = f.color(
        f.remap(z, 0.24, 0.80, 0.0, 1.0),
        (0.30, 0.41, 0.58, 1.0),
        (0.995, 0.96, 0.88, 1.0),
        'Cool underside / warm crown',
    )
    delta = (sunward.x * 85.0 / 520.0, sunward.y * 85.0 / 520.0, sunward.z * 55.0 / height * 0.55)
    ahead = f.noise(f.vec('ADD', fixed, delta), 1.0, 3.8, 0.58, 0.42)
    flank = f.remap(f.sub(syn, ahead), 0.008, 0.14, 0.0, 1.0)
    skim = f.mul(flank, f.remap(score, 0.51, 0.68, 1.0, 0.0))
    lee = f.mul(f.remap(f.sub(ahead, syn), 0.012, 0.14, 0.0, 0.36), f.remap(z, 0.24, 0.78, 1.0, 0.12))

    col_node = f.color(lee, col_node, (0.28, 0.39, 0.56, 1.0), 'Cool self shadow')
    col_node = f.color(skim, col_node, (1.0, 0.88, 0.64, 1.0), 'Warm golden up-sun edge')

    pv = f.n('ShaderNodeVolumePrincipled', 'Cloud Volume')
    f.wire(density, pv.inputs['Density'])
    f.wire(col_node, pv.inputs['Color'])
    pv.inputs['Anisotropy'].default_value = 0.56 if not far else 0.50

    shoulder = f.remap(score, 0.49, 0.66, 1.0, 0.0)
    lit = f.mul(flank, shoulder)
    crown_edge = f.mul(flank, f.remap(f.sub(crown, z), 0.015, 0.20, 1.0, 0.0))
    warm_rim = f.add(f.mul(lit, 2.4), f.mul(crown_edge, 1.15))
    pv.inputs['Emission Color'].default_value = (1.0, 0.69, 0.32, 1.0)
    f.wire(f.mul(density, warm_rim), pv.inputs['Emission Strength'])

    out = f.n('ShaderNodeOutputMaterial')
    f.wire(pv.outputs['Volume'], out.inputs['Volume'])
    return ob


def _build_cloud_gobo(col, sunward):
    focus = Vector((40.0, 80.0, 20.0))
    loc = focus + sunward * 680.0
    rot = getattr(sunward, 'to_track_quat')('Z', 'Y').to_euler()
    sx, sy = 1200.0, 900.0
    verts = [(-sx, -sy, 0.0), (sx, -sy, 0.0), (sx, sy, 0.0), (-sx, sy, 0.0)]
    faces = [(0, 1, 2, 3)]
    me = getattr(bpy.data.meshes, 'new')('Pack | Cloud Gobo')
    me.from_pydata(verts, [], faces)
    me.update()
    ob = getattr(bpy.data.objects, 'new')('Pack | Cloud Gobo', me)
    ob.location = loc
    ob.rotation_euler = rot
    ob.visible_camera = False
    ob.visible_glossy = False
    ob.visible_diffuse = False
    ob.visible_transmission = False
    ob.visible_shadow = True
    ob.display_type = 'WIRE'
    getattr(col.objects, 'link')(ob)

    mat = getattr(bpy.data.materials, 'new')('Pack | Cloud Gobo')
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    getattr(ob, 'data').materials.append(mat)

    g = _NodeField(mat.node_tree)
    guv = g.n('ShaderNodeTexCoord', 'Gobo UV').outputs['Generated']
    gu = g.vec('MULTIPLY', guv, (3.0, 1.4, 1.0))
    coarse = g.noise(gu, 1.65, 3.5, 0.60, 0.45, 'Patchy cloud shadow')
    wave = g.n('ShaderNodeTexWave', 'Sun shaft bands')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    g.wire(gu, wave.inputs['Vector'])
    wave.inputs['Scale'].default_value = 1.75
    wave.inputs['Distortion'].default_value = 5.4
    wave.inputs['Detail'].default_value = 3.0
    wave.inputs['Detail Scale'].default_value = 1.7

    shadow = g.remap(g.add(coarse, g.mul(g.centered(wave.outputs['Fac']), 0.48)), 0.46, 0.74, 0.0, 0.72)
    transparent = g.n('ShaderNodeBsdfTransparent')
    opaque = g.n('ShaderNodeBsdfDiffuse')
    opaque.inputs['Color'].default_value = (0.05, 0.055, 0.06, 1.0)
    mix = g.n('ShaderNodeMixShader', 'Soft cloud break shadow')
    g.wire(shadow, mix.inputs[0])
    g.wire(transparent.outputs[0], mix.inputs[1])
    g.wire(opaque.outputs[0], mix.inputs[2])
    out = g.n('ShaderNodeOutputMaterial')
    g.wire(mix.outputs[0], out.inputs['Surface'])
    return ob


def _build_tyndall_volume(col, sunward):
    ob = _make_box_obj('Pack | Tyndall Volume Box', (1450.0, 1250.0, 120.0), Vector((40.0, 80.0, 50.0)), col)
    ob.visible_shadow = False
    mat = getattr(getattr(bpy, 'data').materials, 'new')('Pack | Tyndall Volume')
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    getattr(ob, 'data').materials.append(mat)

    ff = _NodeField(mat.node_tree)
    uv = ff.n('ShaderNodeTexCoord', 'Box UV').outputs['Generated']
    ux, uy, uz = ff.sep(uv)
    # Soft boundary fade so volume box walls never show hard seams
    fade_x = ff.mul(ff.remap(ux, 0.0, 0.14, 0.0, 1.0), ff.remap(ux, 0.86, 1.0, 1.0, 0.0))
    fade_y = ff.mul(ff.remap(uy, 0.0, 0.14, 0.0, 1.0), ff.remap(uy, 0.86, 1.0, 1.0, 0.0))
    fade_z = ff.remap(uz, 0.62, 1.0, 1.0, 0.0)
    box_fade = ff.mul(ff.mul(fade_x, fade_y), fade_z)

    pos = ff.n('ShaderNodeNewGeometry', 'World Pos').outputs['Position']
    _, _, height = ff.sep(pos)
    # Ultra-subtle riverfront aerial haze so shadows and blue sky stay crisp
    aerial = ff.remap(height, 4.0, 56.0, 0.00011, 0.000015, 'Altitude mist')

    hz = Vector((sunward.y, -sunward.x, 0.0)).normalized()
    vz = hz.cross(sunward).normalized()

    def lit_pocket(centre, width, depth, length):
        rp = ff.vec('SUBTRACT', pos, centre)
        h = ff.math('DIVIDE', ff.vec('DOT_PRODUCT', rp, hz), width)
        v = ff.math('DIVIDE', ff.vec('DOT_PRODUCT', rp, vz), depth)
        r2 = ff.add(ff.mul(h, h), ff.mul(v, v))
        along = ff.math('ABSOLUTE', ff.vec('DOT_PRODUCT', rp, sunward))
        return ff.mul(ff.remap(r2, 0.16, 1.40, 1.0, 0.0), ff.remap(along, length * 0.40, length, 1.0, 0.0))

    # Restrained oblique Tyndall shafts across Somerset/KCL riverfront and Strand corridor
    p1 = ff.mul(lit_pocket((-32.0, -34.0, 40.0), 30.0, 10.5, 105.0), 0.0020)
    p2 = ff.mul(lit_pocket((-108.0, -45.0, 36.0), 26.0, 8.5, 95.0), 0.0016)
    p3 = ff.mul(lit_pocket((125.0, 155.0, 44.0), 32.0, 11.0, 110.0), 0.0015)
    pockets = ff.add(p1, ff.add(p2, p3))

    density = ff.mul(ff.add(aerial, pockets), box_fade)
    scatter = ff.n('ShaderNodeVolumeScatter', 'Golden Tyndall Scatter')
    scatter.inputs['Color'].default_value = (1.0, 0.87, 0.68, 1.0)
    scatter.inputs['Anisotropy'].default_value = 0.62
    ff.wire(density, scatter.inputs['Density'])

    out = ff.n('ShaderNodeOutputMaterial')
    ff.wire(scatter.outputs['Volume'], out.inputs['Volume'])
    return ob


def setup_compositor_fog_glow(scene):
    scene.render.use_compositing = True
    scene.use_nodes = True
    vl = scene.view_layers[0]
    vl.use_pass_mist = True
    w = getattr(scene, 'world')
    if w is not None and hasattr(w, 'mist_settings'):
        w.mist_settings.start = 150.0
        w.mist_settings.depth = 1700.0
        w.mist_settings.falloff = 'QUADRATIC'

    nt = scene.node_tree
    nt.nodes.clear()
    new_node = getattr(nt.nodes, 'new')
    new_link = getattr(nt.links, 'new')

    rl = new_node('CompositorNodeRLayers')

    # 1. Geometry-only aerial perspective (mask out sky at Mist ~ 1.0 so blue vault stays vibrant)
    sky_keep = new_node('CompositorNodeMapRange')
    sky_keep.use_clamp = True
    sky_keep.inputs['From Min'].default_value = 0.96
    sky_keep.inputs['From Max'].default_value = 0.998
    sky_keep.inputs['To Min'].default_value = 1.0
    sky_keep.inputs['To Max'].default_value = 0.0
    new_link(rl.outputs['Mist'], sky_keep.inputs['Value'])

    mist_map = new_node('CompositorNodeMapRange')
    mist_map.use_clamp = True
    mist_map.inputs['From Min'].default_value = 0.0
    mist_map.inputs['From Max'].default_value = 0.96
    mist_map.inputs['To Min'].default_value = 0.0
    mist_map.inputs['To Max'].default_value = 0.34
    new_link(rl.outputs['Mist'], mist_map.inputs['Value'])

    mist_masked = new_node('CompositorNodeMath')
    mist_masked.operation = 'MULTIPLY'
    new_link(mist_map.outputs['Value'], mist_masked.inputs[0])
    new_link(sky_keep.outputs['Value'], mist_masked.inputs[1])

    mist_mix = new_node('CompositorNodeMixRGB')
    mist_mix.blend_type = 'MIX'
    mist_mix.inputs[2].default_value = (0.86, 0.74, 0.62, 1.0)
    new_link(mist_masked.outputs['Value'], mist_mix.inputs['Fac'])
    new_link(rl.outputs['Image'], mist_mix.inputs[1])

    # 2. Filmic split-tone Color Balance (cool slate-blue shadows vs warm amber highlights)
    cb = new_node('CompositorNodeColorBalance')
    cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.966, 0.990, 1.028)
    cb.gamma = (1.002, 1.000, 0.994)
    cb.gain = (1.032, 1.004, 0.955)
    new_link(mist_mix.outputs['Image'], cb.inputs['Image'])

    # 3. Primary soft Fog Glow
    glare = new_node('CompositorNodeGlare')
    glare.glare_type = 'FOG_GLOW'
    glare.quality = 'HIGH'
    glare.threshold = 1.35
    glare.mix = -0.84
    glare.size = 7
    new_link(cb.outputs['Image'], glare.inputs['Image'])

    # 4. Warm celluloid Halation on bright specular/sun edges
    hal = new_node('CompositorNodeGlare')
    hal.glare_type = 'FOG_GLOW'
    hal.quality = 'HIGH'
    hal.threshold = 2.40
    hal.mix = 1.0
    hal.size = 6
    new_link(cb.outputs['Image'], hal.inputs['Image'])

    hal_tint = new_node('CompositorNodeMixRGB')
    hal_tint.blend_type = 'MULTIPLY'
    hal_tint.inputs['Fac'].default_value = 1.0
    hal_tint.inputs[2].default_value = (1.0, 0.30, 0.10, 1.0)
    new_link(hal.outputs['Image'], hal_tint.inputs[1])

    hal_add = new_node('CompositorNodeMixRGB')
    hal_add.blend_type = 'ADD'
    hal_add.inputs['Fac'].default_value = 0.15
    new_link(glare.outputs['Image'], hal_add.inputs[1])
    new_link(hal_tint.outputs['Image'], hal_add.inputs[2])

    # 5. Subtle cinema lens distortion & edge dispersion
    ldist = new_node('CompositorNodeLensdist')
    ldist.use_fit = True
    ldist.inputs[1].default_value = -0.004
    ldist.inputs[2].default_value = 0.002
    new_link(hal_add.outputs['Image'], ldist.inputs['Image'])

    # 6. Soft optical vignette
    emask = new_node('CompositorNodeEllipseMask')
    emask.width = 0.88
    emask.height = 0.88
    vblur = new_node('CompositorNodeBlur')
    vblur.filter_type = 'FAST_GAUSS'
    vblur.use_relative = True
    vblur.factor_x = 28.0
    vblur.factor_y = 28.0
    new_link(emask.outputs['Mask'], vblur.inputs['Image'])

    vmix = new_node('CompositorNodeMixRGB')
    vmix.blend_type = 'MULTIPLY'
    vmix.inputs['Fac'].default_value = 0.18
    new_link(ldist.outputs['Image'], vmix.inputs[1])
    new_link(vblur.outputs['Image'], vmix.inputs[2])

    comp = new_node('CompositorNodeComposite')
    new_link(vmix.outputs['Image'], comp.inputs['Image'])


def setup_golden_hour(scene):
    elev = math.radians(13.5)
    az = math.radians(201.0)
    sunward = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))

    # Prefer R255a2's verified rain-cleared blue vault + champagne western break
    golden_world = bpy.data.worlds.get('R255a2 | cool upper vault, champagne at the western break')
    if golden_world is not None:
        setattr(scene, 'world', golden_world)
    else:
        w = getattr(bpy.data.worlds, 'new')('Pack | Golden Hour Sky')
        w.use_nodes = True
        w.node_tree.nodes.clear()
        f = _NodeField(w.node_tree)
        tc = f.n('ShaderNodeTexCoord', 'Sky Dir').outputs['Generated']
        _, _, zz = f.sep(tc)
        sundot = f.vec('DOT_PRODUCT', tc, sunward)
        grad = f.remap(zz, 0.005, 0.16, 0.0, 1.0, 'Horizon to vault')
        vault = f.color(grad, (0.86, 0.76, 0.66, 1.0), (0.12, 0.24, 0.45, 1.0), 'Warm pearl horizon to blue vault')
        glow = f.remap(sundot, 0.65, 0.99, 0.0, 0.85, 'WSW sunset aureole')
        vault = f.color(glow, vault, (1.60, 1.15, 0.70, 1.0), 'Golden aureole')
        bg = f.n('ShaderNodeBackground', 'Atmospheric daylight')
        f.wire(vault, bg.inputs['Color'])
        bg.inputs['Strength'].default_value = 0.96
        wo = f.n('ShaderNodeOutputWorld')
        f.wire(bg.outputs[0], wo.inputs['Surface'])
        setattr(scene, 'world', w)

    for obj in list(scene.objects):
        if obj.type == 'LIGHT':
            dt = getattr(obj, 'data')
            if dt.type == 'SUN':
                obj.hide_render = True
                obj.hide_viewport = True

    sun_data = getattr(bpy.data.lights, 'new')('Pack | Golden Hour Sun', type='SUN')
    setattr(sun_data, 'energy', 15.0)
    sun_data.angle = math.radians(1.05)
    sun_data.color = (1.0, 0.69, 0.39)
    sun_obj = getattr(bpy.data.objects, 'new')('Pack | Golden Hour Sun', sun_data)
    sun_obj.rotation_euler = (-sunward).to_track_quat('-Z', 'Y').to_euler()
    getattr(scene.collection.objects, 'link')(sun_obj)

    # Create dedicated atmosphere collection (global 3D volumetric clouds + Gobo + Tyndall volume)
    atmo_col = getattr(bpy.data.collections, 'new')('Pack | Golden Atmosphere')
    getattr(scene.collection.children, 'link')(atmo_col)
    _build_global_cloud_layer(
        atmo_col, 'Pack | Global Stratocumulus Deck',
        Vector((0.0, 100.0, 315.0)), (11000.0, 11000.0, 185.0),
        seed=2.7, sunward=sunward, density_scale=0.022, far=False,
    )
    _build_global_cloud_layer(
        atmo_col, 'Pack | Global High Golden Wisps',
        Vector((0.0, 100.0, 520.0)), (14000.0, 14000.0, 180.0),
        seed=8.3, sunward=sunward, density_scale=0.0065, far=True,
    )
    _build_global_cloud_layer(
        atmo_col, 'Pack | Distant Horizon Cloud Bank',
        Vector((0.0, 100.0, 185.0)), (16500.0, 16500.0, 260.0),
        seed=5.1, sunward=sunward, density_scale=0.0085, far=True, inner_r2=0.032,
    )
    _build_cloud_gobo(atmo_col, sunward)
    _build_tyndall_volume(atmo_col, sunward)

    _m_cw.tune_golden_hour_lighting(scene)
    _m_cw.setup_cinematic_compositor(scene)


def configure_cycles_gpu(scene, width, height, samples):
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.16

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035 if samples <= 16 else 0.020
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        scene.cycles.denoising_prefilter = 'ACCURATE'
        if hasattr(scene.cycles, 'denoising_use_gpu'):
            scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    if hasattr(scene.cycles, 'use_animated_seed'):
        scene.cycles.use_animated_seed = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 2
    if hasattr(scene.cycles, 'volume_step_rate'):
        scene.cycles.volume_step_rate = 1.15
    if hasattr(scene.cycles, 'volume_max_steps'):
        scene.cycles.volume_max_steps = 256
    if hasattr(scene.cycles, 'sample_clamp_indirect'):
        scene.cycles.sample_clamp_indirect = 10.0
    if hasattr(scene.cycles, 'caustics_reflective'):
        scene.cycles.caustics_reflective = False
    if hasattr(scene.cycles, 'caustics_refractive'):
        scene.cycles.caustics_refractive = False
    if hasattr(scene.cycles, 'blur_glossy'):
        scene.cycles.blur_glossy = 0.5

    prefs = bpy.context.preferences.addons['cycles'].preferences
    selected = 'CPU'
    for fam in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = fam
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == fam]
            if devs:
                for d in prefs.devices:
                    d.use = (d.type == fam)
                scene.cycles.device = 'GPU'
                selected = fam
                break
        except Exception:
            pass
    if selected == 'CPU':
        scene.cycles.device = 'CPU'
    print(f'RENDER_DEVICE: {selected} | {width}x{height} | samples={samples}', flush=True)


def eval_shot_pose(shot, u):
    u_clamped = max(0.0, min(1.0, u))
    t = 0.35 * smoothstep(u_clamped) + 0.65 * u_clamped
    loc = catmull_rom(shot['cam_pts'], t)
    tgt = catmull_rom(shot['tgt_pts'], t)
    lens = shot['lens_start'] + (shot['lens_end'] - shot['lens_start']) * t
    return loc, tgt, lens


def _apply_cinema_camera(cam_obj, cam_data, shot, u, frame_idx=None):
    loc, tgt, lens = eval_shot_pose(shot, u)
    # Compute gentle banking roll from horizontal turn curvature + subtle gimbal breathing
    du = 0.025
    p_prev, _, _ = eval_shot_pose(shot, max(0.0, u - du))
    p_next, _, _ = eval_shot_pose(shot, min(1.0, u + du))
    v1 = Vector((loc.x - p_prev.x, loc.y - p_prev.y, 0.0))
    v2 = Vector((p_next.x - loc.x, p_next.y - loc.y, 0.0))
    roll_rad = 0.0
    if v1.length > 0.2 and v2.length > 0.2:
        v1.normalize()
        v2.normalize()
        cross_z = v1.x * v2.y - v1.y * v2.x
        roll_rad = max(-math.radians(3.2), min(math.radians(3.2), cross_z * 1.35))
    # Subtle low-frequency helicopter/gimbal micro-drift
    phase = u * math.pi * 2.0 + shot['id'] * 1.7
    roll_rad += math.radians(0.14) * math.sin(phase * 1.5)
    drift_z = 0.08 * math.sin(phase * 2.1)
    loc = Vector((loc.x, loc.y, loc.z + drift_z))

    q_base = (tgt - loc).to_track_quat('-Z', 'Y')
    if abs(roll_rad) > 1e-5:
        from mathutils import Quaternion
        q_roll = Quaternion((0.0, 0.0, 1.0), roll_rad)
        q_base = q_base @ q_roll

    cam_obj.location = loc
    cam_obj.rotation_euler = q_base.to_euler()
    cam_data.lens = lens

    # Gentle physical Depth of Field focused on target landmark
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = max(4.0, (tgt - loc).length)
    cat = shot.get('category', '')
    cam_data.dof.aperture_fstop = 5.6 if ('Street' in cat or 'Orbit' in cat) else 11.0
    cam_data.dof.aperture_blades = 7

    if frame_idx is not None:
        cam_obj.keyframe_insert(data_path='location', frame=frame_idx)
        cam_obj.keyframe_insert(data_path='rotation_euler', frame=frame_idx)
        cam_data.keyframe_insert(data_path='lens', frame=frame_idx)
        cam_data.dof.keyframe_insert(data_path='focus_distance', frame=frame_idx)


def verify_shot_clearance(scene, shot, samples=25):
    dg = bpy.context.evaluated_depsgraph_get()
    dirs = [
        Vector((1, 0, 0)), Vector((-1, 0, 0)),
        Vector((0, 1, 0)), Vector((0, -1, 0)),
        Vector((0, 0, 1)), Vector((0, 0, -1)),
    ]
    min_clear = 999.0
    min_ground = 999.0
    los_blocked = 0
    for i in range(samples):
        u = i / max(1, samples - 1)
        loc, tgt, _ = eval_shot_pose(shot, u)
        for d in dirs:
            hit, hloc, _, _, obj, _ = scene.ray_cast(dg, loc, d, distance=15.0)
            if hit:
                dist = (hloc - loc).length
                if d.z < -0.5:
                    min_ground = min(min_ground, dist)
                else:
                    min_clear = min(min_clear, dist)
        vec = tgt - loc
        vlen = vec.length
        if vlen > 1.0:
            hit, hloc, _, _, obj, _ = scene.ray_cast(dg, loc, vec.normalized(), distance=min(12.0, vlen * 0.5))
            if hit and (hloc - loc).length < 4.0:
                los_blocked += 1
    stats = {
        'min_lateral_m': round(min_clear, 2),
        'min_ground_m': round(min_ground, 2),
        'near_los_blocks': los_blocked,
    }
    print(
        f"CLEARANCE {shot['slug']}: lateral={stats['min_lateral_m']:.2f}m, "
        f"ground={stats['min_ground_m']:.2f}m, los_blocks={los_blocked}",
        flush=True,
    )
    return stats


def encode_shot_video_and_sheet(frame_dir, fps, out_mp4, out_sheet, n_frames):
    ff = shutil.which('ffmpeg')
    if not ff:
        raise FileNotFoundError('ffmpeg not found in PATH')
    proc_run = getattr(subprocess, 'run')
    fade_n = max(4, int(round(fps * 0.35)))
    fade_out_st = max(0, n_frames - fade_n)
    vf = (
        f'scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,'
        f'noise=alls=3:allf=t+u,'
        f'fade=t=in:st=0:n={fade_n},fade=t=out:s={fade_out_st}:n={fade_n}'
    )
    cmd = [
        ff, '-y', '-hide_banner', '-loglevel', 'error',
        '-framerate', str(fps),
        '-i', str(frame_dir / 'frame_%04d.png'),
        '-vf', vf,
        '-c:v', 'libx264',
        '-profile:v', 'high',
        '-level:v', '4.1',
        '-preset', 'medium',
        '-crf', '16',
        '-pix_fmt', 'yuv420p',
        '-colorspace', 'bt709',
        '-color_primaries', 'bt709',
        '-color_trc', 'bt709',
        '-color_range', 'tv',
        '-movflags', '+faststart',
        str(out_mp4),
    ]
    proc_run(cmd, check=True)

    # Build a 3x2 contact sheet from 6 evenly spaced frames for visual review
    idxs = [int(round(k * (n_frames - 1) / 5.0)) + 1 for k in range(6)]
    select_expr = '+'.join(f'eq(n\\,{idx - 1})' for idx in idxs)
    sheet_cmd = [
        ff, '-y', '-hide_banner', '-loglevel', 'error',
        '-i', str(frame_dir / 'frame_%04d.png'),
        '-vf', f"select='{select_expr}',scale=640:360,tile=3x2:padding=6:margin=6:color=0x16181d",
        '-frames:v', '1',
        str(out_sheet),
    ]
    proc_run(sheet_cmd, check=True)
    print(f'SHOT_VIDEO_READY: {getattr(out_mp4, "name")} | sheet={getattr(out_sheet, "name")}', flush=True)


def build_keyframe_sheet(kf_files, out_sheet):
    ff = shutil.which('ffmpeg')
    if not ff:
        return
    proc_run = getattr(subprocess, 'run')
    cmd = [
        ff, '-y', '-hide_banner', '-loglevel', 'error',
        '-i', str(kf_files[0]),
        '-i', str(kf_files[1]),
        '-i', str(kf_files[2]),
        '-filter_complex', '[0:v]scale=480:270[a];[1:v]scale=480:270[b];[2:v]scale=480:270[c];[a][b][c]hstack=inputs=3',
        '-frames:v', '1',
        str(out_sheet),
    ]
    proc_run(cmd, check=True)


def main():
    opts = parse_args()
    mode = opts['mode']
    width = opts['width']
    height = opts['height']
    samples = opts['samples']
    fps = opts['fps']
    out_dir = opts['out_dir'].resolve()

    scene = bpy.context.scene
    scene_name = getattr(scene, 'name')
    assert scene_name.startswith('R256 |'), f'Unexpected active scene: {scene_name}'

    upgraded_shots = _m_cam.upgrade_shots_cinematography(SHOTS)
    active_shots = [s for s in upgraded_shots if not opts['shots'] or s['id'] in opts['shots']]
    clearance_map = {}
    for shot in active_shots:
        clearance_map[shot['id']] = _m_cam.verify_shot_clearance_arclength(scene, shot)

    setup_golden_hour(scene)
    _m_cam.configure_cycles_cinema(scene, width, height, samples)

    cam_data = getattr(bpy.data.cameras, 'new')('Pack | Cinema Cam')
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.25
    cam_data.clip_end = 18000.0
    cam_obj = getattr(bpy.data.objects, 'new')('Pack | Cinema Cam', cam_data)
    getattr(scene.collection.objects, 'link')(cam_obj)
    setattr(scene, 'camera', cam_obj)

    t0 = time.time()

    if mode == 'keyframes':
        kf_dir = out_dir / 'keyframes'
        kf_dir.mkdir(parents=True, exist_ok=True)
        total_rendered = 0
        for shot in active_shots:
            _m_cam.apply_shot_scene_settings(scene, shot, base_exposure=0.12)
            kf_files = []
            du_frame = 1.0 / max(24.0, shot['seconds'] * 24.0)
            for tag, u in (('start', 0.0), ('mid', 0.5), ('end', 1.0)):
                cam_obj.animation_data_clear()
                cam_data.animation_data_clear()
                _m_cam.apply_cinema_camera_frame(cam_obj, cam_data, shot, max(0.0, u - du_frame), frame_idx=1)
                _m_cam.apply_cinema_camera_frame(cam_obj, cam_data, shot, u, frame_idx=2)
                _m_cam.apply_cinema_camera_frame(cam_obj, cam_data, shot, min(1.0, u + du_frame), frame_idx=3)
                scene.frame_set(2)
                fp = kf_dir / f"{shot['slug']}_{tag}.png"
                scene.render.filepath = str(fp)
                st = time.time()
                bpy.ops.render.render(scene=scene_name, write_still=True)
                total_rendered += 1
                kf_files.append(fp)
                if tag == 'mid':
                    print(f"KF_MID {shot['slug']}: {time.time() - st:.2f}s", flush=True)
            build_keyframe_sheet(kf_files, kf_dir / f"{shot['slug']}_strip.png")
        print(f"KEYFRAMES_COMPLETE: {total_rendered} frames in {time.time() - t0:.1f}s", flush=True)
        return

    if mode == 'render':
        videos_dir = out_dir / 'videos'
        sheets_dir = out_dir / 'sheets'
        frames_root = out_dir / 'frames'
        videos_dir.mkdir(parents=True, exist_ok=True)
        sheets_dir.mkdir(parents=True, exist_ok=True)
        frames_root.mkdir(parents=True, exist_ok=True)

        manifest = []
        total_new_frames = 0
        for shot in active_shots:
            s_t0 = time.time()
            n_frames = max(2, int(round(shot['seconds'] * fps)))
            fdir = frames_root / shot['slug']
            fdir.mkdir(parents=True, exist_ok=True)
            _m_cam.apply_shot_scene_settings(scene, shot, base_exposure=0.12)
            # Pre-bake all camera keyframes so Cycles computes genuine physical motion blur
            cam_obj.animation_data_clear()
            cam_data.animation_data_clear()
            for k in range(n_frames):
                u = k / max(1, n_frames - 1)
                _m_cam.apply_cinema_camera_frame(cam_obj, cam_data, shot, u, frame_idx=k + 1)
            new_in_shot = 0
            for k in range(n_frames):
                fp = fdir / f'frame_{k + 1:04d}.png'
                if not (fp.exists() and fp.stat().st_size > 4096):
                    scene.frame_set(k + 1)
                    scene.render.filepath = str(fp)
                    bpy.ops.render.render(scene=scene_name, write_still=True)
                    new_in_shot += 1
                    total_new_frames += 1

            out_mp4 = videos_dir / f"{shot['slug']}.mp4"
            out_sheet = sheets_dir / f"{shot['slug']}_sheet.png"
            encode_shot_video_and_sheet(fdir, fps, out_mp4, out_sheet, n_frames)
            elapsed = time.time() - s_t0
            print(
                f"SHOT_DONE {shot['slug']}: {n_frames}f (new={new_in_shot}) in {elapsed:.1f}s",
                flush=True,
            )
            manifest.append({
                'id': shot['id'],
                'slug': shot['slug'],
                'category': shot['category'],
                'title': shot['title'],
                'seconds': shot['seconds'],
                'fps': fps,
                'frames': n_frames,
                'resolution': f'{width}x{height}',
                'samples': samples,
                'lens_mm': [shot['lens_start'], shot['lens_end']],
                'clearance': clearance_map[shot['id']],
                'mp4_path': str(out_mp4),
                'sheet_path': str(out_sheet),
            })

        manifest_path = out_dir / 'shots_manifest.json'
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
        print(
            f"PACK_COMPLETE: {len(manifest)} shots, {total_new_frames} new frames, "
            f"total={time.time() - t0:.1f}s, manifest={manifest_path}",
            flush=True,
        )
        return

    raise ValueError(f'Unknown mode: {mode}')


if __name__ == '__main__':
    main()

"""City life, moored barge detailing, distant London skyline, and foliage cohesion.

Self-contained upgrade module for the KCL Riverfront Full London scene (Blender 4.3+).
Entry point:
    apply_city_life_and_fixes(scene)

Addresses four visual gaps in a single non-destructive pass:
  1. Foliage & lawn cohesion: unifies all bright or cartoon-green foliage and park
     lawn materials across R256, KCL, R14, R15, BG19, H17, MT17, St Mary, Strand 11,
     Savoy, TR17, QW19, and UG17 into a cohesive late-autumn/winter London palette
     with AO interior depth, high-frequency leaf-cluster bump, and subtle SSS.
  2. Grounded 360-degree distant London skyline: 300+ varied urban blocks plus
     recognizable City of London, Canary Wharf, and Southwark/Shard tower clusters,
     all grounded down to base_z = -25.0 m so no floating blocks or hard sky cuts occur.
  3. City life & human scale: raycast-grounded London double-decker buses and black
     cabs with footprint clearance checks on verified carriageways, plus small clusters
     of winter-coat pedestrian silhouettes on verified Yorkstone/paving footways.
  4. Foreground moored barges & Thames launches: measures the moored barges in
     '04 River | launches and ships' and dresses them with deck stanchions/railings,
     mullioned warm-lit cabin glazing, wheelhouses, lifebuoys, tyre fenders, mooring
     bollards, roof vents, and waterline weathering; adds 4 sleek Thames commuter
     launches with tapered hulls, navigation lights, and feathered V-wake ribbons.
"""

import math
import os
import random
from mathutils import Euler, Matrix, Vector

import bmesh
import bpy


# ---------------------------------------------------------------------------
# Shader node graph helper
# ---------------------------------------------------------------------------

class _NG:
    def __init__(self, nt):
        self.nt = nt
        self._new_node = getattr(nt.nodes, 'new')
        self._new_link = getattr(nt.links, 'new')

    def node(self, bl_id, label=None):
        nd = self._new_node(bl_id)
        if label:
            nd.label = label
        return nd

    def wire(self, src, dst):
        self._new_link(src, dst)

    def _set(self, sock, val):
        if hasattr(val, 'node'):
            self.wire(val, sock)
        else:
            sock.default_value = val

    def math(self, op, a, b=None, clamp=False):
        nd = self.node('ShaderNodeMath')
        nd.operation = op
        nd.use_clamp = clamp
        self._set(nd.inputs[0], a)
        if b is not None:
            self._set(nd.inputs[1], b)
        return nd.outputs[0]

    def vmath(self, op, a, b=None):
        nd = self.node('ShaderNodeVectorMath')
        nd.operation = op
        self._set(nd.inputs[0], a)
        if b is not None:
            self._set(nd.inputs[1], b)
        return nd.outputs[0]

    def remap(self, val, fmin, fmax, tmin, tmax, smooth=True):
        nd = self.node('ShaderNodeMapRange')
        nd.clamp = True
        nd.interpolation_type = 'SMOOTHERSTEP' if smooth else 'LINEAR'
        self._set(nd.inputs[0], val)
        nd.inputs[1].default_value = fmin
        nd.inputs[2].default_value = fmax
        nd.inputs[3].default_value = tmin
        nd.inputs[4].default_value = tmax
        return nd.outputs[0]

    def mix_rgb(self, fac, a, b, blend='MIX', clamp=True):
        nd = self.node('ShaderNodeMix')
        nd.data_type = 'RGBA'
        nd.blend_type = blend
        nd.clamp_factor = True
        nd.clamp_result = clamp
        self._set(nd.inputs[0], fac)
        self._set(nd.inputs[6], a)
        self._set(nd.inputs[7], b)
        return nd.outputs[2]

    def noise(self, vec, scale, detail=5.0, rough=0.58, distort=0.0):
        nd = self.node('ShaderNodeTexNoise')
        self._set(nd.inputs['Vector'], vec)
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = distort
        return nd.outputs['Fac']

    def bump(self, height, strength=0.25, dist=0.02, normal=None):
        nd = self.node('ShaderNodeBump')
        nd.inputs['Strength'].default_value = strength
        nd.inputs['Distance'].default_value = dist
        self._set(nd.inputs['Height'], height)
        if normal is not None:
            self.wire(normal, nd.inputs['Normal'])
        return nd.outputs['Normal']


def _clear_and_bsdf(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = _NG(nt)
    bsdf = g.node('ShaderNodeBsdfPrincipled', 'Principled')
    out = g.node('ShaderNodeOutputMaterial', 'Output')
    g.wire(bsdf.outputs['BSDF'], out.inputs['Surface'])
    geom = g.node('ShaderNodeNewGeometry', 'World Geom')
    return g, bsdf, geom


def _get_or_replace_collection(scene, col_name):
    old = bpy.data.collections.get(col_name)
    if old is not None:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(old)
    col = bpy.data.collections.new(col_name)
    scene.collection.children.link(col)
    return col


def _make_simple_mat(mat_name, color, rough=0.45, metal=0.0, coat=0.0,
                     emit_col=None, emit_str=0.0, alpha=1.0):
    old = bpy.data.materials.get(mat_name)
    if old is not None:
        mat = old
    else:
        mat = bpy.data.materials.new(mat_name)
    _, bsdf, _ = _clear_and_bsdf(mat)
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
    if emit_col is not None and emit_str > 0.0:
        bsdf.inputs['Emission Color'].default_value = emit_col
        bsdf.inputs['Emission Strength'].default_value = emit_str
    if alpha < 1.0 and 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha
    return mat


def _add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx, rot_z=0.0, rot_x=0.0, rot_y=0.0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res['verts']
    m = Matrix.Translation((cx, cy, cz))
    if rot_z != 0.0:
        m = m @ Matrix.Rotation(rot_z, 4, 'Z')
    if rot_y != 0.0:
        m = m @ Matrix.Rotation(rot_y, 4, 'Y')
    if rot_x != 0.0:
        m = m @ Matrix.Rotation(rot_x, 4, 'X')
    m = m @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


def _add_cylinder(bm, cx, cy, cz, radius, depth, mat_idx, segments=10,
                  rot_x=0.0, rot_y=0.0, rot_z=0.0):
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=depth
    )
    verts = res['verts']
    m = Matrix.Translation((cx, cy, cz))
    if rot_z != 0.0:
        m = m @ Matrix.Rotation(rot_z, 4, 'Z')
    if rot_y != 0.0:
        m = m @ Matrix.Rotation(rot_y, 4, 'Y')
    if rot_x != 0.0:
        m = m @ Matrix.Rotation(rot_x, 4, 'X')
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    return verts


# ---------------------------------------------------------------------------
# 1. Cohesive Late-Autumn / Winter London Foliage & Park Lawn Materials
# ---------------------------------------------------------------------------

# Verified vegetation foliage materials across all scene layers (excludes doors,
# gold leaf, limestone carvings, painted woodwork, traffic signals, and copper).
_FOLIAGE_EXACT_NAMES = {
    'R256 | leaf0',
    'R256 | leaf1',
    'R256 | leaf2',
    'R256 | leaf3',
    'R256 | leaf4',
    'R256 | leaf5',
    'KCL | Plane | olive canopy',
    'KCL | Plane | shaded leaves',
    'KCL | Plane | ochre tips',
    'R14 | East \u2022 leaf',
    'H17 | leaf',
    'H17 | russet leaf',
    'H17 | reed',
    'MT17 | ilex',
    'MT17 | olive',
    'MT17 | sage',
    'MT17 | moss',
    'St Mary \u00b7 hedge',
    'St Mary \u00b7 leaf',
    'St Mary \u00b7 leaf2',
    'St Mary \u00b7 leaf3',
    'Strand 11 | Fern tip',
    'Strand 11 | Woodrush',
    'KCL \u00b7 Boxwood \u00b7 clipped',
    'KCL \u00b7 Ivy \u00b7 winter green',
    'KCL \u00b7 Shrubs \u00b7 silver tips',
    'R16 SCD garden | dark rush',
    'R16 SCD garden | sage',
    'R16 SCD garden | winter sedge',
    'R16 Savoy F | holly',
    'TR17 | Last leaves \u00b7 cold ochre',
    'TR17 | Last leaves \u00b7 damp olive',
    'TR17 | Last leaves \u00b7 russet',
    'UG17 | moss',
    'BG19 | dull yellow leaves',
    'BG19 | wet umber leaves',
}

# Verified lawn, park turf, and grass verge materials across all scene layers.
_LAWN_EXACT_NAMES = {
    'R256 | lawn',
    'R14 | East \u2022 turf',
    'R15 Savoy | damp muted churchyard turf',
    'Savoy west | damp winter lawn study',
    'BG19 | cut winter grass',
    'BG19 | green tillers',
    'BG20 | East \u00b7 trodden verge',
    'BG20 | West \u00b7 threadbare sward',
    'MT17 | verge',
    'Strand 11 | Grazed lawn',
    'QW19 | Late-season turf in the rear verge',
}


def _build_winter_foliage_shader(mat, variant_idx=0, is_evergreen=False):
    g, bsdf, geom = _clear_and_bsdf(mat)
    pos = geom.outputs['Position']

    if is_evergreen:
        # Muted damp winter holly / yew / ivy / boxwood
        palettes = [
            ((0.032, 0.048, 0.028, 1.0), (0.068, 0.082, 0.044, 1.0)),
            ((0.038, 0.052, 0.030, 1.0), (0.076, 0.088, 0.048, 1.0)),
        ]
    else:
        # Desaturated late-November / December London plane & park canopy palette
        # Low-value olive-umber, withered russet, damp bronze, muted ochre
        palettes = [
            ((0.052, 0.055, 0.030, 1.0), (0.125, 0.098, 0.048, 1.0)),  # muted olive-bronze
            ((0.068, 0.050, 0.028, 1.0), (0.145, 0.088, 0.042, 1.0)),  # damp russet-umber
            ((0.042, 0.052, 0.030, 1.0), (0.095, 0.092, 0.048, 1.0)),  # deep winter olive
            ((0.078, 0.062, 0.032, 1.0), (0.162, 0.112, 0.050, 1.0)),  # withered cold ochre
            ((0.056, 0.048, 0.028, 1.0), (0.118, 0.082, 0.040, 1.0)),  # weathered bronze
            ((0.046, 0.056, 0.032, 1.0), (0.105, 0.095, 0.052, 1.0)),  # muted sage-umber
        ]
    c_lo, c_hi = palettes[variant_idx % len(palettes)]

    # Multi-scale canopy clumping breaks up low-poly sphere facets
    macro = g.noise(pos, 1.6, detail=5.0, rough=0.65, distort=0.25)
    cluster = g.noise(pos, 6.5, detail=6.0, rough=0.72)
    leaf_fine = g.noise(pos, 18.0, detail=7.0, rough=0.75)

    col = g.mix_rgb(macro, c_lo, c_hi)
    # Mix subtle dark twig/shadow pockets within leaf clusters
    pocket = g.remap(cluster, 0.25, 0.58, 0.0, 0.42)
    col = g.mix_rgb(pocket, col, (0.028, 0.026, 0.018, 1.0))

    # Deep interior Ambient Occlusion so proxy tree spheres gain realistic depth
    ao = g.node('ShaderNodeAmbientOcclusion')
    ao.samples = 6
    ao.inputs['Distance'].default_value = 2.4
    g.wire(col, ao.inputs['Color'])
    ao_fac = g.remap(ao.outputs['AO'], 0.12, 0.94, 0.34, 1.0)
    col = g.mix_rgb(ao_fac, (0.022, 0.021, 0.016, 1.0), col)

    rough = g.remap(leaf_fine, 0.2, 0.8, 0.58, 0.84)

    g.wire(col, bsdf.inputs['Base Color'])
    g.wire(rough, bsdf.inputs['Roughness'])
    if 'Subsurface Weight' in bsdf.inputs:
        bsdf.inputs['Subsurface Weight'].default_value = 0.12
        bsdf.inputs['Subsurface Scale'].default_value = 0.06
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.35

    # Combined medium cluster + high-frequency leaf-cluster bump
    bump_h = g.math('ADD', g.math('MULTIPLY', cluster, 0.45),
                    g.math('MULTIPLY', leaf_fine, 0.55))
    nrm = g.bump(bump_h, strength=0.82, dist=0.18)
    g.wire(nrm, bsdf.inputs['Normal'])


def _build_winter_lawn_shader(mat):
    g, bsdf, geom = _clear_and_bsdf(mat)
    pos = geom.outputs['Position']

    macro = g.noise(pos, 0.14, detail=4.0, rough=0.60, distort=0.15)
    litter = g.noise(pos, 0.65, detail=5.0, rough=0.68)
    blades = g.noise(pos, 32.0, detail=7.0, rough=0.72)

    # Muted damp winter London park sward (eliminates cartoon lime-green turf)
    turf = g.mix_rgb(macro, (0.042, 0.058, 0.028, 1.0), (0.082, 0.094, 0.046, 1.0))

    # Scattered fallen autumn leaf-litter & trodden damp earth patches
    litter_mask = g.remap(litter, 0.56, 0.78, 0.0, 0.48)
    turf = g.mix_rgb(litter_mask, turf, (0.088, 0.062, 0.030, 1.0))

    # Fine grass blade shading variation
    blade_dark = g.remap(blades, 0.25, 0.72, 0.0, 0.35)
    turf = g.mix_rgb(blade_dark, turf, (0.032, 0.038, 0.020, 1.0))

    # AO darkening along garden kerbs, tree trunks, and walls
    ao = g.node('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 1.4
    g.wire(turf, ao.inputs['Color'])
    ao_fac = g.remap(ao.outputs['AO'], 0.15, 0.95, 0.52, 1.0)
    turf = g.mix_rgb(ao_fac, (0.025, 0.024, 0.016, 1.0), turf)

    rough = g.remap(macro, 0.2, 0.8, 0.74, 0.92)

    g.wire(turf, bsdf.inputs['Base Color'])
    g.wire(rough, bsdf.inputs['Roughness'])
    if 'Subsurface Weight' in bsdf.inputs:
        bsdf.inputs['Subsurface Weight'].default_value = 0.06
        bsdf.inputs['Subsurface Scale'].default_value = 0.04
    g.wire(g.bump(blades, strength=0.34, dist=0.035), bsdf.inputs['Normal'])


def unify_foliage_and_lawns():
    """Unify all bright/cartoon foliage and park lawn materials into winter London tones."""
    n_foliage = 0
    n_lawn = 0
    evergreen_hints = ('ilex', 'holly', 'boxwood', 'ivy', 'hedge', 'sedge', 'rush', 'moss')

    for idx, mat in enumerate(bpy.data.materials):
        mname = mat.name
        if mname in _LAWN_EXACT_NAMES:
            _build_winter_lawn_shader(mat)
            n_lawn += 1
        elif mname in _FOLIAGE_EXACT_NAMES:
            low = mname.lower()
            is_eg = any(k in low for k in evergreen_hints)
            v_idx = int(mname[-1]) if mname[-1].isdigit() else idx
            _build_winter_foliage_shader(mat, variant_idx=v_idx, is_evergreen=is_eg)
            n_foliage += 1

    return n_foliage, n_lawn


# ---------------------------------------------------------------------------
# 2. Grounded Multi-Layered 360-Degree Distant London Skyline
# ---------------------------------------------------------------------------

def _build_skyline_materials():
    # Urban fabric: muted limestone / warm London brick haze silhouette
    m_urban = bpy.data.materials.get('CityLife | SkylineUrban')
    if m_urban is None:
        m_urban = bpy.data.materials.new('CityLife | SkylineUrban')
    g, bsdf, geom = _clear_and_bsdf(m_urban)
    pos = geom.outputs['Position']
    n = g.noise(pos, 0.012, detail=3.0, rough=0.55)
    col = g.mix_rgb(n, (0.10, 0.12, 0.155, 1.0), (0.14, 0.155, 0.185, 1.0))
    g.wire(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.90

    # Distant tower silhouette material: deep matte cool slate-blue (no glaring sun slabs)
    m_tower = bpy.data.materials.get('CityLife | SkylineTower')
    if m_tower is None:
        m_tower = bpy.data.materials.new('CityLife | SkylineTower')
    gt, bsdft, geomt = _clear_and_bsdf(m_tower)
    post = geomt.outputs['Position']
    nt = gt.noise(post, 0.018, detail=3.0, rough=0.55)
    col_t = gt.mix_rgb(nt, (0.095, 0.115, 0.155, 1.0), (0.13, 0.148, 0.185, 1.0))
    gt.wire(col_t, bsdft.inputs['Base Color'])
    bsdft.inputs['Roughness'].default_value = 0.88
    bsdft.inputs['Metallic'].default_value = 0.0

    return m_urban, m_tower


def _add_tapered_tower(bm, cx, cy, base_z, top_z, w, d, ang, mat_idx,
                       taper=0.72, crown_style='stepped'):
    """Create a grounded tower from base_z to top_z with architectural silhouette."""
    h_main = (top_z - base_z) * (0.86 if crown_style != 'spire' else 1.0)
    if crown_style == 'spire':
        # Slender tapered glass spire (e.g., The Shard silhouette)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=4,
            radius1=max(w, d) * 0.58, radius2=max(w, d) * 0.08,
            depth=(top_z - base_z)
        )
        m = (Matrix.Translation((cx, cy, base_z + (top_z - base_z) * 0.5))
             @ Matrix.Rotation(ang + math.pi * 0.25, 4, 'Z'))
        bmesh.ops.transform(bm, matrix=m, verts=res['verts'])
        for v in res['verts']:
            for f in v.link_faces:
                f.material_index = mat_idx
        return

    if crown_style == 'gherkin':
        # Tapered dome tower silhouette (30 St Mary Axe)
        h_tot = top_z - base_z
        _add_cylinder(bm, cx, cy, base_z + h_tot * 0.42, w * 0.52, h_tot * 0.84, mat_idx, segments=12)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=w * 0.50, radius2=w * 0.10, depth=h_tot * 0.22
        )
        bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, base_z + h_tot * 0.90)), verts=res['verts'])
        for v in res['verts']:
            for f in v.link_faces:
                f.material_index = mat_idx
        return

    if crown_style == 'pyramid':
        # One Canada Square pyramid cap
        _add_box(bm, cx, cy, base_z + h_main * 0.5, d, w, h_main, mat_idx, rot_z=ang)
        h_cap = (top_z - base_z) - h_main
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=4,
            radius1=max(w, d) * 0.68, radius2=0.5, depth=h_cap
        )
        m = (Matrix.Translation((cx, cy, base_z + h_main + h_cap * 0.5))
             @ Matrix.Rotation(ang + math.pi * 0.25, 4, 'Z'))
        bmesh.ops.transform(bm, matrix=m, verts=res['verts'])
        for v in res['verts']:
            for f in v.link_faces:
                f.material_index = mat_idx
        return

    # Default stepped / setback corporate tower
    _add_box(bm, cx, cy, base_z + h_main * 0.5, d, w, h_main, mat_idx, rot_z=ang)
    h_cap = (top_z - base_z) - h_main
    if h_cap > 2.0:
        _add_box(bm, cx, cy, base_z + h_main + h_cap * 0.5,
                 d * taper, w * taper, h_cap, mat_idx, rot_z=ang)


def build_distant_london_skyline(col):
    """Build a grounded 360-degree multi-layered London horizon & tower skyline."""
    m_urban, m_tower = _build_skyline_materials()
    bm = bmesh.new()
    rng = random.Random(20261220)
    base_z = -25.0
    n_blocks = 0

    # Ring 1: Inner urban continuity belt (136 blocks, r = 980..1240m)
    n_inner = 136
    for k in range(n_inner):
        ang = (2.0 * math.pi * k) / n_inner + rng.uniform(-0.012, 0.012)
        rad = rng.uniform(980.0, 1240.0)
        cx = math.cos(ang) * rad
        cy = math.sin(ang) * rad
        w = rng.uniform(44.0, 88.0)
        d = rng.uniform(36.0, 74.0)
        # Keep North/West continuous mid-low (18-36m) so horizon blends softly into cool mist
        sector_boost = 1.12 if (-0.25 < ang < 0.20) else 0.92
        top_z = rng.uniform(18.0, 36.0) * sector_boost
        h = top_z - base_z
        _add_box(bm, cx, cy, base_z + h * 0.5, d, w, h, 0, rot_z=ang)
        if rng.random() < 0.45:
            # Roof setback / plant room cap for silhouette variety
            cap_h = rng.uniform(3.5, 9.5)
            _add_box(bm, cx, cy, top_z + cap_h * 0.5, d * 0.62, w * 0.62, cap_h, 0, rot_z=ang)
        n_blocks += 1

    # Ring 2: Outer metropolitan horizon belt (156 blocks, r = 1240..1680m)
    n_outer = 156
    for k in range(n_outer):
        ang = (2.0 * math.pi * (k + 0.5)) / n_outer + rng.uniform(-0.010, 0.010)
        rad = rng.uniform(1240.0, 1680.0)
        cx = math.cos(ang) * rad
        cy = math.sin(ang) * rad
        w = rng.uniform(62.0, 120.0)
        d = rng.uniform(48.0, 96.0)
        top_z = rng.uniform(20.0, 38.0)
        h = top_z - base_z
        _add_box(bm, cx, cy, base_z + h * 0.5, d, w, h, 0, rot_z=ang)
        n_blocks += 1

    # Recognizable distant London tower clusters (all grounded to base_z = -25m)
    # Angles in radians: 0 = East (City), pi/2 = North (Holborn/King's Cross),
    # -pi/2 = South (Southwark/Waterloo), pi = West (Westminster)
    # Geographically accurate distant London silhouettes ONLY in true East (City, 0..12 deg)
    # and true Southeast (Southwark / The Shard, -25..-45 deg). North/West stay clean low-mid urban belt,
    # and the Strand/St Clement Danes eastern sightline (~13..28 deg) is kept clear of distracting towers.
    landmark_towers = [
        # --- City of London (true East, 0 to +11 deg) ---
        (math.radians(3.5),  1520.0, 34.0, 32.0, 165.0, 'stepped'),
        (math.radians(6.5),  1560.0, 30.0, 30.0, 148.0, 'stepped'),
        (math.radians(9.5),  1580.0, 28.0, 28.0, 134.0, 'gherkin'),
        (math.radians(1.0),  1490.0, 32.0, 30.0, 126.0, 'stepped'),
        (math.radians(-2.5), 1640.0, 34.0, 32.0, 138.0, 'stepped'),
        # --- Southwark / The Shard (true Southeast, -26 to -44 deg) ---
        (math.radians(-34.0), 1480.0, 28.0, 28.0, 195.0, 'spire'),    # The Shard (slender)
        (math.radians(-27.5), 1360.0, 30.0, 28.0, 128.0, 'stepped'),  # One Blackfriars
        (math.radians(-41.0), 1440.0, 30.0, 28.0, 114.0, 'stepped'),
    ]

    for ang, rad, w, d, top_z, style in landmark_towers:
        cx = math.cos(ang) * rad
        cy = math.sin(ang) * rad
        _add_tapered_tower(bm, cx, cy, base_z, top_z, w, d, ang, 1, crown_style=style)
        n_blocks += 1

    sky_me = bpy.data.meshes.new('CityLife | DistantSkylineMesh')
    bm.to_mesh(sky_me)
    bm.free()
    sky_me.materials.append(m_urban)
    sky_me.materials.append(m_tower)

    sky_obj = bpy.data.objects.new('CityLife | Distant London Skyline Belt', sky_me)
    col.objects.link(sky_obj)
    return n_blocks


# ---------------------------------------------------------------------------
# 3. Raycast-Grounded London Buses, Black Cabs & Winter Pedestrians
# ---------------------------------------------------------------------------

def _build_vehicle_meshes():
    m_bus = _make_simple_mat('CityLife | LondonBusRed', (0.42, 0.020, 0.018, 1.0),
                             rough=0.20, coat=0.90)
    m_cab = _make_simple_mat('CityLife | BlackCabBody', (0.022, 0.024, 0.028, 1.0),
                             rough=0.16, coat=0.95)
    m_glass_bus = _make_simple_mat('CityLife | BusGlassWarm', (0.035, 0.038, 0.045, 1.0),
                                   rough=0.06, coat=0.65,
                                   emit_col=(1.0, 0.62, 0.24, 1.0), emit_str=0.85)
    m_glass_cab = _make_simple_mat('CityLife | CabGlassDark', (0.025, 0.032, 0.042, 1.0),
                                   rough=0.06, coat=0.65)
    m_head = _make_simple_mat('CityLife | VehHeadlight', (1.0, 0.92, 0.76, 1.0),
                              rough=0.10, emit_col=(1.0, 0.90, 0.70, 1.0), emit_str=26.0)
    m_tail = _make_simple_mat('CityLife | VehTaillight', (0.78, 0.025, 0.018, 1.0),
                              rough=0.10, emit_col=(1.0, 0.08, 0.03, 1.0), emit_str=20.0)
    m_amber = _make_simple_mat('CityLife | VehAmberSign', (0.85, 0.45, 0.06, 1.0),
                               rough=0.15, emit_col=(1.0, 0.56, 0.12, 1.0), emit_str=10.0)
    m_trim = _make_simple_mat('CityLife | VehDarkTrim', (0.030, 0.032, 0.035, 1.0), rough=0.78)

    # London Double-Decker Bus (+X forward, L=10.6m, W=2.48m, H=4.36m)
    bm_b = bmesh.new()
    _add_box(bm_b, 0.0, 0.0, 2.26, 10.50, 2.46, 3.82, 0)         # main red body
    _add_box(bm_b, 0.0, 0.0, 4.24, 10.10, 2.32, 0.18, 0)         # stepped roof crown
    _add_box(bm_b, 0.0, 0.0, 4.35, 9.40, 2.08, 0.08, 0)          # upper roof bevel
    _add_box(bm_b, 0.0, 0.0, 0.36, 10.58, 2.48, 0.16, 7)         # lower skirt / bumper
    # Upper & lower deck window bands
    _add_box(bm_b, 0.15, 0.0, 3.44, 9.65, 2.50, 0.92, 1)
    _add_box(bm_b, -0.10, 0.0, 1.70, 8.80, 2.50, 0.86, 1)
    # Window mullions & pillar dividers
    for px in (-4.1, -2.5, -0.9, 0.7, 2.3, 3.9):
        _add_box(bm_b, px, 0.0, 3.44, 0.12, 2.53, 0.96, 7)
        _add_box(bm_b, px, 0.0, 1.70, 0.12, 2.53, 0.90, 7)
    # Front upper & lower windshields + amber route destination blind
    _add_box(bm_b, 5.25, 0.0, 3.44, 0.08, 2.24, 0.86, 1)
    _add_box(bm_b, 5.25, 0.0, 1.66, 0.08, 2.24, 1.06, 1)
    _add_box(bm_b, 5.26, 0.0, 2.48, 0.08, 1.48, 0.28, 6)         # destination display
    # Headlights & taillights
    for sy in (-0.88, 0.88):
        _add_box(bm_b, 5.27, sy, 0.76, 0.08, 0.32, 0.20, 2)
        _add_box(bm_b, -5.27, sy, 0.82, 0.08, 0.30, 0.24, 3)
    # Wheels (cylindrical tires)
    for wx in (-3.25, 3.10):
        for wy in (-1.16, 1.16):
            _add_cylinder(bm_b, wx, wy, 0.48, 0.48, 0.30, 7, segments=12, rot_x=math.pi * 0.5)

    bus_me = bpy.data.meshes.new('CityLife | LondonBusMesh')
    bm_b.to_mesh(bus_me)
    bm_b.free()
    for m in (m_bus, m_glass_bus, m_head, m_tail, m_glass_cab, m_cab, m_amber, m_trim):
        bus_me.materials.append(m)

    # London Black Cab (+X forward, L=4.55m, W=1.82m, H=1.82m)
    bm_c = bmesh.new()
    _add_box(bm_c, 0.0, 0.0, 0.66, 4.48, 1.80, 0.74, 0)          # lower body
    _add_box(bm_c, -0.28, 0.0, 1.34, 2.58, 1.66, 0.68, 0)        # cabin greenhouse
    _add_box(bm_c, -0.28, 0.0, 1.70, 2.34, 1.48, 0.08, 0)        # roof crown
    _add_box(bm_c, -0.28, 0.0, 1.34, 2.36, 1.70, 0.44, 1)        # side glazing
    _add_box(bm_c, 0.98, 0.0, 1.30, 0.14, 1.54, 0.46, 1, rot_y=-0.22)  # raked windshield
    _add_box(bm_c, -1.56, 0.0, 1.32, 0.10, 1.48, 0.42, 1)        # rear window
    _add_box(bm_c, 0.88, 0.0, 1.78, 0.20, 0.44, 0.14, 4)         # amber TAXI roof light
    _add_box(bm_c, 2.25, 0.0, 0.56, 0.08, 0.86, 0.34, 5)         # front grille
    for sy in (-0.64, 0.64):
        _add_box(bm_c, 2.26, sy, 0.68, 0.08, 0.26, 0.18, 2)
        _add_box(bm_c, -2.26, sy, 0.70, 0.08, 0.24, 0.18, 3)
    for wx in (-1.36, 1.36):
        for wy in (-0.84, 0.84):
            _add_cylinder(bm_c, wx, wy, 0.34, 0.34, 0.24, 5, segments=10, rot_x=math.pi * 0.5)

    cab_me = bpy.data.meshes.new('CityLife | BlackCabMesh')
    bm_c.to_mesh(cab_me)
    bm_c.free()
    for m in (m_cab, m_glass_cab, m_head, m_tail, m_amber, m_trim):
        cab_me.materials.append(m)

    return bus_me, cab_me


def _build_pedestrian_meshes():
    """Build 4 tasteful dark winter-coat pedestrian silhouette meshes (height 1.66..1.82m)."""
    coat_specs = [
        ('CityLife | PedCoatCharcoal', (0.045, 0.047, 0.052, 1.0), 1.78, 0.12),
        ('CityLife | PedCoatNavy',     (0.032, 0.042, 0.068, 1.0), 1.72, 0.10),
        ('CityLife | PedCoatCamel',    (0.165, 0.122, 0.078, 1.0), 1.68, 0.04),
        ('CityLife | PedCoatBurgundy', (0.115, 0.036, 0.042, 1.0), 1.75, 0.14),
    ]
    m_trouser = _make_simple_mat('CityLife | PedTrouserDark', (0.032, 0.033, 0.036, 1.0), rough=0.86)
    m_skin = _make_simple_mat('CityLife | PedSkinMuted', (0.34, 0.25, 0.20, 1.0), rough=0.72)
    m_hair = _make_simple_mat('CityLife | PedHairDark', (0.045, 0.035, 0.028, 1.0), rough=0.82)

    meshes = []
    for idx, (mname, coat_col, height, stride) in enumerate(coat_specs):
        m_coat = _make_simple_mat(mname, coat_col, rough=0.82)
        s = height / 1.75
        bm = bmesh.new()
        # Legs in subtle walking stride along +X
        _add_box(bm, stride * s, -0.09 * s, 0.40 * s, 0.13 * s, 0.13 * s, 0.80 * s, 1, rot_y=stride * 0.8)
        _add_box(bm, -stride * s, 0.09 * s, 0.40 * s, 0.13 * s, 0.13 * s, 0.80 * s, 1, rot_y=-stride * 0.8)
        # Tailored winter overcoat (knee-length tapered silhouette)
        _add_box(bm, 0.0, 0.0, 0.98 * s, 0.26 * s, 0.44 * s, 0.72 * s, 0)
        _add_box(bm, 0.0, 0.0, 1.36 * s, 0.24 * s, 0.46 * s, 0.16 * s, 0)  # shoulders
        # Arms slightly angled at sides
        _add_box(bm, -stride * 0.6 * s, -0.26 * s, 1.08 * s, 0.10 * s, 0.10 * s, 0.54 * s, 0, rot_y=-stride * 0.5)
        _add_box(bm, stride * 0.6 * s, 0.26 * s, 1.08 * s, 0.10 * s, 0.10 * s, 0.54 * s, 0, rot_y=stride * 0.5)
        # Head & hair cap
        _add_cylinder(bm, 0.0, 0.0, 1.57 * s, 0.095 * s, 0.21 * s, 2, segments=8)
        _add_cylinder(bm, -0.01 * s, 0.0, 1.63 * s, 0.102 * s, 0.11 * s, 3, segments=8)

        me = bpy.data.meshes.new(f'CityLife | PedestrianMesh_{idx:02d}')
        bm.to_mesh(me)
        bm.free()
        for m in (m_coat, m_trouser, m_skin, m_hair):
            me.materials.append(m)
        meshes.append(me)
    return meshes


def _is_road_hit(obj, norm):
    if obj is None or norm.z < 0.96:
        return False
    m = obj.active_material
    mname = m.name.lower() if m else ''
    oname = obj.name.lower()
    if any(bad in oname for bad in ('cinema |', 'citylife |', 'footway', 'paving', 'garden', 'lawn')):
        return False
    road_keys = ('asphalt', 'tarmac', 'lane', 'bus_lane', 'road', 'carriageway')
    return any(k in mname or k in oname for k in road_keys)


def _is_sidewalk_hit(obj, norm):
    if obj is None or norm.z < 0.96:
        return False
    m = obj.active_material
    mname = m.name.lower() if m else ''
    oname = obj.name.lower()
    if any(bad in oname or bad in mname for bad in (
        'cinema |', 'citylife |', 'asphalt', 'tarmac', 'carriageway', 'bus_lane',
        'lawn', 'turf', 'grass', 'water', 'thames', 'roof', 'pontoon', 'barge'
    )):
        return False
    walk_keys = ('york', 'paving', 'footway', 'pavement', 'flags', 'plaza', 'cobble', 'walk', 'kerb')
    return any(k in mname or k in oname for k in walk_keys)


def _raycast_surface(scene, dg, x, y, z_start=45.0, max_dist=60.0):
    return scene.ray_cast(dg, Vector((x, y, z_start)), Vector((0.0, 0.0, -1.0)), distance=max_dist)


def _load_vehicle_kit_meshes():
    """Load pre-normalized photorealistic BlenderKit vehicle meshes (+X forward, Z=0 grounded).

    Returns (bus_me, car_specs) where car_specs is a list of (mesh, paint_slot_idx_or_None).
    Falls back to procedural _build_vehicle_meshes() if london_vehicles_kit.blend is missing.
    """
    proj_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    kit_path = os.path.join(proj_root, 'assets', 'vehicles', 'london_vehicles_kit.blend')
    if not os.path.isfile(kit_path):
        bus_me, cab_me = _build_vehicle_meshes()
        return bus_me, [(cab_me, None)], []

    wanted = ('LondonBus_DoubleDecker', 'LondonCar_AudiEtronBlack', 'LondonCar_AudiRSQ3')
    loaded = {}
    with bpy.data.libraries.load(kit_path, link=False) as (data_from, data_to):
        data_to.meshes = [n for n in wanted if n in data_from.meshes]
    for me in data_to.meshes:
        if me is not None:
            loaded[me.name] = me

    bus_me = loaded.get('LondonBus_DoubleDecker')
    etron_me = loaded.get('LondonCar_AudiEtronBlack')
    rsq3_me = loaded.get('LondonCar_AudiRSQ3')
    if bus_me is None or (etron_me is None and rsq3_me is None):
        bus_me, cab_me = _build_vehicle_meshes()
        return bus_me, [(cab_me, None)], []

    # Build 4 authentic London car paint variants for RS Q3 per-instance slot override
    rsq3_paint_slot = None
    if rsq3_me is not None:
        for idx, mat in enumerate(rsq3_me.materials):
            if mat and 'carpaint' in mat.name.lower():
                rsq3_paint_slot = idx
                break

    paint_variants = [
        _make_simple_mat('CityLife | CarPaintObsidian', (0.010, 0.011, 0.014, 1.0), metal=0.25, rough=0.14, coat=1.0),
        _make_simple_mat('CityLife | CarPaintGraphite', (0.045, 0.048, 0.055, 1.0), metal=0.35, rough=0.15, coat=1.0),
        _make_simple_mat('CityLife | CarPaintNavy',     (0.012, 0.022, 0.048, 1.0), metal=0.30, rough=0.15, coat=1.0),
        _make_simple_mat('CityLife | CarPaintSilver',   (0.220, 0.230, 0.248, 1.0), metal=0.55, rough=0.16, coat=1.0),
    ]

    car_specs = []
    if etron_me is not None:
        car_specs.append((etron_me, None))
    if rsq3_me is not None:
        car_specs.append((rsq3_me, rsq3_paint_slot))
    return bus_me, car_specs, paint_variants


def _load_pedestrian_kit_meshes():
    """Load pre-normalized photorealistic 3D-scanned pedestrian meshes (Z=0 grounded).

    Falls back to procedural _build_pedestrian_meshes() if london_pedestrians_kit.blend is missing.
    """
    proj_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    kit_path = os.path.join(proj_root, 'assets', 'pedestrians', 'london_pedestrians_kit.blend')
    if not os.path.isfile(kit_path):
        return _build_pedestrian_meshes()

    wanted = (
        'LondonPed_ManLeatherJacket',
        'LondonPed_ManDenimJacket',
        'LondonPed_ManPhone',
        'LondonPed_WomanWhiteJacket',
    )
    loaded = []
    with bpy.data.libraries.load(kit_path, link=False) as (data_from, data_to):
        data_to.meshes = [n for n in wanted if n in data_from.meshes]
    for me in data_to.meshes:
        if me is not None:
            loaded.append(me)
    return loaded if loaded else _build_pedestrian_meshes()


def add_vehicles_and_pedestrians(scene, col):
    """Spawn raycast-grounded London buses, realistic cars, and 3D-scanned pedestrians."""
    dg = bpy.context.evaluated_depsgraph_get()
    bus_me, car_specs, paint_variants = _load_vehicle_kit_meshes()
    ped_meshes = _load_pedestrian_kit_meshes()
    rng = random.Random(20261221)

    # Verified road corridors: (start_xy, end_xy, n_samples, lane_offsets)
    corridors = [
        ((-155.0, -18.0), (-135.0, -205.0), 10, (-3.4, 3.4)),   # Waterloo Bridge
        ((-145.0, -52.0), (205.0, -4.0),    18, (-3.4, 0.0, 3.4)),  # Victoria Embankment
        ((-130.0, 118.0), (245.0, 168.0),   16, (-3.2, 0.0, 3.2)),  # Strand
        ((-45.0, 212.0),  (160.0, 212.0),   10, (-3.0, 3.0)),       # Aldwych
    ]

    placed_veh = []
    n_bus = 0
    n_cab = 0

    for (x0, y0), (x1, y1), n_try, lanes in corridors:
        seg = Vector((x1 - x0, y1 - y0, 0.0))
        yaw = math.atan2(seg.y, seg.x)
        fwd = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        perp = Vector((-fwd.y, fwd.x, 0.0))

        for i in range(n_try):
            u = (i + 0.5) / n_try
            for lateral in lanes:
                px = x0 + seg.x * u + perp.x * lateral
                py = y0 + seg.y * u + perp.y * lateral
                if any((Vector((px, py, 0.0)) - q).length < 18.5 for q in placed_veh):
                    continue

                hit, loc, norm, _, obj, _ = _raycast_surface(scene, dg, px, py)
                if not hit or not _is_road_hit(obj, norm):
                    continue

                is_bus = (rng.random() < 0.34)
                half_l = 5.6 if is_bus else 2.5
                half_w = 1.35 if is_bus else 1.1

                # Verify full vehicle footprint is flat unobstructed carriageway
                ok = True
                check_offsets = (
                    (half_l, 0.0), (-half_l, 0.0),
                    (0.0, half_w), (0.0, -half_w),
                    (half_l * 0.7, half_w), (half_l * 0.7, -half_w),
                )
                for df, dl in check_offsets:
                    cx = px + fwd.x * df + perp.x * dl
                    cy = py + fwd.y * df + perp.y * dl
                    h2, l2, n2, _, o2, _ = _raycast_surface(
                        scene, dg, cx, cy, z_start=loc.z + 6.5, max_dist=10.0
                    )
                    if (not h2) or (not _is_road_hit(o2, n2)) or abs(l2.z - loc.z) > 0.45:
                        ok = False
                        break
                if not ok:
                    continue

                # Left-hand UK traffic orientation
                veh_yaw = yaw if lateral >= 0.0 else (yaw + math.pi)
                if is_bus:
                    me = bus_me
                    paint_slot = None
                    tag = f'CityLife | Bus {n_bus:02d}'
                else:
                    me, paint_slot = car_specs[n_cab % len(car_specs)]
                    tag = f'CityLife | Car {n_cab:02d}'
                vo = bpy.data.objects.new(tag, me)
                vo.location = Vector((loc.x, loc.y, loc.z + 0.005))
                vo.rotation_euler = Euler((0.0, 0.0, veh_yaw), 'XYZ')
                col.objects.link(vo)
                if paint_slot is not None and paint_variants and paint_slot < len(vo.material_slots):
                    vo.material_slots[paint_slot].link = 'OBJECT'
                    vo.material_slots[paint_slot].material = paint_variants[n_cab % len(paint_variants)]
                placed_veh.append(Vector((px, py, 0.0)))
                if is_bus:
                    n_bus += 1
                else:
                    n_cab += 1
                break

    # Tasteful winter-coat pedestrian clusters along verified sidewalks
    # (start_xy, end_xy, lateral_probes, n_stops)
    sidewalk_corridors = [
        # Victoria Embankment riverfront promenade (south & north footways)
        ((-165.0, -64.0), (225.0, -14.0), (-4.0, -1.5, 1.5, 4.0, 16.0, 19.5, 23.0), 28),
        # Strand north & south footways (visible in #05 & #14)
        ((-130.0, 110.0), (240.0, 162.0), (-11.0, -8.5, -6.5, 6.5, 9.0, 12.0), 24),
        # Waterloo Bridge east & west walkways
        ((-155.0, -25.0), (-136.0, -195.0), (-10.5, -8.5, -7.2, 7.2, 8.5, 10.5), 12),
        # Aldwych pavements
        ((-45.0, 204.0), (155.0, 204.0), (-8.0, -5.5, 5.5, 8.0, 15.0), 10),
    ]

    placed_ped = []
    n_ped = 0
    target_max_ped = 84

    for (x0, y0), (x1, y1), lat_probes, n_stops in sidewalk_corridors:
        if n_ped >= target_max_ped:
            break
        seg = Vector((x1 - x0, y1 - y0, 0.0))
        yaw = math.atan2(seg.y, seg.x)
        fwd = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        perp = Vector((-fwd.y, fwd.x, 0.0))

        for i in range(n_stops):
            if n_ped >= target_max_ped:
                break
            u = (i + rng.uniform(0.15, 0.85)) / n_stops
            for lat in lat_probes:
                if n_ped >= target_max_ped:
                    break
                bx = x0 + seg.x * u + perp.x * lat
                by = y0 + seg.y * u + perp.y * lat
                if any((Vector((bx, by, 0.0)) - q).length < 4.2 for q in placed_ped):
                    continue
                if any((Vector((bx, by, 0.0)) - q).length < 4.0 for q in placed_veh):
                    continue

                hit, loc, norm, _, obj, _ = _raycast_surface(scene, dg, bx, by)
                if not hit or not _is_sidewalk_hit(obj, norm):
                    continue
                # Must be within realistic street/bridge elevation (3.0..18.5m)
                if not (2.8 <= loc.z <= 19.0):
                    continue

                # Spawn a small cluster of 1 to 3 pedestrians
                cluster_size = rng.choice((1, 2, 2, 3))
                cluster_yaw = yaw + (0.0 if rng.random() < 0.5 else math.pi) + rng.uniform(-0.35, 0.35)
                spawned_here = 0
                for c_idx in range(cluster_size):
                    if n_ped >= target_max_ped:
                        break
                    ox = rng.uniform(-0.95, 0.95) if c_idx > 0 else 0.0
                    oy = rng.uniform(-0.95, 0.95) if c_idx > 0 else 0.0
                    px = bx + ox
                    py = by + oy
                    if any((Vector((px, py, 0.0)) - q).length < 0.62 for q in placed_ped):
                        continue
                    h2, l2, n2, _, o2, _ = _raycast_surface(
                        scene, dg, px, py, z_start=loc.z + 3.5, max_dist=6.0
                    )
                    if (not h2) or (not _is_sidewalk_hit(o2, n2)) or abs(l2.z - loc.z) > 0.35:
                        continue
                    me = ped_meshes[rng.randrange(len(ped_meshes))]
                    po = bpy.data.objects.new(f'CityLife | Ped {n_ped:03d}', me)
                    po.location = Vector((l2.x, l2.y, l2.z + 0.01))
                    po.rotation_euler = Euler((0.0, 0.0, cluster_yaw + rng.uniform(-0.25, 0.25)), 'XYZ')
                    col.objects.link(po)
                    placed_ped.append(Vector((px, py, 0.0)))
                    n_ped += 1
                    spawned_here += 1
                if spawned_here > 0:
                    break

    return n_bus, n_cab, n_ped


# ---------------------------------------------------------------------------
# 4. Foreground Moored Barges Dressing & Sleek Thames Commuter Launches
# ---------------------------------------------------------------------------

def _build_marine_materials():
    m_steel = _make_simple_mat('CityLife | MarineSteelDark', (0.055, 0.062, 0.070, 1.0),
                               rough=0.46, metal=0.72)
    m_trim = _make_simple_mat('CityLife | MarineTimberTrim', (0.14, 0.095, 0.055, 1.0),
                              rough=0.68, metal=0.0)
    m_glass = _make_simple_mat('CityLife | BargeCabinGlassWarm', (0.04, 0.045, 0.055, 1.0),
                               rough=0.06, coat=0.65,
                               emit_col=(1.0, 0.66, 0.28, 1.0), emit_str=3.4)
    m_white = _make_simple_mat('CityLife | MarineWhiteWeathered', (0.64, 0.62, 0.58, 1.0),
                               rough=0.42, coat=0.25)
    m_buoy = _make_simple_mat('CityLife | LifebuoyOrange', (0.72, 0.14, 0.03, 1.0),
                              rough=0.45, coat=0.20)
    m_rubber = _make_simple_mat('CityLife | FenderRubber', (0.030, 0.030, 0.033, 1.0),
                                rough=0.86)
    m_algae = _make_simple_mat('CityLife | HullWaterlineAlgae', (0.048, 0.058, 0.040, 1.0),
                               rough=0.22, coat=0.70)
    m_lamp = _make_simple_mat('CityLife | MarineLanternGlow', (1.0, 0.72, 0.34, 1.0),
                              rough=0.12, emit_col=(1.0, 0.72, 0.34, 1.0), emit_str=16.0)
    m_nav_r = _make_simple_mat('CityLife | NavLightPortRed', (0.9, 0.05, 0.03, 1.0),
                               rough=0.12, emit_col=(1.0, 0.08, 0.04, 1.0), emit_str=14.0)
    m_nav_g = _make_simple_mat('CityLife | NavLightStbdGreen', (0.05, 0.85, 0.22, 1.0),
                               rough=0.12, emit_col=(0.10, 1.0, 0.28, 1.0), emit_str=14.0)
    return (m_steel, m_trim, m_glass, m_white, m_buoy, m_rubber, m_algae, m_lamp, m_nav_r, m_nav_g)


def _extract_hero_moored_barges():
    """Measure moored barge hulls and cabins in '04 River | launches and ships'."""
    obj = bpy.data.objects.get('04 River | launches and ships')
    if obj is None or obj.type != 'MESH' or not obj.data:
        return []

    me = obj.data
    mats = [m.name if m else '' for m in me.materials]
    adj = {}
    for p in me.polygons:
        for v in p.vertices:
            adj.setdefault(v, []).append(p.index)

    visited = set()
    hulls = []
    cabins = []

    for p in me.polygons:
        if p.index in visited:
            continue
        stack = [p.index]
        visited.add(p.index)
        vset = set()
        mset = set()
        while stack:
            pi = stack.pop()
            poly = me.polygons[pi]
            if poly.material_index < len(mats):
                mset.add(mats[poly.material_index])
            for v in poly.vertices:
                vset.add(v)
                for np in adj[v]:
                    if np not in visited:
                        visited.add(np)
                        stack.append(np)

        pts = [obj.matrix_world @ me.vertices[vi].co for vi in vset]
        xs = [v.x for v in pts]
        ys = [v.y for v in pts]
        zs = [v.z for v in pts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        if not (-35.0 <= cx <= 265.0 and -145.0 <= cy <= -55.0):
            continue

        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        syy = sum((y - my) ** 2 for y in ys)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        yaw = 0.5 * math.atan2(2.0 * sxy, sxx - syy)
        ca, sa = math.cos(-yaw), math.sin(-yaw)
        rxs = [(x - mx) * ca - (y - my) * sa for x, y in zip(xs, ys)]
        rys = [(x - mx) * sa + (y - my) * ca for x, y in zip(xs, ys)]
        length = max(rxs) - min(rxs)
        width = max(rys) - min(rys)
        z0, z1 = min(zs), max(zs)

        if 'R256 | deck' in mset and length > 14.0:
            hulls.append({
                'cx': mx, 'cy': my, 'yaw': yaw,
                'len': length, 'wid': width, 'z0': z0, 'z1': z1,
                'cabins': [],
            })
        elif 'R256 | azure' in mset and length > 8.0:
            cabins.append({
                'cx': mx, 'cy': my, 'yaw': yaw,
                'len': length, 'wid': width, 'z0': z0, 'z1': z1,
            })

    # Attach each cabin deck to its nearest hull
    for cab in cabins:
        best_h = None
        best_d = 1e9
        for h in hulls:
            d = math.hypot(cab['cx'] - h['cx'], cab['cy'] - h['cy'])
            if d < best_d:
                best_d = d
                best_h = h
        if best_h is not None and best_d < 12.0:
            best_h['cabins'].append(cab)

    for h in hulls:
        h['cabins'].sort(key=lambda c: c['z0'])
    hulls.sort(key=lambda h: h['cx'])
    return hulls


def _dress_single_barge(col, barge_idx, info, mats):
    """Build detailed marine dressing mesh aligned to a measured moored barge."""
    bm = bmesh.new()
    L = info['len']
    W = info['wid']
    z_deck = info['z1']
    # Material indices:
    # 0=steel, 1=trim, 2=glass_warm, 3=white, 4=buoy, 5=rubber, 6=algae, 7=lamp, 8=nav_r, 9=nav_g

    # 1. Waterline algae/rust collar hugging the lower hull sides
    _add_box(bm, 0.0, 0.0, 0.22, L * 0.94, W + 0.08, 0.44, 6)
    # Timber rubbing strake around deck gunwale
    _add_box(bm, 0.0, 0.0, z_deck - 0.06, L * 0.96, W + 0.16, 0.14, 1)

    # 2. Tyre fenders hung along both hull sides
    n_fenders = max(4, int(L / 4.2))
    for i in range(n_fenders):
        fx = -L * 0.40 + (L * 0.80) * (i / max(1, n_fenders - 1))
        for sy in (-1.0, 1.0):
            _add_cylinder(bm, fx, sy * (W * 0.5 + 0.14), z_deck - 0.36,
                          0.24, 0.20, 5, segments=10, rot_x=math.pi * 0.5)

    # 3. Perimeter deck safety railings (stanchions + top/mid rails)
    rail_h = 0.98
    rail_y = W * 0.5 - 0.12
    rail_x = L * 0.44
    n_stanchions = max(6, int((2.0 * rail_x) / 2.2) + 1)
    for sy in (-1.0, 1.0):
        # Top & mid rails along port and starboard
        _add_box(bm, 0.0, sy * rail_y, z_deck + rail_h, 2.0 * rail_x, 0.05, 0.05, 0)
        _add_box(bm, 0.0, sy * rail_y, z_deck + rail_h * 0.52, 2.0 * rail_x, 0.04, 0.04, 0)
        for i in range(n_stanchions):
            sx = -rail_x + (2.0 * rail_x) * (i / max(1, n_stanchions - 1))
            _add_box(bm, sx, sy * rail_y, z_deck + rail_h * 0.5, 0.05, 0.05, rail_h, 0)
    # Bow & stern end rails
    for sx in (-rail_x, rail_x):
        _add_box(bm, sx, 0.0, z_deck + rail_h, 0.05, 2.0 * rail_y, 0.05, 0)
        _add_box(bm, sx, 0.0, z_deck + rail_h * 0.52, 0.04, 2.0 * rail_y, 0.04, 0)

    # 4. Fore & aft cast-iron mooring bollards
    for sx in (-rail_x * 0.92, rail_x * 0.92):
        for sy in (-rail_y * 0.72, rail_y * 0.72):
            _add_box(bm, sx, sy, z_deck + 0.08, 0.42, 0.24, 0.12, 0)
            _add_cylinder(bm, sx - 0.10, sy, z_deck + 0.26, 0.075, 0.28, 0, segments=8)
            _add_cylinder(bm, sx + 0.10, sy, z_deck + 0.26, 0.075, 0.28, 0, segments=8)

    # 5. Cabin saloon glazing, steel mullions, roof cornice, lifebuoys & roof vents
    top_roof_z = z_deck + 1.65
    top_cab_l = L * 0.65
    top_cab_w = W * 0.76
    for c_idx, cab in enumerate(info['cabins']):
        cl = cab['len']
        cw = cab['wid']
        cz0 = cab['z0']
        cz1 = cab['z1']
        cz_mid = 0.5 * (cz0 + cz1)
        ch = max(0.9, cz1 - cz0)
        top_roof_z = max(top_roof_z, cz1 + 0.18)
        top_cab_l = cl
        top_cab_w = cw

        # Continuous warm-lit saloon window strip recessed inside dark frame
        win_l = cl * 0.86
        win_h = ch * 0.54
        _add_box(bm, 0.0, 0.0, cz_mid + 0.06, win_l + 0.16, cw + 0.06, win_h + 0.14, 0)
        _add_box(bm, 0.0, 0.0, cz_mid + 0.06, win_l, cw + 0.10, win_h, 2)

        # Vertical steel window mullions
        n_bays = max(4, int(win_l / 1.65))
        for b in range(n_bays + 1):
            mx = -win_l * 0.5 + win_l * (b / n_bays)
            _add_box(bm, mx, 0.0, cz_mid + 0.06, 0.11, cw + 0.14, win_h + 0.16, 0)

        # Weathered timber cornice trim band around cabin roof edge
        _add_box(bm, 0.0, 0.0, cz1 + 0.09, cl + 0.42, cw + 0.42, 0.14, 1)

        # Orange lifebuoys mounted on cabin sides
        for bx in (-cl * 0.34, cl * 0.34):
            for sy in (-1.0, 1.0):
                _add_cylinder(bm, bx, sy * (cw * 0.5 + 0.10), cz_mid - 0.18,
                              0.28, 0.09, 4, segments=12, rot_x=math.pi * 0.5)
                _add_cylinder(bm, bx, sy * (cw * 0.5 + 0.11), cz_mid - 0.18,
                              0.14, 0.11, 3, segments=10, rot_x=math.pi * 0.5)

        # Warm deck bulkhead lanterns along cabin eaves
        for lx in (-cl * 0.36, 0.0, cl * 0.36):
            for sy in (-1.0, 1.0):
                _add_box(bm, lx, sy * (cw * 0.5 + 0.16), cz1 - 0.10, 0.14, 0.12, 0.22, 7)

    # 6. Raised wheelhouse / bridge cabin on top roof + roof safety rail + vents
    wh_l = min(4.2, top_cab_l * 0.24)
    wh_w = min(3.2, top_cab_w * 0.56)
    wh_x = top_cab_l * 0.22
    _add_box(bm, wh_x, 0.0, top_roof_z + 0.72, wh_l, wh_w, 1.44, 3)            # white wheelhouse
    _add_box(bm, wh_x, 0.0, top_roof_z + 1.48, wh_l + 0.38, wh_w + 0.34, 0.12, 1)  # bridge overhang
    _add_box(bm, wh_x + 0.10, 0.0, top_roof_z + 0.92, wh_l * 0.86, wh_w + 0.06, 0.58, 2)  # lit bridge glass
    _add_box(bm, wh_x + wh_l * 0.5, 0.0, top_roof_z + 0.92, 0.08, wh_w * 0.84, 0.58, 2)   # front glass
    # Port (red) & starboard (green) navigation lights on wheelhouse wings
    _add_box(bm, wh_x + wh_l * 0.3, -wh_w * 0.54, top_roof_z + 1.38, 0.18, 0.14, 0.16, 8)
    _add_box(bm, wh_x + wh_l * 0.3,  wh_w * 0.54, top_roof_z + 1.38, 0.18, 0.14, 0.16, 9)
    # Roof skylights / exhaust vents
    for vx in (-top_cab_l * 0.26, -top_cab_l * 0.08):
        _add_box(bm, vx, 0.0, top_roof_z + 0.18, 1.35, 1.05, 0.32, 0)
        _add_box(bm, vx, 0.0, top_roof_z + 0.36, 1.20, 0.90, 0.08, 2)
    # Upper roof safety rail
    ur_x = top_cab_l * 0.45
    ur_y = top_cab_w * 0.46
    for sy in (-1.0, 1.0):
        _add_box(bm, 0.0, sy * ur_y, top_roof_z + 0.86, 2.0 * ur_x, 0.04, 0.04, 0)
        for k in range(5):
            px = -ur_x + (2.0 * ur_x) * (k / 4.0)
            _add_box(bm, px, sy * ur_y, top_roof_z + 0.43, 0.04, 0.04, 0.86, 0)

    me = bpy.data.meshes.new(f'CityLife | BargeDressingMesh_{barge_idx:02d}')
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)

    bo = bpy.data.objects.new(f'CityLife | BargeDressing {barge_idx:02d}', me)
    bo.location = Vector((info['cx'], info['cy'], 0.0))
    bo.rotation_euler = Euler((0.0, 0.0, info['yaw']), 'XYZ')
    col.objects.link(bo)


def _build_feathered_wake_material():
    mat = bpy.data.materials.get('CityLife | ThamesWakeFoam')
    if mat is None:
        mat = bpy.data.materials.new('CityLife | ThamesWakeFoam')
    g, bsdf, geom = _clear_and_bsdf(mat)
    pos = geom.outputs['Position']
    # Streaky foamy water breakup so wakes never look like solid white bars
    streak_pos = g.vmath('MULTIPLY', pos, (0.35, 1.8, 1.0))
    foam_n = g.noise(streak_pos, 1.6, detail=6.0, rough=0.68, distort=0.35)
    alpha = g.remap(foam_n, 0.42, 0.78, 0.04, 0.48)
    col = g.mix_rgb(foam_n, (0.36, 0.39, 0.40, 1.0), (0.78, 0.77, 0.73, 1.0))
    g.wire(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.24
    if 'Alpha' in bsdf.inputs:
        g.wire(alpha, bsdf.inputs['Alpha'])
    return mat


def _build_thames_launch_mesh():
    m_hull = _make_simple_mat('CityLife | LaunchHullNavy', (0.045, 0.068, 0.115, 1.0),
                              rough=0.22, coat=0.78)
    m_super = _make_simple_mat('CityLife | LaunchWhite', (0.72, 0.70, 0.66, 1.0),
                               rough=0.28, coat=0.52)
    m_cabin = _make_simple_mat('CityLife | LaunchCabinGlow', (0.04, 0.045, 0.055, 1.0),
                               rough=0.06, coat=0.60,
                               emit_col=(1.0, 0.70, 0.32, 1.0), emit_str=5.2)
    m_trim = _make_simple_mat('CityLife | LaunchTrimDark', (0.04, 0.042, 0.048, 1.0), rough=0.52)
    m_nav_r = _make_simple_mat('CityLife | LaunchPortRed', (0.9, 0.05, 0.03, 1.0),
                               rough=0.10, emit_col=(1.0, 0.08, 0.03, 1.0), emit_str=16.0)
    m_nav_g = _make_simple_mat('CityLife | LaunchStbdGreen', (0.05, 0.88, 0.22, 1.0),
                               rough=0.10, emit_col=(0.10, 1.0, 0.28, 1.0), emit_str=16.0)
    m_mast = _make_simple_mat('CityLife | LaunchMastWhite', (1.0, 0.94, 0.80, 1.0),
                              rough=0.10, emit_col=(1.0, 0.94, 0.80, 1.0), emit_str=18.0)
    m_wake = _build_feathered_wake_material()

    bm = bmesh.new()
    # Tapered commuter hull (+X forward, L=24m, W=5.4m)
    _add_box(bm, -1.5, 0.0, 0.62, 18.0, 5.2, 1.45, 0)                # mid/aft hull
    # Tapered bow section
    res_bow = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=4,
        radius1=3.55, radius2=0.35, depth=6.2
    )
    m_bow = (Matrix.Translation((10.5, 0.0, 0.66))
             @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
             @ Matrix.Rotation(math.pi * 0.25, 4, 'Z')
             @ Matrix.Diagonal((0.40, 1.04, 1.0, 1.0)))
    bmesh.ops.transform(bm, matrix=m_bow, verts=res_bow['verts'])
    for v in res_bow['verts']:
        for f in v.link_faces:
            f.material_index = 0

    # Rubbing strake & aft deck
    _add_box(bm, -1.5, 0.0, 1.28, 18.4, 5.4, 0.14, 3)
    # Main passenger deckhouse with warm glowing panoramic cabin strip
    _add_box(bm, -0.6, 0.0, 2.02, 15.8, 4.4, 1.42, 1)
    _add_box(bm, -0.6, 0.0, 2.08, 13.8, 4.52, 0.74, 2)
    for mx in (-5.4, -3.2, -1.0, 1.2, 3.4, 5.4):
        _add_box(bm, mx, 0.0, 2.08, 0.14, 4.56, 0.78, 3)
    # Raised forward wheelhouse with raked windscreen
    _add_box(bm, 4.6, 0.0, 3.08, 3.8, 2.9, 0.92, 1)
    _add_box(bm, 5.2, 0.0, 3.12, 2.6, 3.00, 0.48, 2)
    # Navigation lights (port red, starboard green, masthead white)
    _add_box(bm, 5.6, -1.52, 3.35, 0.20, 0.14, 0.16, 4)
    _add_box(bm, 5.6,  1.52, 3.35, 0.20, 0.14, 0.16, 5)
    _add_cylinder(bm, 4.4, 0.0, 4.25, 0.06, 1.45, 3, segments=6)
    _add_box(bm, 4.4, 0.0, 5.02, 0.16, 0.16, 0.18, 6)

    # Angled, tapered V-wake foam ribbons trailing behind stern (17 deg Kelvin wedge)
    wake_ang = math.radians(17.0)
    for sy in (-1.0, 1.0):
        for seg_i, (wx, wy, wl, ww) in enumerate((
            (-14.5, sy * 2.2, 11.0, 0.95),
            (-23.5, sy * 4.9, 12.0, 1.45),
            (-33.0, sy * 7.8, 12.5, 1.90),
        )):
            _add_box(bm, wx, wy, 0.035, wl, ww, 0.025, 7, rot_z=sy * -wake_ang)

    me = bpy.data.meshes.new('CityLife | ThamesLaunchMesh')
    bm.to_mesh(me)
    bm.free()
    for m in (m_hull, m_super, m_cabin, m_trim, m_nav_r, m_nav_g, m_mast, m_wake):
        me.materials.append(m)
    return me


def _load_thames_launch_mesh():
    """Load photorealistic BlenderKit Thames launch mesh (+X bow, Z=0 waterline) with V-wake."""
    proj_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    kit_path = os.path.join(proj_root, 'assets', 'boats', 'london_boats_kit.blend')
    if not os.path.isfile(kit_path):
        return _build_thames_launch_mesh(), None

    launch_me = None
    with bpy.data.libraries.load(kit_path, link=False) as (data_from, data_to):
        data_to.meshes = [n for n in data_from.meshes if n == 'LondonBoat_ThamesLaunch']
    for me in data_to.meshes:
        if me is not None:
            launch_me = me
            break
    if launch_me is None:
        return _build_thames_launch_mesh(), None

    m_wake = _build_feathered_wake_material()
    bm = getattr(bmesh, 'new')()
    wake_ang = math.radians(17.0)
    for sy in (-1.0, 1.0):
        for wx, wy, wl, ww in (
            (-14.0, sy * 2.0, 10.5, 0.90),
            (-22.5, sy * 4.6, 11.5, 1.40),
            (-31.5, sy * 7.4, 12.0, 1.85),
        ):
            _add_box(bm, wx, wy, 0.035, wl, ww, 0.025, 0, rot_z=sy * -wake_ang)
    wake_me = getattr(bpy.data.meshes, 'new')('CityLife | ThamesLaunchWakeMesh')
    getattr(bm, 'to_mesh')(wake_me)
    getattr(bm, 'free')()
    wake_me.materials.append(m_wake)
    return launch_me, wake_me


def upgrade_moored_barges_and_launches(col):
    """Dress measured moored barges in the foreground Thames and spawn 4 launches."""
    marine_mats = _build_marine_materials()
    hulls = _extract_hero_moored_barges()
    for idx, info in enumerate(hulls):
        _dress_single_barge(col, idx, info, marine_mats)

    launch_me, wake_me = _load_thames_launch_mesh()
    launch_placements = [
        ((-58.0, -124.0, 0.02), math.radians(10.0)),
        ((88.0,  -132.0, 0.02), math.radians(-169.0)),
        ((-228.0, -154.0, 0.02), math.radians(14.0)),
        ((185.0, -168.0, 0.02), math.radians(-164.0)),
    ]
    mk_obj = getattr(bpy.data.objects, 'new')
    lk_obj = getattr(col.objects, 'link')
    for li, (lpos, lyaw) in enumerate(launch_placements):
        lo = mk_obj(f'CityLife | ThamesLaunch {li:02d}', launch_me)
        lo.location = Vector(lpos)
        lo.rotation_euler = Euler((0.0, 0.0, lyaw), 'XYZ')
        lk_obj(lo)
        if wake_me is not None:
            wo = mk_obj(f'CityLife | ThamesLaunchWake {li:02d}', wake_me)
            wo.location = Vector(lpos)
            wo.rotation_euler = Euler((0.0, 0.0, lyaw), 'XYZ')
            lk_obj(wo)

    return len(hulls), len(launch_placements)


# ---------------------------------------------------------------------------
# Public Entry Point
# ---------------------------------------------------------------------------

def apply_city_life_and_fixes(scene):
    """Apply all Problem #5 visual cohesion, skyline, city-life, and barge upgrades."""
    n_fol, n_lawn = unify_foliage_and_lawns()
    col = _get_or_replace_collection(scene, 'Pack | Cinematic CityLife')
    n_sky = build_distant_london_skyline(col)
    n_bus, n_cab, n_ped = add_vehicles_and_pedestrians(scene, col)
    n_barges, n_launches = upgrade_moored_barges_and_launches(col)

    print(
        f'CITY_LIFE_AND_FIXES: unified {n_fol} foliage + {n_lawn} lawn mats | '
        f'{n_sky} grounded skyline blocks | {n_bus} buses, {n_cab} cabs, '
        f'{n_ped} pedestrians | {n_barges} moored barges dressed, {n_launches} Thames launches',
        flush=True,
    )
    return {
        'foliage_mats': n_fol,
        'lawn_mats': n_lawn,
        'skyline_blocks': n_sky,
        'buses': n_bus,
        'cabs': n_cab,
        'pedestrians': n_ped,
        'moored_barges_dressed': n_barges,
        'thames_launches': n_launches,
    }

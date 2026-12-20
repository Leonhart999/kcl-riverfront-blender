"""Self-contained procedural material upgrades for R256 district and modernist slabs.

Bridges the visual gap between the hero KCL riverfront materials (kcl_lookdev.py)
and the surrounding R256 extended district + 180 Strand slabs by adding:
  - Multi-scale world-space weathering, vertical rain-wash streaks, and
    Ambient Occlusion crevice grime (~0.85 m, 4 samples) across architectural
    stone, brick, render, concrete, roofs, metals, and embankment walls.
  - Procedural TexBrick masonry courses for brick/stock/slate and subtle
    per-panel / per-storey architectural grids for large modern concrete,
    ivory, chalk, roof, and river180 slabs.
  - Realistic Thames tidal algae and wet-silt banding (z = 0.5..3.4 m) on
    embankment quay walls without checkerboard artifacts.
  - Physically plausible post-rain dampness and multi-frequency puddle masks
    (Coat Weight + Coat IOR = 1.333, darkened wet albedo, flattened puddle bump,
    and fine asphalt aggregate / paving joint micro-relief) across roads and
    pavements.

Entry point:
    apply_material_upgrades(scene)
"""

import math
import bpy


# Street-axis bearing used for paving alignment (matches kcl_lookdev.py).
_PAVING_BEARING_RAD = math.radians(14.0)

# Original Blender default diffuse_color used to detect uninitialized palettes.
_BLENDER_DEFAULT_DIFFUSE = (0.8, 0.8, 0.8)


class _NodeBuilder:
    """Thin wrapper around a Cycles/EEVEE material node tree."""

    def __init__(self, node_tree):
        self.nt = node_tree
        self._new_node = getattr(node_tree.nodes, 'new')
        self._new_link = getattr(node_tree.links, 'new')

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

    def math(self, op, a, b=None, clamp=False, label=None):
        nd = self.node('ShaderNodeMath', label)
        nd.operation = op
        nd.use_clamp = clamp
        self._set(nd.inputs[0], a)
        if b is not None:
            self._set(nd.inputs[1], b)
        return nd.outputs[0]

    def vmath(self, op, a, b=None, label=None):
        nd = self.node('ShaderNodeVectorMath', label)
        nd.operation = op
        self._set(nd.inputs[0], a)
        if b is not None:
            self._set(nd.inputs[1], b)
        return nd.outputs[0]

    def remap(self, val, fmin, fmax, tmin, tmax, smooth=True, clamp=True, label=None):
        nd = self.node('ShaderNodeMapRange', label)
        nd.clamp = clamp
        nd.interpolation_type = 'SMOOTHERSTEP' if smooth else 'LINEAR'
        self._set(nd.inputs[0], val)
        nd.inputs[1].default_value = fmin
        nd.inputs[2].default_value = fmax
        nd.inputs[3].default_value = tmin
        nd.inputs[4].default_value = tmax
        return nd.outputs[0]

    def mix_rgb(self, fac, a, b, blend='MIX', clamp=True, label=None):
        nd = self.node('ShaderNodeMix', label)
        nd.data_type = 'RGBA'
        nd.blend_type = blend
        nd.clamp_factor = True
        nd.clamp_result = clamp
        self._set(nd.inputs[0], fac)
        self._set(nd.inputs[6], a)
        self._set(nd.inputs[7], b)
        return nd.outputs[2]

    def mix_float(self, fac, a, b, clamp=True, label=None):
        nd = self.node('ShaderNodeMix', label)
        nd.data_type = 'FLOAT'
        nd.clamp_factor = True
        nd.clamp_result = clamp
        self._set(nd.inputs[0], fac)
        self._set(nd.inputs[2], a)
        self._set(nd.inputs[3], b)
        return nd.outputs[0]

    def noise(self, vec, scale, detail=5.0, rough=0.58, distort=0.0, label=None):
        nd = self.node('ShaderNodeTexNoise', label)
        self._set(nd.inputs['Vector'], vec)
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = distort
        return nd.outputs['Fac']

    def bump(self, height, strength=0.18, dist=0.015, normal=None, invert=False, label=None):
        nd = self.node('ShaderNodeBump', label)
        nd.invert = invert
        self._set(nd.inputs['Strength'], strength)
        nd.inputs['Distance'].default_value = dist
        self._set(nd.inputs['Height'], height)
        if normal is not None:
            self.wire(normal, nd.inputs['Normal'])
        return nd.outputs['Normal']

    def wall_uv(self, pos, true_normal):
        """Project world position onto each vertical wall's horizontal tangent and Z."""
        tangent = self.vmath('CROSS_PRODUCT', (0.0, 0.0, 1.0), true_normal, label='Wall Tangent')
        tan_len = self.vmath('LENGTH', tangent)
        is_horiz = self.remap(tan_len, 0.02, 0.12, 1.0, 0.0, smooth=False)

        norm_tan = self.vmath('NORMALIZE', tangent)
        u_wall = self.vmath('DOT_PRODUCT', pos, norm_tan)

        sep = self.node('ShaderNodeSeparateXYZ', 'Wall XYZ')
        self.wire(pos, sep.inputs['Vector'])

        # Safe fallback for horizontal / shallowly sloped surfaces so UV never collapses.
        u_flat = self.math('ADD',
                           self.math('MULTIPLY', sep.outputs['X'], 0.85),
                           self.math('MULTIPLY', sep.outputs['Y'], 0.52))
        v_flat = self.math('SUBTRACT',
                           self.math('MULTIPLY', sep.outputs['Y'], 0.85),
                           self.math('MULTIPLY', sep.outputs['X'], 0.52))

        u_final = self.mix_float(is_horiz, u_wall, u_flat)
        v_final = self.mix_float(is_horiz, sep.outputs['Z'], v_flat)

        comb = self.node('ShaderNodeCombineXYZ', 'Wall UV')
        self.wire(u_final, comb.inputs['X'])
        self.wire(v_final, comb.inputs['Y'])
        return comb.outputs['Vector']

    def roof_uv(self, pos, angle_rad=_PAVING_BEARING_RAD):
        """World-space rotated XY projection for roofs and horizontal paving."""
        rot = self.node('ShaderNodeVectorRotate', 'Aligned Plan UV')
        rot.rotation_type = 'AXIS_ANGLE'
        self.wire(pos, rot.inputs['Vector'])
        rot.inputs['Axis'].default_value = (0.0, 0.0, 1.0)
        rot.inputs['Angle'].default_value = angle_rad
        return rot.outputs['Vector']

    def brick_tex(self, vec, width, height, col1, col2, mortar,
                  mortar_size=0.014, mortar_smooth=0.35, offset=0.5,
                  offset_freq=2, scale=1.0, bias=0.0, label=None):
        tb = self.node('ShaderNodeTexBrick', label)
        tb.offset = offset
        tb.offset_frequency = offset_freq
        tb.squash = 1.0
        self._set(tb.inputs['Vector'], vec)
        tb.inputs['Color1'].default_value = col1
        tb.inputs['Color2'].default_value = col2
        tb.inputs['Mortar'].default_value = mortar
        tb.inputs['Scale'].default_value = scale
        tb.inputs['Mortar Size'].default_value = mortar_size
        tb.inputs['Mortar Smooth'].default_value = mortar_smooth
        tb.inputs['Bias'].default_value = bias
        tb.inputs['Brick Width'].default_value = width
        tb.inputs['Row Height'].default_value = height
        return tb.outputs['Color'], tb.outputs['Fac']


def _scale_col(col, factor):
    return (
        max(0.0, min(1.0, col[0] * factor)),
        max(0.0, min(1.0, col[1] * factor)),
        max(0.0, min(1.0, col[2] * factor)),
        1.0,
    )


def _tint_col(col, r_mul, g_mul, b_mul):
    return (
        max(0.0, min(1.0, col[0] * r_mul)),
        max(0.0, min(1.0, col[1] * g_mul)),
        max(0.0, min(1.0, col[2] * b_mul)),
        1.0,
    )


def _is_default_diffuse(rgb):
    return all(abs(rgb[i] - _BLENDER_DEFAULT_DIFFUSE[i]) < 1e-3 for i in range(3))


def _extract_base_color(mat, fallback=(0.42, 0.40, 0.36, 1.0)):
    """Safely extract and cache a material's original linear base color.

    Preserves each material's authored palette across repeated runs and avoids
    the v4 dark-stop bias when reading ColorRamp-driven R256 materials.
    """
    cached = mat.get('_r256_orig_base_color')
    if cached is not None and len(cached) >= 3:
        return (float(cached[0]), float(cached[1]), float(cached[2]), 1.0)

    extracted = None

    # 1. Inspect existing Principled BSDF Base Color socket first when unlinked.
    if mat.use_nodes and mat.node_tree:
        for nd in mat.node_tree.nodes:
            if nd.type != 'BSDF_PRINCIPLED':
                continue
            bc = nd.inputs['Base Color']
            if not bc.is_linked:
                c = tuple(bc.default_value)
                extracted = (float(c[0]), float(c[1]), float(c[2]), 1.0)
                break
            # Prefer non-default diffuse_color (build_district.py stores exact linear RGB here)
            # before falling back to linked node inspection.
            dc = tuple(mat.diffuse_color[:3])
            if not _is_default_diffuse(dc):
                extracted = (float(dc[0]), float(dc[1]), float(dc[2]), 1.0)
                break
            src = bc.links[0].from_node
            if src.type == 'TEX_BRICK':
                c1 = tuple(src.inputs['Color1'].default_value)
                c2 = tuple(src.inputs['Color2'].default_value)
                extracted = (
                    0.5 * (c1[0] + c2[0]),
                    0.5 * (c1[1] + c2[1]),
                    0.5 * (c1[2] + c2[2]),
                    1.0,
                )
                break
            if src.type == 'VALTORGB' and len(src.color_ramp.elements) >= 2:
                c1 = tuple(src.color_ramp.elements[0].color)
                c2 = tuple(src.color_ramp.elements[-1].color)
                extracted = (
                    0.5 * (c1[0] + c2[0]),
                    0.5 * (c1[1] + c2[1]),
                    0.5 * (c1[2] + c2[2]),
                    1.0,
                )
                break
            if src.type == 'MIX' and len(src.inputs) >= 8:
                c1 = tuple(src.inputs[6].default_value)
                c2 = tuple(src.inputs[7].default_value)
                extracted = (
                    0.5 * (c1[0] + c2[0]),
                    0.5 * (c1[1] + c2[1]),
                    0.5 * (c1[2] + c2[2]),
                    1.0,
                )
                break

    if extracted is None:
        dc = tuple(mat.diffuse_color[:3])
        if not _is_default_diffuse(dc):
            extracted = (float(dc[0]), float(dc[1]), float(dc[2]), 1.0)
        else:
            extracted = fallback

    mat['_r256_orig_base_color'] = [extracted[0], extracted[1], extracted[2]]
    return extracted


def _reset_material_tree(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = _NodeBuilder(nt)
    bsdf = g.node('ShaderNodeBsdfPrincipled', 'Principled BSDF')
    out = g.node('ShaderNodeOutputMaterial', 'Material Output')
    g.wire(bsdf.outputs['BSDF'], out.inputs['Surface'])
    geom = g.node('ShaderNodeNewGeometry', 'World Geometry')
    return g, bsdf, geom


def _apply_object_jitter(g, col, lo=0.94, hi=1.05):
    """Add subtle per-object tonal variation so neighboring buildings differ naturally."""
    oinfo = g.node('ShaderNodeObjectInfo', 'Object Variation')
    jit = g.remap(oinfo.outputs['Random'], 0.0, 1.0, lo, hi, smooth=False)
    return g.mix_rgb(1.0, col, jit, blend='MULTIPLY')


def _build_architectural_material(
    mat,
    base,
    *,
    r_lo=0.56,
    r_hi=0.86,
    macro_bump=0.14,
    micro_bump=0.16,
    micro_scale=42.0,
    metal_val=0.0,
    ior=1.48,
    ao_dist=0.85,
    ao_strength=0.42,
    rain_str=0.26,
    pattern='none',
    panel_size=(2.4, 3.2),
    panel_blend=0.42,
    quay_tide=False,
):
    """Build a multi-layered weathered architectural material in world space.

    Supported pattern modes:
      - 'none': continuous stone/render/metal weathering
      - 'brick': imperial/London brick courses on vertical walls
      - 'slate': overlapping slate roof courses on pitched/flat roofs
      - 'panel': stack-bond precast facade panel & storey grid for modern slabs
      - 'roof_grid': subtle membrane/panel seams & drainage staining for flat roofs
      - 'quay_granite': irregular weathered granite masonry (no checkerboard)
    """
    g, bsdf, geom = _reset_material_tree(mat)
    pos = geom.outputs['Position']
    normal = geom.outputs['Normal']
    true_normal = geom.outputs['True Normal']

    # 1. Multi-scale world-space tonal weathering (macro + mid + fine pores)
    macro = g.noise(pos, 0.11, detail=4.5, rough=0.58, distort=0.14, label='Macro Weathering')
    mid = g.noise(pos, 0.58, detail=4.0, rough=0.60, distort=0.08, label='Mid Blotches')
    micro = g.noise(pos, micro_scale, detail=6.0, rough=0.64, label='Micro Grain')

    col = g.mix_rgb(macro, _scale_col(base, 0.80), _scale_col(base, 1.13))
    col = g.mix_rgb(g.remap(mid, 0.30, 0.72, 0.0, 0.28), col, _scale_col(base, 0.72))

    # 2. Structural pattern layer (brick, slate, modern panels, roof grid, or quay granite)
    joint_fac = None
    joint_bump_str = 0.0
    joint_bump_dist = 0.008

    if pattern == 'brick':
        wuv = g.wall_uv(pos, true_normal)
        b_col, joint_fac = g.brick_tex(
            wuv,
            width=0.34,
            height=0.11,
            col1=_tint_col(base, 0.84, 0.82, 0.80),
            col2=_tint_col(base, 1.15, 1.09, 1.04),
            mortar=_scale_col(base, 0.46),
            mortar_size=0.013,
            mortar_smooth=0.35,
            offset=0.5,
            offset_freq=2,
            label='Brick Courses',
        )
        col = g.mix_rgb(0.62, col, b_col)
        joint_bump_str = 0.34
        joint_bump_dist = 0.007

    elif pattern == 'slate':
        # Combine roof XY and elevation so both pitched and flat slate roofs show courses.
        sep = g.node('ShaderNodeSeparateXYZ', 'Slate XYZ')
        g.wire(pos, sep.inputs['Vector'])
        u_s = g.math('ADD', g.math('MULTIPLY', sep.outputs['X'], 0.80),
                     g.math('MULTIPLY', sep.outputs['Y'], 0.60))
        v_s = g.math('ADD', g.math('MULTIPLY', sep.outputs['Z'], 1.35),
                     g.math('SUBTRACT', g.math('MULTIPLY', sep.outputs['Y'], 0.80),
                            g.math('MULTIPLY', sep.outputs['X'], 0.60)))
        comb = g.node('ShaderNodeCombineXYZ', 'Slate UV')
        g.wire(u_s, comb.inputs['X'])
        g.wire(v_s, comb.inputs['Y'])

        s_col, joint_fac = g.brick_tex(
            comb.outputs['Vector'],
            width=0.44,
            height=0.28,
            col1=_scale_col(base, 0.82),
            col2=_scale_col(base, 1.14),
            mortar=_scale_col(base, 0.38),
            mortar_size=0.014,
            mortar_smooth=0.25,
            offset=0.5,
            offset_freq=2,
            label='Slate Courses',
        )
        col = g.mix_rgb(0.58, col, s_col)
        joint_bump_str = 0.28
        joint_bump_dist = 0.006

    elif pattern == 'panel':
        # Architectural precast panel & per-storey grid for large modern facades.
        wuv = g.wall_uv(pos, true_normal)
        p_col, joint_fac = g.brick_tex(
            wuv,
            width=panel_size[0],
            height=panel_size[1],
            col1=_scale_col(base, 0.91),
            col2=_scale_col(base, 1.07),
            mortar=_scale_col(base, 0.48),
            mortar_size=0.024,
            mortar_smooth=0.40,
            offset=0.0,
            offset_freq=1,
            label='Facade Panel Grid',
        )
        col = g.mix_rgb(panel_blend, col, p_col)

        # Subtle per-storey horizontal spandrel/drip band (every ~3.2 m in Z).
        sep_z = g.node('ShaderNodeSeparateXYZ', 'Storey Z')
        g.wire(pos, sep_z.inputs['Vector'])
        storey_mod = g.math('MODULO', sep_z.outputs['Z'], panel_size[1])
        spandrel_band = g.remap(storey_mod, 0.0, 0.38, 0.14, 0.0, smooth=True)
        col = g.mix_rgb(spandrel_band, col, _scale_col(base, 0.56))

        joint_bump_str = 0.20
        joint_bump_dist = 0.010

    elif pattern == 'roof_grid':
        # Flat rooftop membrane/slab panels + dark ponding/drainage patches.
        ruv = g.roof_uv(pos)
        r_col, joint_fac = g.brick_tex(
            ruv,
            width=panel_size[0],
            height=panel_size[1],
            col1=_scale_col(base, 0.88),
            col2=_scale_col(base, 1.08),
            mortar=_scale_col(base, 0.46),
            mortar_size=0.030,
            mortar_smooth=0.45,
            offset=0.0,
            offset_freq=1,
            label='Roof Membrane Seams',
        )
        col = g.mix_rgb(panel_blend, col, r_col)
        pond_n = g.noise(pos, 0.22, detail=4.5, rough=0.62, distort=0.18, label='Roof Staining')
        pond_mask = g.remap(pond_n, 0.48, 0.72, 0.0, 0.34)
        col = g.mix_rgb(pond_mask, col, _scale_col(base, 0.54))
        joint_bump_str = 0.16
        joint_bump_dist = 0.008

    elif pattern == 'quay_granite':
        # Irregular domain-warped granite courses (eliminates synthetic checkerboard).
        wuv = g.wall_uv(pos, true_normal)
        warp_n = g.noise(pos, 0.35, detail=3.0, rough=0.55)
        warp_off = g.remap(warp_n, 0.0, 1.0, -0.06, 0.06)
        w_comb = g.node('ShaderNodeCombineXYZ', 'Quay Warp')
        g.wire(warp_off, w_comb.inputs['X'])
        g.wire(g.math('MULTIPLY', warp_off, 0.25), w_comb.inputs['Y'])
        warped_uv = g.vmath('ADD', wuv, w_comb.outputs['Vector'])

        q_col, joint_fac = g.brick_tex(
            warped_uv,
            width=1.45,
            height=0.52,
            col1=_scale_col(base, 0.90),
            col2=_scale_col(base, 1.06),
            mortar=_scale_col(base, 0.52),
            mortar_size=0.010,
            mortar_smooth=0.45,
            offset=0.38,
            offset_freq=3,
            label='Granite Ashlar',
        )
        col = g.mix_rgb(0.32, col, q_col)
        joint_bump_str = 0.22
        joint_bump_dist = 0.006

    # 3. Vertical wind-driven rain-wash streaks + sheltered underside grime
    streak_pos = g.vmath('MULTIPLY', pos, (3.2, 3.2, 0.22), label='Rain Streak Scale')
    streak_n = g.noise(streak_pos, 0.85, detail=5.0, rough=0.64, distort=0.18, label='Rain Streaks')
    rain_fac = g.remap(streak_n, 0.45, 0.78, 0.0, rain_str)
    # Concentrate streaks inside darker weathered patches (matches kcl_lookdev.py).
    rain_patch = g.remap(macro, 0.28, 0.70, 1.0, 0.25)
    rain_fac = g.math('MULTIPLY', rain_fac, rain_patch)

    sep_n = g.node('ShaderNodeSeparateXYZ', 'Normal Z')
    g.wire(normal, sep_n.inputs['Vector'])
    underside = g.remap(sep_n.outputs['Z'], -0.90, -0.08, 0.28, 0.0)
    weather_stain = g.math('ADD', rain_fac, underside, clamp=True)
    col = g.mix_rgb(weather_stain, col, _scale_col(base, 0.42))

    # 4. Ambient Occlusion crevice grime (distance ~0.85 m, samples = 4)
    ao = g.node('ShaderNodeAmbientOcclusion', 'Crevice AO')
    ao.samples = 4
    ao.inputs['Distance'].default_value = ao_dist
    g.wire(col, ao.inputs['Color'])
    ao_grime = g.remap(ao.outputs['AO'], 0.16, 0.96, ao_strength, 0.0)
    col = g.mix_rgb(ao_grime, col, _scale_col(base, 0.34))

    # 5. Open-pore micro-grain darkening + subtle per-object quarry variation
    grain_tint = g.remap(micro, 0.26, 0.74, 0.88, 1.06)
    col = g.mix_rgb(1.0, col, grain_tint, blend='MULTIPLY')
    col = _apply_object_jitter(g, col, lo=0.94, hi=1.05)

    # 6. Calibrated roughness variation driven by weathering + rain streaks + micro-grain
    r_driver = g.math(
        'ADD',
        g.math('MULTIPLY', macro, 0.45),
        g.math('ADD', g.math('MULTIPLY', micro, 0.35), g.math('MULTIPLY', streak_n, 0.20)),
    )
    rough = g.remap(r_driver, 0.24, 0.78, r_lo, r_hi)
    # Slightly smoother where rain streaks wash the stone.
    rough = g.math('SUBTRACT', rough, g.math('MULTIPLY', rain_fac, 0.14), clamp=True)

    # 7. Dual-scale macro + micro bump (plus optional recessed brick/panel joints)
    nrm = g.bump(mid, strength=macro_bump, dist=0.022, label='Macro Undulation')
    nrm = g.bump(micro, strength=micro_bump, dist=0.004, normal=nrm, label='Micro Grain Bump')
    if joint_fac is not None and joint_bump_str > 0.0:
        nrm = g.bump(joint_fac, strength=joint_bump_str, dist=joint_bump_dist,
                     normal=nrm, invert=True, label='Recessed Joints')

    # 8. Thames tidal algae & wet-silt band (z = 0.5..3.4 m) for quay walls
    coat_w = 0.0
    coat_r = 0.12
    if quay_tide:
        sep_p = g.node('ShaderNodeSeparateXYZ', 'Tide Elevation')
        g.wire(pos, sep_p.inputs['Vector'])
        # Multi-frequency organic waterline undulation
        tide_n1 = g.noise(g.vmath('MULTIPLY', pos, (0.18, 0.18, 0.45)), 1.0, detail=4.0, rough=0.58)
        tide_n2 = g.noise(pos, 1.8, detail=5.0, rough=0.65)
        tide_jitter = g.math(
            'ADD',
            g.remap(tide_n1, 0.0, 1.0, -0.32, 0.32),
            g.remap(tide_n2, 0.0, 1.0, -0.10, 0.10),
        )
        z_eff = g.math('ADD', sep_p.outputs['Z'], tide_jitter)

        # Lower algae/wet-silt core (z = 0.5..2.05 m) and upper damp tide mark (z = 2.05..3.4 m)
        algae_mask = g.remap(z_eff, 0.50, 2.15, 1.0, 0.0)
        damp_mask = g.remap(z_eff, 1.75, 3.40, 0.85, 0.0)
        wet_total = g.math('MAXIMUM', algae_mask, damp_mask, clamp=True)

        # Modulate algae hue with moss/silt blotches
        moss_col = g.mix_rgb(
            tide_n2,
            (0.036, 0.048, 0.028, 1.0),
            (0.072, 0.076, 0.044, 1.0),
        )
        silt_col = _scale_col(base, 0.46)
        col = g.mix_rgb(damp_mask, col, silt_col)
        col = g.mix_rgb(algae_mask, col, moss_col)

        # Smooth wet gloss & clear water film in tidal zone
        tide_r = g.remap(tide_n2, 0.2, 0.8, 0.14, 0.26)
        rough = g.mix_float(wet_total, rough, tide_r)
        coat_w = g.math('ADD', g.math('MULTIPLY', algae_mask, 0.82),
                        g.math('MULTIPLY', damp_mask, 0.32), clamp=True)
        coat_r = g.mix_float(algae_mask, 0.18, 0.05)

    g.wire(col, bsdf.inputs['Base Color'])
    g.wire(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = metal_val
    bsdf.inputs['IOR'].default_value = ior
    bsdf.inputs['Coat IOR'].default_value = 1.333
    if hasattr(coat_w, 'node'):
        g.wire(coat_w, bsdf.inputs['Coat Weight'])
    elif coat_w > 0.0:
        bsdf.inputs['Coat Weight'].default_value = coat_w
    if hasattr(coat_r, 'node'):
        g.wire(coat_r, bsdf.inputs['Coat Roughness'])
    else:
        bsdf.inputs['Coat Roughness'].default_value = coat_r
    g.wire(nrm, bsdf.inputs['Normal'])


def _build_wet_ground_material(mat, base, kind='asphalt'):
    """Build post-rain wet road or paving material with organic puddle masks.

    Uses anisotropic drainage noise + mid-scale sub-base variation + high-freq
    shoreline breakup to avoid the uniform marble-blob look of single-octave noise.
    """
    g, bsdf, geom = _reset_material_tree(mat)
    pos = geom.outputs['Position']

    is_asphalt = kind in ('asphalt', 'lane', 'bus_lane', 'cycle', 'yellow_line')
    is_paving = kind in ('york', 'paving', 'plaza_pale', 'plaza_warm', 'cobble', 'kerb')

    # 1. Multi-frequency puddle & dampness height field
    drain_pos = g.vmath('MULTIPLY', pos, (0.048, 0.095, 0.05), label='Drainage Stretch')
    drain = g.noise(drain_pos, 1.0, detail=3.5, rough=0.52, distort=0.09, label='Drainage Hollows')
    subbase = g.noise(pos, 0.24, detail=4.5, rough=0.58, distort=0.06, label='Sub-base Patches')
    edge_break = g.noise(pos, 2.35, detail=5.0, rough=0.65, label='Puddle Margin Breakup')

    wet_field = g.math(
        'ADD',
        g.math('MULTIPLY', drain, 0.56),
        g.math('ADD', g.math('MULTIPLY', subbase, 0.28),
               g.math('MULTIPLY', edge_break, 0.16)),
    )

    # Crisp standing puddles (~22-28% coverage) surrounded by broader damp halos
    puddle = g.remap(
        wet_field,
        0.585 if is_asphalt else 0.610,
        0.660 if is_asphalt else 0.688,
        0.0,
        1.0,
        smooth=True,
        label='Standing Puddles',
    )
    damp = g.remap(wet_field, 0.39, 0.61, 0.0, 0.62, smooth=True, label='Post-Rain Dampness')
    wet_absorb = g.math('MAXIMUM', puddle, g.math('MULTIPLY', damp, 0.68), clamp=True)

    # 2. Aggregate / paving base texture & joint mask
    joint_fac = None
    agg_scale = 72.0 if is_asphalt else 36.0
    aggregate = g.noise(pos, agg_scale, detail=5.5, rough=0.68, label='Fine Aggregate')
    camber = g.noise(pos, 1.65, detail=3.5, rough=0.55, label='Surface Camber')

    if is_paving:
        puv = g.roof_uv(pos)
        if kind == 'cobble':
            dims = (0.22, 0.14)
            m_size = 0.016
            c1, c2 = _scale_col(base, 0.84), _scale_col(base, 1.12)
        elif kind == 'kerb':
            dims = (0.95, 0.35)
            m_size = 0.012
            c1, c2 = _scale_col(base, 0.90), _scale_col(base, 1.08)
        else:
            # Yorkstone / plaza flags (3x2 ft proportions matching kcl_lookdev.py)
            dims = (0.91, 0.61)
            m_size = 0.010
            c1, c2 = _scale_col(base, 0.86), _scale_col(base, 1.10)

        dry_col, joint_fac = g.brick_tex(
            puv,
            width=dims[0],
            height=dims[1],
            col1=c1,
            col2=c2,
            mortar=_scale_col(base, 0.42),
            mortar_size=m_size,
            mortar_smooth=0.40,
            offset=0.5,
            offset_freq=2,
            label='Paving Joints',
        )
        dry_col = g.mix_rgb(g.remap(subbase, 0.25, 0.75, 0.0, 0.24), dry_col, _scale_col(base, 0.72))
    else:
        dry_col = g.mix_rgb(subbase, _scale_col(base, 0.84), _scale_col(base, 1.14))
        if kind == 'yellow_line':
            # Subtle traffic wear / spalling on painted road markings
            chips = g.remap(aggregate, 0.28, 0.42, 0.65, 0.0, smooth=True)
            dry_col = g.mix_rgb(chips, dry_col, (0.048, 0.052, 0.056, 1.0))

    # Aggregate glints & micro-tonal variation
    agg_tint = g.remap(aggregate, 0.28, 0.72, 0.80, 1.16)
    dry_col = g.mix_rgb(1.0, dry_col, agg_tint, blend='MULTIPLY')

    # Darken porous asphalt/stone where damp or submerged in puddles
    wet_dark = _scale_col(base, 0.40 if is_asphalt else 0.48)
    col = g.mix_rgb(wet_absorb, dry_col, wet_dark)

    # 3. Roughness transition: dry -> damp -> mirror-like puddle
    dry_r = g.remap(aggregate, 0.22, 0.78, 0.56 if is_asphalt else 0.62, 0.82 if is_asphalt else 0.86)
    damp_r = g.remap(aggregate, 0.22, 0.78, 0.28, 0.44)
    puddle_r = g.remap(edge_break, 0.20, 0.80, 0.042, 0.090)
    rough = g.mix_float(damp, dry_r, damp_r)
    rough = g.mix_float(puddle, rough, puddle_r)

    # 4. Water clearcoat film (Coat IOR = 1.333)
    coat_w = g.math(
        'ADD',
        0.04,
        g.math('MAXIMUM', g.math('MULTIPLY', damp, 0.46), g.math('MULTIPLY', puddle, 0.88)),
        clamp=True,
    )
    coat_r = g.mix_float(puddle, g.mix_float(damp, 0.28, 0.14), 0.032)

    # 5. Dual-scale bump flattened inside puddles so reflections stay mirror-clean
    camber_str = g.math('MULTIPLY', 0.11 if is_asphalt else 0.09,
                        g.math('SUBTRACT', 1.0, g.math('MULTIPLY', puddle, 0.90)))
    agg_str = g.math('MULTIPLY', 0.22 if is_asphalt else 0.16,
                     g.math('SUBTRACT', 1.0, g.math('MULTIPLY', puddle, 0.92)))

    nrm = g.bump(camber, strength=camber_str, dist=0.010, label='Shallow Camber')
    nrm = g.bump(aggregate, strength=agg_str, dist=0.0035, normal=nrm, label='Aggregate Micro-Bump')
    if joint_fac is not None:
        j_str = g.math('MULTIPLY', 0.34 if kind == 'cobble' else 0.24,
                       g.math('SUBTRACT', 1.0, g.math('MULTIPLY', puddle, 0.60)))
        nrm = g.bump(joint_fac, strength=j_str, dist=0.006, normal=nrm, invert=True,
                     label='Paving Joint Bump')

    g.wire(col, bsdf.inputs['Base Color'])
    g.wire(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['IOR'].default_value = 1.44 if is_asphalt else 1.40
    g.wire(coat_w, bsdf.inputs['Coat Weight'])
    g.wire(coat_r, bsdf.inputs['Coat Roughness'])
    bsdf.inputs['Coat IOR'].default_value = 1.333
    g.wire(nrm, bsdf.inputs['Normal'])


def apply_material_upgrades(scene=None):
    """Upgrade R256 architectural, quay, road/pavement, and modernist slab materials.

    Safe to call on either the raw R256 scene or after cinematic_lookdev.py.
    Preserves original authored palettes and leaves glass, foliage, emissives,
    and hero KCL | * materials untouched.
    """
    _ = scene  # Kept in signature for pipeline consistency.

    counts = {
        'masonry_brick': 0,
        'slate_roof': 0,
        'modern_panel': 0,
        'roof_slab': 0,
        'stone_render': 0,
        'metal': 0,
        'quay': 0,
        'road_paving': 0,
        'other_arch': 0,
    }

    brick_keys = {'brick', 'brick_red', 'brick_dark', 'stock'}
    slate_keys = {'slate', 'slate_dark'}
    modern_panel_keys = {'concrete', 'grey', 'ivory', 'chalk', 'render_cream'}
    roof_slab_keys = {'roof_pale', 'felt', 'gravel'}
    metal_keys = {'lead', 'zinc', 'copper', 'verdigris', 'bronze', 'iron', 'steel', 'gold'}
    stone_render_keys = {
        'stone', 'stone_warm', 'stone_dark', 'sand', 'trim', 'ochre', 'umber',
        'terracotta', 'terracotta_glazed', 'granite_dark', 'red',
    }
    other_arch_keys = {'timber_dark', 'deck', 'ballast', 'soil', 'sleeper', 'trunk'}
    road_paving_keys = {
        'asphalt', 'lane', 'bus_lane', 'cycle', 'yellow_line',
        'york', 'cobble', 'paving', 'plaza_pale', 'plaza_warm', 'kerb',
    }

    # Modernist 180 Strand & standalone quay materials outside the R256 | * prefix.
    river180_panel_names = {'river180_core', 'river180_cream'}
    river180_roof_names = {'river180_roof'}
    river180_trim_names = {'river180_frame_dark', 'river180_shadow'}
    extra_quay_names = {'quay_damp', 'quay_green'}

    for mat in list(bpy.data.materials):
        mname = mat.name

        if mname in river180_panel_names:
            base = _extract_base_color(mat)
            _build_architectural_material(
                mat, base,
                r_lo=0.52, r_hi=0.80,
                macro_bump=0.10, micro_bump=0.14, micro_scale=38.0,
                ao_dist=0.85, ao_strength=0.44, rain_str=0.24,
                pattern='panel', panel_size=(2.6, 3.4), panel_blend=0.46,
            )
            counts['modern_panel'] += 1
            continue

        if mname in river180_roof_names:
            base = _extract_base_color(mat)
            _build_architectural_material(
                mat, base,
                r_lo=0.58, r_hi=0.86,
                macro_bump=0.14, micro_bump=0.18, micro_scale=44.0,
                ao_dist=0.90, ao_strength=0.46, rain_str=0.22,
                pattern='roof_grid', panel_size=(3.6, 3.6), panel_blend=0.44,
            )
            counts['roof_slab'] += 1
            continue

        if mname in river180_trim_names:
            base = _extract_base_color(mat)
            _build_architectural_material(
                mat, base,
                r_lo=0.28, r_hi=0.50,
                macro_bump=0.06, micro_bump=0.08, micro_scale=48.0,
                metal_val=0.62, ao_dist=0.75, ao_strength=0.38, rain_str=0.16,
                pattern='none',
            )
            counts['metal'] += 1
            continue

        if mname in extra_quay_names:
            base = _extract_base_color(mat)
            _build_architectural_material(
                mat, base,
                r_lo=0.46, r_hi=0.78,
                macro_bump=0.18, micro_bump=0.22, micro_scale=46.0,
                ao_dist=0.85, ao_strength=0.46, rain_str=0.26,
                pattern='quay_granite', quay_tide=True,
            )
            counts['quay'] += 1
            continue

        if not mname.startswith('R256 | '):
            continue

        key = mname[7:]
        base = _extract_base_color(mat)

        if key in road_paving_keys:
            _build_wet_ground_material(mat, base, kind=key)
            counts['road_paving'] += 1

        elif key in brick_keys:
            _build_architectural_material(
                mat, base,
                r_lo=0.58, r_hi=0.88,
                macro_bump=0.14, micro_bump=0.20, micro_scale=48.0,
                ao_dist=0.85, ao_strength=0.46, rain_str=0.28,
                pattern='brick',
            )
            counts['masonry_brick'] += 1

        elif key in slate_keys:
            _build_architectural_material(
                mat, base,
                r_lo=0.34, r_hi=0.64,
                macro_bump=0.12, micro_bump=0.15, micro_scale=42.0,
                ao_dist=0.85, ao_strength=0.42, rain_str=0.20,
                pattern='slate',
            )
            counts['slate_roof'] += 1

        elif key == 'quay':
            _build_architectural_material(
                mat, base,
                r_lo=0.50, r_hi=0.80,
                macro_bump=0.18, micro_bump=0.22, micro_scale=46.0,
                ao_dist=0.85, ao_strength=0.46, rain_str=0.28,
                pattern='quay_granite', quay_tide=True,
            )
            counts['quay'] += 1

        elif key in modern_panel_keys:
            _build_architectural_material(
                mat, base,
                r_lo=0.54, r_hi=0.84,
                macro_bump=0.12, micro_bump=0.16, micro_scale=38.0,
                ao_dist=0.85, ao_strength=0.44, rain_str=0.26,
                pattern='panel', panel_size=(2.4, 3.2), panel_blend=0.44,
            )
            counts['modern_panel'] += 1

        elif key in roof_slab_keys:
            _build_architectural_material(
                mat, base,
                r_lo=0.58, r_hi=0.88,
                macro_bump=0.15, micro_bump=0.20, micro_scale=52.0 if key == 'gravel' else 36.0,
                ao_dist=0.90, ao_strength=0.46, rain_str=0.24,
                pattern='roof_grid', panel_size=(3.6, 3.6), panel_blend=0.42,
            )
            counts['roof_slab'] += 1

        elif key in metal_keys:
            m_val = 0.84 if key in ('gold', 'bronze', 'steel', 'copper') else 0.68
            r_lo = 0.22 if key in ('gold', 'steel', 'bronze') else 0.28
            r_hi = 0.46 if key in ('gold', 'steel', 'bronze') else 0.56
            _build_architectural_material(
                mat, base,
                r_lo=r_lo, r_hi=r_hi,
                macro_bump=0.08, micro_bump=0.10, micro_scale=50.0,
                metal_val=m_val, ao_dist=0.80, ao_strength=0.38, rain_str=0.18,
                pattern='none',
            )
            counts['metal'] += 1

        elif key in stone_render_keys:
            is_glazed = (key == 'terracotta_glazed')
            _build_architectural_material(
                mat, base,
                r_lo=0.28 if is_glazed else 0.54,
                r_hi=0.52 if is_glazed else 0.85,
                macro_bump=0.14, micro_bump=0.18, micro_scale=44.0,
                ao_dist=0.85, ao_strength=0.44, rain_str=0.26,
                pattern='none',
            )
            counts['stone_render'] += 1

        elif key in other_arch_keys:
            _build_architectural_material(
                mat, base,
                r_lo=0.62, r_hi=0.90,
                macro_bump=0.18, micro_bump=0.22, micro_scale=54.0,
                ao_dist=0.85, ao_strength=0.42, rain_str=0.22,
                pattern='none',
            )
            counts['other_arch'] += 1

    total = sum(counts.values())
    print(
        f'MATERIALS_UPGRADE: upgraded {total} materials '
        f'(brick={counts["masonry_brick"]}, slate={counts["slate_roof"]}, '
        f'panel={counts["modern_panel"]}, roof={counts["roof_slab"]}, '
        f'stone={counts["stone_render"]}, metal={counts["metal"]}, '
        f'quay={counts["quay"]}, road_paving={counts["road_paving"]}, '
        f'other={counts["other_arch"]})',
        flush=True,
    )
    return counts

"""Golden-hour architectural glass and practical lighting upgrade for KCL Riverfront.

Solves two visual issues in the R256 Full London scene under strong golden-hour
sunlight (sun.energy ~ 14-15, AgX tone mapping, Fog Glow threshold ~ 1.35):
  1. Rebuilds R256 and 180 Strand glass/window materials from flat grey-green
     stickers into crisp Fresnel architectural glass (Roughness 0.03-0.09,
     IOR 1.52, Coat Weight 0.5, subtle oil-canning normal warp) backed by 3D
     world-space room-cell hashing with 2500K-3200K tungsten variation,
     vertical blind/curtain modulation, and calibrated golden-hour emission.
  2. Boosts streetlamp, Dolphin lamp, traffic signal, and historic lantern
     emissive materials so globes read clearly and trigger Fog Glow.
  3. Spawns a curated, cutoff-bounded (20-28 m) set of warm practical lights
     in 'Pack | Cinematic Practicals' covering R256 streetlamps, Victoria
     Embankment Dolphin lamps, Somerset House riverfront arches, KCL
     riverfront/Strand porticos, and Strand (#05) ground-floor shopfront spill.
"""

from __future__ import annotations

import math
from typing import Any

import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# Shader node graph helper
# ---------------------------------------------------------------------------

class _NodeGraph:
    """Minimal helper for building Blender 4.3 shader node trees."""

    def __init__(self, node_tree: bpy.types.NodeTree) -> None:
        self.nt = node_tree
        self._new_node = node_tree.nodes.new
        self._new_link = node_tree.links.new

    def node(self, bl_idname: str, label: str | None = None) -> bpy.types.Node:
        nd = self._new_node(bl_idname)
        if label:
            nd.label = label
        return nd

    def wire(self, src: bpy.types.NodeSocket, dst: bpy.types.NodeSocket) -> None:
        self._new_link(src, dst)

    def _set(self, sock: bpy.types.NodeSocket, val: Any) -> None:
        if hasattr(val, 'node'):
            self.wire(val, sock)
        else:
            sock.default_value = val

    def math(self, op: str, a: Any, b: Any = None, clamp: bool = False) -> bpy.types.NodeSocket:
        nd = self.node('ShaderNodeMath')
        nd.operation = op
        nd.use_clamp = clamp
        self._set(nd.inputs[0], a)
        if b is not None:
            self._set(nd.inputs[1], b)
        return nd.outputs[0]

    def vmath(self, op: str, a: Any, b: Any = None) -> bpy.types.NodeSocket:
        nd = self.node('ShaderNodeVectorMath')
        nd.operation = op
        self._set(nd.inputs[0], a)
        if b is not None:
            self._set(nd.inputs[1], b)
        return nd.outputs[0]

    def remap(
        self,
        val: Any,
        fmin: float,
        fmax: float,
        tmin: float,
        tmax: float,
        smooth: bool = True,
    ) -> bpy.types.NodeSocket:
        nd = self.node('ShaderNodeMapRange')
        nd.clamp = True
        nd.interpolation_type = 'SMOOTHERSTEP' if smooth else 'LINEAR'
        self._set(nd.inputs[0], val)
        nd.inputs[1].default_value = fmin
        nd.inputs[2].default_value = fmax
        nd.inputs[3].default_value = tmin
        nd.inputs[4].default_value = tmax
        return nd.outputs[0]

    def mix_rgb(
        self,
        fac: Any,
        a: Any,
        b: Any,
        blend: str = 'MIX',
        clamp: bool = True,
    ) -> bpy.types.NodeSocket:
        nd = self.node('ShaderNodeMix')
        nd.data_type = 'RGBA'
        nd.blend_type = blend
        nd.clamp_factor = True
        nd.clamp_result = clamp
        self._set(nd.inputs[0], fac)
        self._set(nd.inputs[6], a)
        self._set(nd.inputs[7], b)
        return nd.outputs[2]

    def noise(
        self,
        vec: Any,
        scale: float,
        detail: float = 3.0,
        rough: float = 0.5,
        distort: float = 0.0,
    ) -> bpy.types.NodeSocket:
        nd = self.node('ShaderNodeTexNoise')
        self._set(nd.inputs['Vector'], vec)
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = distort
        return nd.outputs['Fac']

    def bump(
        self,
        height: Any,
        strength: float = 0.032,
        dist: float = 0.012,
        normal: bpy.types.NodeSocket | None = None,
    ) -> bpy.types.NodeSocket:
        nd = self.node('ShaderNodeBump')
        nd.inputs['Strength'].default_value = strength
        nd.inputs['Distance'].default_value = dist
        self._set(nd.inputs['Height'], height)
        if normal is not None:
            self.wire(normal, nd.inputs['Normal'])
        return nd.outputs['Normal']


def _reset_to_principled(mat: bpy.types.Material):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = _NodeGraph(nt)
    bsdf = g.node('ShaderNodeBsdfPrincipled', 'Principled Glass')
    out = g.node('ShaderNodeOutputMaterial', 'Output')
    g.wire(bsdf.outputs['BSDF'], out.inputs['Surface'])
    geom = g.node('ShaderNodeNewGeometry', 'World Geometry')
    return g, bsdf, geom


# ---------------------------------------------------------------------------
# 1. Architectural Glass & Window Shader Upgrade
# ---------------------------------------------------------------------------

# Per-material tuning profiles calibrated for golden-hour sun energy 14-15, exposure 0.14.
# Uses a physically motivated dual-layer glass architecture:
#   - Interior / backing layer: room-cell hashed depth, subtle vertical ceiling-sill
#     gradient, curtain/blind modulation, and golden-hour tungsten room glow.
#   - Crisp reflective glass skin (MULTI_GGX Glossy) mixed via calibrated Fresnel +
#     double-glazing / Low-E F0 reflectance, with per-pane micro-tilt & oil-canning
#     normal warp so adjacent windows catch distinct patches of golden sky & clouds.

_HISTORIC_SASH_PROFILE: dict[str, Any] = {
    'style': 'historic',
    'lit_prob': 0.20,
    'emit_lo': 0.55,
    'emit_hi': 1.55,
    'rough_lo': 0.010,
    'rough_hi': 0.026,
    'f0': 0.16,
    'f_grazing': 0.88,
    'refl_tint': (0.90, 0.94, 0.98, 1.0),
    'tint_dark': (0.018, 0.026, 0.038, 1.0),
    'tint_alt': (0.036, 0.048, 0.062, 1.0),
    'cell_div': (1.8, 1.8, 3.2),
    'tilt_strength': 0.042,
    'oil_strength': 0.028,
}

_MODERN_CURTAIN_PROFILE: dict[str, Any] = {
    'style': 'modern',
    'lit_prob': 0.16,
    'emit_lo': 0.50,
    'emit_hi': 1.40,
    'rough_lo': 0.006,
    'rough_hi': 0.018,
    'f0': 0.26,
    'f_grazing': 0.94,
    'refl_tint': (0.86, 0.93, 0.99, 1.0),
    'tint_dark': (0.016, 0.026, 0.042, 1.0),
    'tint_alt': (0.032, 0.048, 0.070, 1.0),
    'cell_div': (2.2, 2.2, 3.4),
    'tilt_strength': 0.026,
    'oil_strength': 0.038,
}

_WINDOW_PROFILES: dict[str, dict[str, Any]] = {
    'R256 | window_warm': {
        **_HISTORIC_SASH_PROFILE,
        'lit_prob': 0.30,
        'emit_lo': 0.65,
        'emit_hi': 1.75,
        'tint_dark': (0.022, 0.028, 0.038, 1.0),
        'tint_alt': (0.044, 0.050, 0.060, 1.0),
    },
    'R256 | shopfront_dark': {
        **_HISTORIC_SASH_PROFILE,
        'style': 'shopfront',
        'lit_prob': 0.52,
        'emit_lo': 1.15,
        'emit_hi': 2.45,
        'rough_lo': 0.006,
        'rough_hi': 0.016,
        'f0': 0.14,
        'f_grazing': 0.86,
        'tint_dark': (0.014, 0.016, 0.022, 1.0),
        'tint_alt': (0.032, 0.030, 0.034, 1.0),
        'cell_div': (3.0, 3.0, 4.0),
        'tilt_strength': 0.018,
        'oil_strength': 0.016,
    },
    'R256 | pane': {
        **_HISTORIC_SASH_PROFILE,
        'lit_prob': 0.18,
    },
    'R256 | glass': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.18,
        'f0': 0.24,
    },
    'R256 | glass_clear': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.16,
        'f0': 0.22,
        'refl_tint': (0.92, 0.96, 1.00, 1.0),
    },
    'R256 | smoke': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.14,
        'f0': 0.28,
        'refl_tint': (0.84, 0.89, 0.94, 1.0),
        'tint_dark': (0.012, 0.016, 0.022, 1.0),
        'tint_alt': (0.024, 0.030, 0.038, 1.0),
    },
    'R256 | azure': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.15,
        'f0': 0.28,
        'refl_tint': (0.80, 0.92, 1.00, 1.0),
        'tint_dark': (0.016, 0.034, 0.056, 1.0),
        'tint_alt': (0.032, 0.056, 0.084, 1.0),
    },
    'R256 | skylight': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.10,
        'emit_lo': 0.35,
        'emit_hi': 0.95,
        'rough_lo': 0.012,
        'rough_hi': 0.028,
        'f0': 0.24,
        'cell_div': (2.6, 2.6, 3.5),
    },
    'river180_glass': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.14,
        'f0': 0.27,
        'cell_div': (2.4, 2.4, 3.4),
    },
    'river180_glass2': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.12,
        'f0': 0.29,
        'tint_dark': (0.014, 0.022, 0.036, 1.0),
        'tint_alt': (0.028, 0.040, 0.056, 1.0),
        'cell_div': (2.4, 2.4, 3.4),
    },
    'river180_glass_lit': {
        **_MODERN_CURTAIN_PROFILE,
        'lit_prob': 0.26,
        'emit_lo': 0.65,
        'emit_hi': 1.65,
        'f0': 0.24,
        'cell_div': (2.4, 2.4, 3.4),
    },
    # Hero KCL & Somerset House glazing (178 + 74 objects)
    'KCL · Glazing · second reflection': {
        **_HISTORIC_SASH_PROFILE,
        'lit_prob': 0.22,
        'emit_lo': 0.55,
        'emit_hi': 1.50,
        'f0': 0.19,
        'f_grazing': 0.90,
        'tint_dark': (0.016, 0.026, 0.040, 1.0),
        'tint_alt': (0.034, 0.048, 0.064, 1.0),
        'tilt_strength': 0.048,
        'oil_strength': 0.032,
    },
    'KCL · Glazing · high overcast': {
        **_HISTORIC_SASH_PROFILE,
        'lit_prob': 0.18,
        'emit_lo': 0.50,
        'emit_hi': 1.40,
        'f0': 0.24,
        'f_grazing': 0.92,
        'refl_tint': (0.92, 0.96, 1.00, 1.0),
        'tint_dark': (0.024, 0.038, 0.052, 1.0),
        'tint_alt': (0.044, 0.062, 0.078, 1.0),
        'tilt_strength': 0.048,
        'oil_strength': 0.032,
    },
}

# Exact names of additional opaque architectural glass/window materials across
# KCL, Somerset House, Bush/Strand, St Mary, Temple, Aldwych, and Savoy blocks.
_EXTRA_HISTORIC_GLASS_NAMES: set[str] = {
    'CH17 • Window • reading room',
    'CH17 • Window • shaded linen',
    'CH17 • Window • street blue grey',
    'H17 | cool glass',
    'H17 | rain glass',
    'MAC · Glass',
    'NT14 | smoke',
    'PN20 | pane',
    'PN20 | pane2',
    'PN20 | smoke',
    'R11 facade | glass',
    'R11 facade | glass_dull',
    'R11 facade | glass_warm',
    'R14 | East • glass',
    'R14 | East • window',
    'R15 Arundel | glass',
    'R15 Arundel | glass_other',
    'R15 Globe | glass',
    'R15 Globe | glass_faint',
    'R16 Savoy F | smoke',
    'R16 SCD | glass',
    'R214 | restrained grey-green closed laminated sash',
    'R214 | slightly darker shaded lower fanlight',
    'R37 | recessed glazing',
    'R76 | dim alternate unrestored glass',
    'R76 | weathered blue-green glass',
    'SB76 | glass',
    'SS18 | Shopglass',
    'SS18 | Smoke B',
    'SS18 | Smoke C',
    'SS18 | Smoke D',
    'SS18 | Wireglass',
    'St Mary · glass',
    'St Mary · glass2',
    'St Mary · glass3',
    'UG17 | glass',
}

_EXTRA_MODERN_GLASS_NAMES: set[str] = {
    '2TP | winter glass',
    'A16 · North glass',
    'A16 · Sky glass',
    'Tower · pane',
    'Tower · pane2',
}

# Real transparent architectural glazing (preserve high Transmission Weight,
# eliminate foggy roughness 0.12-0.18, add crisp clearcoat & subtle crown warp).
_TRANSPARENT_GLASS_NAMES: set[str] = {
    'DOT R24 | Oculus damp divided glazing',
    'R108 | Lightwell side glazing',
    'R122 | Both sides muted corridor glazing',
    'R155 | observed blue-green clear glass',
    'R171 | Fanlight glazing low sheen neutral green',
    'R178 | True thin grey blue leaf glazing',
    'R181 | Neutral old transparent window glazing',
    'R206 | Quiet clear glazing above dark interior',
    'R233 | clear closed sash glass',
}

# Stained / decorative colored glass (preserve authored hue, sharpen reflections).
_STAINED_GLASS_NAMES: set[str] = {
    'Savoy | wet amber glass',
    'Savoy | wet red glass',
    'Savoy | wet teal glass',
}


def _build_architectural_glass(mat: bpy.types.Material, cfg: dict[str, Any]) -> None:
    """Rebuild an architectural glass material with crisp dual-layer Fresnel reflection,
    per-pane micro-tilt + oil-canning normal warp, and warm room-cell interior depth."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = _NodeGraph(nt)

    out = g.node('ShaderNodeOutputMaterial', 'Output')
    geom = g.node('ShaderNodeNewGeometry', 'World Geometry')
    pos = geom.outputs['Position']

    # 1. 3D world-space room-cell hashing (bay width x bay depth x storey height)
    cell_div = cfg['cell_div']
    scaled = g.vmath('DIVIDE', pos, cell_div)
    snapped = g.vmath('FLOOR', scaled)

    wn = g.node('ShaderNodeTexWhiteNoise', 'Room Cell Hash')
    wn.noise_dimensions = '3D'
    g.wire(snapped, wn.inputs['Vector'])
    room_rnd = wn.outputs['Value']
    room_rgb = wn.outputs['Color']

    sep_c = g.node('ShaderNodeSeparateColor', 'Room Variations')
    g.wire(room_rgb, sep_c.inputs['Color'])

    # 2. Per-pane slight normal tilt + low-frequency oil-canning warp
    oil_can = g.noise(pos, scale=0.95, detail=2.0, rough=0.42)
    nrm_oil = g.bump(oil_can, strength=cfg['oil_strength'], dist=0.015)

    tilt_centered = g.vmath('SUBTRACT', room_rgb, (0.5, 0.5, 0.5))
    tilt_s = cfg['tilt_strength']
    tilt_scaled = g.vmath('MULTIPLY', tilt_centered, (tilt_s, tilt_s, tilt_s * 0.65))
    nrm_perturbed = g.vmath('ADD', nrm_oil, tilt_scaled)
    nrm_final = g.vmath('NORMALIZE', nrm_perturbed)

    # Crisp optical glass roughness with subtle dust/weathering variation
    micro = g.noise(pos, scale=18.0, detail=3.0, rough=0.50)
    rough = g.remap(micro, 0.15, 0.85, cfg['rough_lo'], cfg['rough_hi'])

    # 3. Room occupancy & interior depth / curtain / blind structure
    thresh = max(0.01, min(0.98, 1.0 - cfg['lit_prob']))
    is_lit = g.remap(room_rnd, thresh, min(0.999, thresh + 0.015), 0.0, 1.0, smooth=False)

    frac_pos = g.vmath('FRACTION', scaled)
    sep_f = g.node('ShaderNodeSeparateXYZ', 'Cell Local XYZ')
    g.wire(frac_pos, sep_f.inputs['Vector'])
    local_z = sep_f.outputs['Z']

    blind_vec = g.vmath('MULTIPLY', pos, (2.8, 2.8, 0.18))
    wave = g.node('ShaderNodeTexWave', 'Curtain Folds')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs['Scale'].default_value = 2.6
    wave.inputs['Distortion'].default_value = 1.2
    wave.inputs['Detail'].default_value = 2.0
    g.wire(blind_vec, wave.inputs['Vector'])
    curtain_mod = g.remap(wave.outputs['Fac'], 0.0, 1.0, 0.48, 1.0)

    blind_drop = g.remap(local_z, 0.66, 0.94, 1.0, 0.52)
    sill_falloff = g.remap(local_z, 0.04, 0.35, 0.65, 1.0)
    interior_mod = g.math('MULTIPLY', curtain_mod, g.math('MULTIPLY', blind_drop, sill_falloff))

    # Warm tungsten color temperature spread: 2450K deep amber -> 3250K warm white
    warm_2450k = (1.0, 0.40, 0.10, 1.0)
    warm_3250k = (1.0, 0.60, 0.24, 1.0)
    emit_col = g.mix_rgb(sep_c.outputs['Red'], warm_2450k, warm_3250k)

    room_mag = g.remap(sep_c.outputs['Green'], 0.0, 1.0, cfg['emit_lo'], cfg['emit_hi'])
    emit_str = g.math('MULTIPLY', g.math('MULTIPLY', is_lit, room_mag), interior_mod)

    # Unlit interior backing: subtle depth gradient (upper bounce fading to deep interior)
    unlit_room = g.mix_rgb(sep_c.outputs['Blue'], cfg['tint_dark'], cfg['tint_alt'])
    unlit_upper = g.mix_rgb(0.35, unlit_room, (0.11, 0.13, 0.15, 1.0))
    unlit_grad = g.mix_rgb(g.remap(local_z, 0.15, 0.85, 0.0, 0.55), unlit_room, unlit_upper)
    lit_backing = (0.18, 0.115, 0.060, 1.0)
    base_col = g.mix_rgb(is_lit, unlit_grad, lit_backing)

    # 4. Interior backing shader
    interior_bsdf = g.node('ShaderNodeBsdfPrincipled', 'Interior Backing')
    g.wire(base_col, interior_bsdf.inputs['Base Color'])
    interior_bsdf.inputs['Roughness'].default_value = 0.72
    if 'Specular IOR Level' in interior_bsdf.inputs:
        interior_bsdf.inputs['Specular IOR Level'].default_value = 0.15
    g.wire(emit_col, interior_bsdf.inputs['Emission Color'])
    g.wire(emit_str, interior_bsdf.inputs['Emission Strength'])

    # 5. Exterior crisp architectural glass reflection skin (MULTI_GGX Glossy)
    glossy = g.node('ShaderNodeBsdfGlossy', 'Glass Reflection Skin')
    glossy.distribution = 'MULTI_GGX'
    glossy.inputs['Color'].default_value = cfg['refl_tint']
    g.wire(rough, glossy.inputs['Roughness'])
    g.wire(nrm_final, glossy.inputs['Normal'])

    # 6. Double-glazing / Low-E Fresnel blend factor
    lw = g.node('ShaderNodeLayerWeight', 'Glass Fresnel')
    lw.inputs['Blend'].default_value = 0.28
    g.wire(nrm_final, lw.inputs['Normal'])

    fresnel_curve = g.remap(lw.outputs['Facing'], 0.0, 1.0, cfg['f0'], cfg['f_grazing'], smooth=False)
    lit_refl_scale = g.mix_rgb(is_lit, (1.0, 1.0, 1.0, 1.0), (0.68, 0.68, 0.68, 1.0))
    sep_scale = g.node('ShaderNodeSeparateColor', 'Lit Refl Scale')
    g.wire(lit_refl_scale, sep_scale.inputs['Color'])
    refl_fac = g.math('MULTIPLY', fresnel_curve, sep_scale.outputs['Red'], clamp=True)

    mix_sh = g.node('ShaderNodeMixShader', 'Glass Mix')
    g.wire(refl_fac, mix_sh.inputs['Fac'])
    g.wire(interior_bsdf.outputs['BSDF'], mix_sh.inputs[1])
    g.wire(glossy.outputs['BSDF'], mix_sh.inputs[2])
    g.wire(mix_sh.outputs['Shader'], out.inputs['Surface'])


def _sharpen_transparent_glass(mat: bpy.types.Material) -> None:
    """Sharpen physically transparent architectural glass (preserve Transmission Weight)."""
    if not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return
    r_in = bsdf.inputs.get('Roughness')
    if r_in and not getattr(r_in, 'is_linked'):
        r_in.default_value = min(r_in.default_value, 0.022)
    ior_in = bsdf.inputs.get('IOR')
    if ior_in and not getattr(ior_in, 'is_linked'):
        ior_in.default_value = 1.52
    if 'Coat Weight' in bsdf.inputs and not getattr(bsdf.inputs['Coat Weight'], 'is_linked'):
        bsdf.inputs['Coat Weight'].default_value = 0.85
    if 'Coat Roughness' in bsdf.inputs and not getattr(bsdf.inputs['Coat Roughness'], 'is_linked'):
        bsdf.inputs['Coat Roughness'].default_value = 0.010
    if 'Coat IOR' in bsdf.inputs and not getattr(bsdf.inputs['Coat IOR'], 'is_linked'):
        bsdf.inputs['Coat IOR'].default_value = 1.52
    n_in = bsdf.inputs.get('Normal')
    if n_in and not getattr(n_in, 'is_linked'):
        g = _NodeGraph(nt)
        geom = g.node('ShaderNodeNewGeometry', 'Glass Geom')
        warp = g.noise(geom.outputs['Position'], scale=1.4, detail=2.0, rough=0.45)
        nrm = g.bump(warp, strength=0.018, dist=0.008)
        g.wire(nrm, n_in)


def _sharpen_stained_glass(mat: bpy.types.Material) -> None:
    """Sharpen colored/stained decorative glass while preserving its authored hue."""
    if not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return
    r_in = bsdf.inputs.get('Roughness')
    if r_in and not getattr(r_in, 'is_linked'):
        r_in.default_value = 0.024
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 1.0
    if 'Coat Roughness' in bsdf.inputs:
        bsdf.inputs['Coat Roughness'].default_value = 0.012
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.85


def upgrade_window_materials() -> int:
    """Rebuild all architectural glass/window materials across R256, KCL, Somerset House,
    Strand, Savoy, and 180 Strand with crisp dual-layer Fresnel glazing."""
    upgraded = 0
    for mat in list(bpy.data.materials):
        mname = getattr(mat, 'name')
        cfg = _WINDOW_PROFILES.get(mname)
        if cfg is None and mname.startswith('river180_glass'):
            cfg = _WINDOW_PROFILES['river180_glass_lit' if 'lit' in mname else 'river180_glass']
        elif cfg is None and mname in _EXTRA_HISTORIC_GLASS_NAMES:
            cfg = dict(_HISTORIC_SASH_PROFILE)
            ml = mname.lower()
            if 'warm' in ml or 'reading' in ml or 'window' in ml:
                cfg['lit_prob'] = 0.34
                cfg['emit_lo'] = 0.70
                cfg['emit_hi'] = 1.85
            elif 'shop' in ml:
                cfg = dict(_WINDOW_PROFILES['R256 | shopfront_dark'])
            elif 'smoke' in ml:
                cfg['tint_dark'] = (0.014, 0.018, 0.024, 1.0)
                cfg['f0'] = 0.22
        elif cfg is None and mname in _EXTRA_MODERN_GLASS_NAMES:
            cfg = dict(_MODERN_CURTAIN_PROFILE)
        elif mname in _TRANSPARENT_GLASS_NAMES:
            _sharpen_transparent_glass(mat)
            upgraded += 1
            continue
        elif mname in _STAINED_GLASS_NAMES:
            _sharpen_stained_glass(mat)
            upgraded += 1
            continue

        if cfg is None:
            continue
        _build_architectural_glass(mat, cfg)
        upgraded += 1
    return upgraded


# ---------------------------------------------------------------------------
# 2. Emissive Practical Globe & Lantern Boost
# ---------------------------------------------------------------------------

# Calibrated so globes stay visibly luminous and trigger Fog Glow (threshold ~1.35)
# even under sun.energy=14-15.
_EMISSIVE_BOOSTS: dict[str, tuple[tuple[float, float, float, float], float]] = {
    # Primary R256 & KCL streetlamp / signal globes
    'R256 | lamp_glow': ((1.0, 0.64, 0.24, 1.0), 28.0),
    'KCL | Dolphin lamp | opal globe': ((1.0, 0.68, 0.30, 1.0), 24.0),
    'R256 | sig_red': ((1.0, 0.10, 0.04, 1.0), 14.0),
    'R256 | sig_green': ((0.10, 1.0, 0.28, 1.0), 13.0),
    # Secondary historic / local lantern & opal diffuser materials present in scene
    'UG17 | lamp': ((1.0, 0.66, 0.28, 1.0), 16.0),
    'UG17 | light': ((1.0, 0.60, 0.22, 1.0), 16.0),
    'TP16 | opal': ((1.0, 0.68, 0.32, 1.0), 14.0),
    '2TP | lamp': ((1.0, 0.65, 0.27, 1.0), 15.0),
    'SB76 | lamp': ((1.0, 0.62, 0.24, 1.0), 15.0),
    'R15 | Bush \u00b7 Opal': ((1.0, 0.68, 0.32, 1.0), 14.0),
    'R16 Savoy F | opal': ((1.0, 0.64, 0.26, 1.0), 16.0),
    'CH17 \u2022 Frosted lamp diffuser': ((1.0, 0.72, 0.38, 1.0), 14.0),
    'OX20 | Dished opal lens': ((1.0, 0.70, 0.36, 1.0), 15.0),
    'R16 SCD garden | light diffuser': ((1.0, 0.66, 0.30, 1.0), 12.0),
    'H17 | blue lantern': ((0.22, 0.52, 1.0, 1.0), 10.0),
}


def _boost_emissive_material(
    mat: bpy.types.Material,
    color: tuple[float, float, float, float],
    strength: float,
) -> bool:
    if not mat.use_nodes or not mat.node_tree:
        return False
    nt = mat.node_tree
    for nd in nt.nodes:
        if nd.type == 'BSDF_PRINCIPLED':
            if 'Base Color' in nd.inputs and not nd.inputs['Base Color'].is_linked:
                nd.inputs['Base Color'].default_value = color
            if 'Roughness' in nd.inputs and not nd.inputs['Roughness'].is_linked:
                nd.inputs['Roughness'].default_value = 0.16
            if 'Emission Color' in nd.inputs:
                for lnk in list(nd.inputs['Emission Color'].links):
                    nt.links.remove(lnk)
                nd.inputs['Emission Color'].default_value = color
            if 'Emission Strength' in nd.inputs:
                for lnk in list(nd.inputs['Emission Strength'].links):
                    nt.links.remove(lnk)
                nd.inputs['Emission Strength'].default_value = strength
            return True
        if nd.type == 'EMISSION':
            for lnk in list(nd.inputs['Color'].links):
                nt.links.remove(lnk)
            for lnk in list(nd.inputs['Strength'].links):
                nt.links.remove(lnk)
            nd.inputs['Color'].default_value = color
            nd.inputs['Strength'].default_value = strength
            return True
    return False


def upgrade_emissive_globes() -> int:
    """Boost all emissive streetlamp, signal, and lantern globe materials."""
    boosted = 0
    for mname, (col, strength) in _EMISSIVE_BOOSTS.items():
        mat = bpy.data.materials.get(mname)
        if mat is not None and _boost_emissive_material(mat, col, strength):
            boosted += 1
    return boosted


# ---------------------------------------------------------------------------
# 3. Curated, Cutoff-Bounded Practical Lights
# ---------------------------------------------------------------------------

def _replace_collection(scene: bpy.types.Scene, col_name: str) -> bpy.types.Collection:
    old = bpy.data.collections.get(col_name)
    if old is not None:
        old_lights = []
        for obj in list(old.objects):
            if obj.type == 'LIGHT' and obj.data is not None:
                old_lights.append(obj.data)
            bpy.data.objects.remove(obj, do_unlink=True)
        for ld in old_lights:
            if ld.users == 0:
                bpy.data.lights.remove(ld)
        bpy.data.collections.remove(old)
    col = bpy.data.collections.new(col_name)
    scene.collection.children.link(col)
    return col


def _spawn_point_light(
    col: bpy.types.Collection,
    name: str,
    location: Vector,
    energy: float,
    color: tuple[float, float, float],
    radius: float,
    cutoff: float,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type='POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    if hasattr(ld, 'use_custom_distance'):
        ld.use_custom_distance = True
        ld.cutoff_distance = cutoff
    obj = bpy.data.objects.new(name, ld)
    obj.location = location
    col.objects.link(obj)
    return obj


def _raycast_ground_z(
    scene: bpy.types.Scene,
    depsgraph: bpy.types.Depsgraph,
    x: float,
    y: float,
    fallback_z: float,
    probe_top_z: float = 32.0,
) -> float:
    """Probe ground elevation downward while ignoring tall roofs."""
    hit, loc, norm, _, _, _ = scene.ray_cast(
        depsgraph,
        Vector((x, y, probe_top_z)),
        Vector((0.0, 0.0, -1.0)),
        distance=45.0,
    )
    if hit and norm.z > 0.75 and abs(loc.z - fallback_z) < 6.0:
        return loc.z
    return fallback_z


def spawn_practical_lights(scene: bpy.types.Scene) -> dict[str, int]:
    """Spawn ~60-110 cutoff-bounded warm practical lights across hero corridors."""
    col = _replace_collection(scene, 'Pack | Cinematic Practicals')
    dg = bpy.context.evaluated_depsgraph_get()

    counts = {
        'streetlamps': 0,
        'embankment_lamps': 0,
        'arch_washes': 0,
        'portico_uplights': 0,
        'strand_shopfronts': 0,
    }

    # --- A. R256 streetlamps (Strand, Aldwych, Essex St, Wellington St, Waterloo Br, Embankment) ---
    furn = bpy.data.collections.get('R256 | 07 Street furniture')
    placed_lamps: list[Vector] = []
    if furn is not None:
        # Local lantern offset matches build_district.py make_lamp_mesh() bracket head
        lantern_local = Vector((1.08, 0.0, 5.92))
        candidates: list[tuple[float, Vector]] = []
        for obj in furn.objects:
            if not obj.name.startswith('Lamp '):
                continue
            world_pos = obj.matrix_world @ lantern_local
            # Hero district bounding box covering Strand, Aldwych, Essex, Wellington,
            # Waterloo Bridge approaches, and Victoria Embankment
            if -540.0 <= world_pos.x <= 540.0 and -360.0 <= world_pos.y <= 460.0:
                # Prioritize proximity to Strand / Somerset / KCL axis (around x=20, y=90)
                dx = world_pos.x - 20.0
                dy = world_pos.y - 90.0
                priority = dx * dx + dy * dy
                candidates.append((priority, world_pos))

        candidates.sort(key=lambda item: item[0])
        for _, pos in candidates:
            if len(placed_lamps) >= 54:
                break
            if any((pos - prev).length < 16.0 for prev in placed_lamps):
                continue
            placed_lamps.append(pos)
            counts['streetlamps'] += 1
            _spawn_point_light(
                col,
                f'Practical | StreetLamp {counts["streetlamps"]:03d}',
                pos,
                energy=620.0,
                color=(1.0, 0.60, 0.22),
                radius=0.35,
                cutoff=24.0,
            )

    # --- B. Victoria Embankment Dolphin-lamp practicals ---
    emb_xs = (-150.0, -125.0, -100.0, -75.0, -50.0, -25.0, 0.0, 25.0, 50.0, 75.0, 100.0, 130.0, 160.0)
    for idx, ex in enumerate(emb_xs):
        ey = -40.0 + ex * 0.14
        _spawn_point_light(
            col,
            f'Practical | EmbankmentLamp {idx + 1:02d}',
            Vector((ex, ey, 7.6)),
            energy=680.0,
            color=(1.0, 0.64, 0.26),
            radius=0.38,
            cutoff=24.0,
        )
        counts['embankment_lamps'] += 1

    # --- C. Somerset House & KCL riverfront arch washes (aligned to watergate vault face Y ~ -14.3) ---
    arch_xs = (-104.0, -86.0, -68.0, -50.0, -32.0, -14.0, 4.0, 22.0)
    for idx, ax in enumerate(arch_xs):
        _spawn_point_light(
            col,
            f'Practical | RiverArchWash {idx + 1:02d}',
            Vector((ax, -15.6, 6.8)),
            energy=920.0,
            color=(1.0, 0.62, 0.24),
            radius=0.90,
            cutoff=26.0,
        )
        counts['arch_washes'] += 1

    # --- D. Somerset House riverfront terrace colonnade & KCL Strand/Riverfront porticos ---
    portico_specs = [
        # Somerset House upper colonnaded screens & central Palladian pavilion
        ('Practical | SomersetWestScreen', Vector((-94.5, -0.4, 13.8)), 780.0, 0.90, 25.0),
        ('Practical | SomersetCentralPavilion', Vector((-51.0, 0.8, 14.2)), 850.0, 0.95, 26.0),
        ('Practical | SomersetEastScreen', Vector((-7.0, 0.4, 13.8)), 780.0, 0.90, 25.0),
        ('Practical | KCLRiverPalladian', Vector((20.0, 3.2, 14.0)), 840.0, 0.90, 26.0),
        # KCL Smirke Entrance Portico (facing west into Somerset courtyard at X ~ 19.6)
        ('Practical | KCLPorticoSouth', Vector((18.2, 60.5, 15.8)), 1250.0, 0.65, 22.0),
        ('Practical | KCLPorticoCenter', Vector((18.2, 66.4, 16.4)), 1450.0, 0.70, 24.0),
        ('Practical | KCLPorticoNorth', Vector((18.2, 72.2, 15.8)), 1250.0, 0.65, 22.0),
        # Somerset House Strand carriage entrance
        ('Practical | SomersetStrandEntrance', Vector((-50.5, 132.0, 15.2)), 1350.0, 0.75, 24.0),
    ]
    for pname, ploc, penerg, prad, pcut in portico_specs:
        _spawn_point_light(
            col,
            pname,
            ploc,
            energy=penerg,
            color=(1.0, 0.65, 0.27),
            radius=prad,
            cutoff=pcut,
        )
        counts['portico_uplights'] += 1

    # --- E. Strand (#05) ground-floor shopfront spill lights (warm anchors in street shadows) ---
    # Strand corridor centerline from (-105, 156) through St Mary-le-Strand to (195, 174)
    p0 = Vector((-105.0, 156.0, 0.0))
    p1 = Vector((195.0, 174.0, 0.0))
    seg = p1 - p0
    perp = Vector((-seg.y, seg.x, 0.0)).normalized()

    # Alternating north/south facade spill bays along the corridor (7 stations x 2 sides = 14 lights)
    for i in range(7):
        u = (i + 0.5) / 7.0
        base_xy = p0 + seg * u
        for side_idx, lateral in enumerate((-11.0, 11.0)):
            sx = base_xy.x + perp.x * lateral
            sy = base_xy.y + perp.y * lateral
            # Skip lights that would land inside St Mary-le-Strand church island (X ~ 0..30)
            if -6.0 <= sx <= 34.0 and abs(lateral) < 12.0 and side_idx == 1:
                lateral_adj = 14.5
                sx = base_xy.x + perp.x * lateral_adj
                sy = base_xy.y + perp.y * lateral_adj
            gz = _raycast_ground_z(scene, dg, sx, sy, fallback_z=13.7, probe_top_z=24.0)
            counts['strand_shopfronts'] += 1
            side_tag = 'S' if lateral < 0.0 else 'N'
            _spawn_point_light(
                col,
                f'Practical | StrandShop {counts["strand_shopfronts"]:02d}_{side_tag}',
                Vector((sx, sy, gz + 2.85)),
                energy=850.0,
                color=(1.0, 0.63, 0.24),
                radius=0.75,
                cutoff=22.0,
            )

    return counts


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def apply_windows_and_practicals(scene: bpy.types.Scene) -> dict[str, Any]:
    """Apply golden-hour glass, emissive globe, and practical light upgrades to scene."""
    windows_upgraded = upgrade_window_materials()
    emissives_boosted = upgrade_emissive_globes()
    light_counts = spawn_practical_lights(scene)
    total_lights = sum(light_counts.values())

    print(
        'WINDOWS_PRACTICALS_UPGRADE: '
        f'glass={windows_upgraded}, emissives={emissives_boosted}, '
        f'lights={total_lights} '
        f'(street={light_counts["streetlamps"]}, '
        f'embankment={light_counts["embankment_lamps"]}, '
        f'arches={light_counts["arch_washes"]}, '
        f'porticos={light_counts["portico_uplights"]}, '
        f'strand_shops={light_counts["strand_shopfronts"]})',
        flush=True,
    )
    return {
        'windows_upgraded': windows_upgraded,
        'emissives_boosted': emissives_boosted,
        'lights_spawned': total_lights,
        'light_breakdown': light_counts,
    }
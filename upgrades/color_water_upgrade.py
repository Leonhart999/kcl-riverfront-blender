"""Cinematic color separation and Thames water specular upgrade for KCL Riverfront.

Targets Problem #3:
- Eliminates warm-brown shadow muddiness by combining cool diffuse sky fill,
  geometry-only cool-slate aerial perspective (preserving the upper blue sky
  and volumetric clouds), and calibrated LIFT_GAMMA_GAIN split-toning.
- Replaces the smooth frosted Thames appearance in wide aerials (#14) and
  low/mid river shots (#03, #13) with multi-scale directional waves, east-west
  wind lanes, crisp high-frequency capillary ripples, and distance-attenuated
  bump/roughness control for shimmering golden-hour sun glints.

Designed for Blender 4.3.2 (Cycles, AgX). All public entry points are idempotent.
"""

import math
import bpy


THAMES_MATERIAL_NAME = 'KCL | Thames | tidal silt and chop'


class _ShaderGraph:
    """Compact helper for building clean procedural ShaderNodeTree graphs."""

    def __init__(self, tree):
        self.tree = tree
        self.nodes = tree.nodes
        self.links = tree.links

    def node(self, bl_idname, name, loc=(0.0, 0.0)):
        nd = self.nodes.new(bl_idname)
        nd.name = name
        nd.label = name
        nd.location = loc
        return nd

    def link(self, src, dst):
        self.links.new(src, dst)

    def vmath(self, op, a, b, name, loc=(0.0, 0.0)):
        nd = self.node('ShaderNodeVectorMath', name, loc)
        nd.operation = op
        self._set_or_link(nd.inputs[0], a)
        self._set_or_link(nd.inputs[1], b)
        return nd.outputs['Vector']

    def math(self, op, a, b, name, loc=(0.0, 0.0), clamp=False):
        nd = self.node('ShaderNodeMath', name, loc)
        nd.operation = op
        nd.use_clamp = clamp
        self._set_or_link(nd.inputs[0], a)
        self._set_or_link(nd.inputs[1], b)
        return nd.outputs['Value']

    def remap(self, value, fmin, fmax, tmin, tmax, name, loc=(0.0, 0.0), clamp=True):
        nd = self.node('ShaderNodeMapRange', name, loc)
        nd.clamp = clamp
        self._set_or_link(nd.inputs['Value'], value)
        nd.inputs['From Min'].default_value = fmin
        nd.inputs['From Max'].default_value = fmax
        nd.inputs['To Min'].default_value = tmin
        nd.inputs['To Max'].default_value = tmax
        return nd.outputs['Result']

    def noise(self, vec, scale, detail, roughness, distortion, name, loc=(0.0, 0.0)):
        nd = self.node('ShaderNodeTexNoise', name, loc)
        self._set_or_link(nd.inputs['Vector'], vec)
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = roughness
        nd.inputs['Distortion'].default_value = distortion
        return nd.outputs['Fac']

    def mix_rgba(self, fac, col_a, col_b, name, blend_type='MIX', loc=(0.0, 0.0)):
        nd = self.node('ShaderNodeMix', name, loc)
        nd.data_type = 'RGBA'
        nd.blend_type = blend_type
        nd.clamp_factor = True
        self._set_or_link(nd.inputs[0], fac)
        self._set_or_link(nd.inputs[6], col_a)
        self._set_or_link(nd.inputs[7], col_b)
        return nd.outputs[2]

    def bump(self, height, strength, distance, name, normal=None, loc=(0.0, 0.0)):
        nd = self.node('ShaderNodeBump', name, loc)
        self._set_or_link(nd.inputs['Strength'], strength)
        nd.inputs['Distance'].default_value = distance
        self._set_or_link(nd.inputs['Height'], height)
        if normal is not None:
            self._set_or_link(nd.inputs['Normal'], normal)
        return nd.outputs['Normal']

    def _set_or_link(self, sock, val):
        if hasattr(val, 'node'):
            self.links.new(val, sock)
        else:
            sock.default_value = val


def upgrade_thames_water_cinematic(scene):
    """Upgrade the Thames water material with multi-scale directional waves and golden glints.

    Cleanly rebuilds the procedural node tree of 'KCL | Thames | tidal silt and chop'
    so repeated calls are strictly idempotent and unaffected by prior bump attenuation:
    1. East-west wind lanes alternating calm architectural reflection slicks and
       choppy sparkle bands.
    2. Three-tier wave normal stack:
       - Broad tidal swell (visible from high aerial distances in #14).
       - Directional wind wavelets combining anisotropic noise and wind-aligned wave
         bands tilted to catch the 13.5-15 deg WSW golden sun.
       - High-frequency capillary ripples for shimmering golden specular glints in
         #03, #13, and #14.
    3. CameraData View Z Depth bump attenuation plus a subtle far roughness floor
       to prevent harsh aliasing in wide aerials without reverting to matte/frosted water.
    4. Deep tidal green-slate water absorption so golden highlights pop cleanly.

    Returns the upgraded Material, or None if the material is not present.
    """
    _ = scene  # Kept in signature for consistent pipeline hooks.
    mat = bpy.data.materials.get(THAMES_MATERIAL_NAME)
    if mat is None:
        return None

    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    g = _ShaderGraph(nt)

    geom = g.node('ShaderNodeNewGeometry', 'CWU | Water Geometry', (-1400, 120))
    pos = geom.outputs['Position']
    cam = g.node('ShaderNodeCameraData', 'CWU | Camera Distance', (-1400, -140))
    view_z = cam.outputs['View Z Depth']

    # --- East-west wind lanes (calm mirror slicks vs exposed choppy sparkle lanes) ---
    wind_vec = g.vmath('MULTIPLY', pos, (0.018, 0.145, 0.05), 'CWU | Wind Fetch Scale', (-1160, 420))
    wind_raw = g.noise(wind_vec, 1.0, 3.6, 0.54, 0.34, 'CWU | Wind Lanes', (-940, 420))
    wind_gust = g.remap(wind_raw, 0.28, 0.72, 0.32, 1.00, 'CWU | Wind Gust Mask', (-700, 420))

    # --- Layer 1: Broad tidal swell (carries macro water structure into #14 aerials) ---
    swell_vec = g.vmath('MULTIPLY', pos, (0.095, 0.24, 0.05), 'CWU | Swell Scale', (-1160, 180))
    swell_h = g.noise(swell_vec, 1.0, 3.0, 0.48, 0.32, 'CWU | Tidal Swell', (-940, 180))
    swell_dist = g.remap(view_z, 15.0, 880.0, 0.44, 0.26, 'CWU | Swell Dist Falloff', (-700, 180))
    swell_gust = g.remap(wind_raw, 0.25, 0.75, 0.68, 1.00, 'CWU | Swell Wind Mod', (-700, 20))
    swell_str = g.math('MULTIPLY', swell_dist, swell_gust, 'CWU | Swell Strength', (-460, 120))

    # --- Layer 2: Directional wind wavelets (anisotropic noise + wind-aligned wave bands) ---
    wavelet_vec = g.vmath('MULTIPLY', pos, (0.42, 1.38, 0.18), 'CWU | Wavelet Scale', (-1160, -80))
    wavelet_n = g.noise(wavelet_vec, 1.0, 4.5, 0.56, 0.24, 'CWU | Wind Wavelet Noise', (-940, -80))

    # Directional wind ripples oriented across the WSW-ENE fetch to catch low sun glints
    band_vec = g.vmath('MULTIPLY', pos, (0.58, 0.28, 0.10), 'CWU | Wind Band Scale', (-1160, -280))
    wave_nd = g.node('ShaderNodeTexWave', 'CWU | Directional Wind Bands', (-940, -280))
    wave_nd.wave_type = 'BANDS'
    wave_nd.bands_direction = 'DIAGONAL'
    wave_nd.wave_profile = 'SIN'
    g.link(band_vec, wave_nd.inputs['Vector'])
    wave_nd.inputs['Scale'].default_value = 0.42
    wave_nd.inputs['Distortion'].default_value = 5.2
    wave_nd.inputs['Detail'].default_value = 3.2
    wave_nd.inputs['Detail Scale'].default_value = 1.6
    wave_nd.inputs['Detail Roughness'].default_value = 0.55

    wavelet_h = g.math(
        'ADD',
        g.math('MULTIPLY', wavelet_n, 0.68, 'CWU | Wavelet Noise Weight', (-700, -120)),
        g.math('MULTIPLY', wave_nd.outputs['Fac'], 0.32, 'CWU | Wind Band Weight', (-700, -280)),
        'CWU | Combined Wind Wavelets',
        (-460, -180),
    )
    wavelet_dist = g.remap(view_z, 12.0, 760.0, 0.54, 0.24, 'CWU | Wavelet Dist Falloff', (-700, -440))
    wavelet_str = g.math('MULTIPLY', wavelet_dist, wind_gust, 'CWU | Wavelet Strength', (-460, -360))

    # --- Layer 3: High-frequency capillary ripples (shimmering golden specular sparkles) ---
    cap_vec = g.vmath('MULTIPLY', pos, (2.15, 5.40, 0.75), 'CWU | Capillary Scale', (-1160, -580))
    cap_h = g.noise(cap_vec, 1.0, 6.0, 0.62, 0.18, 'CWU | Capillary Ripples', (-940, -580))
    cap_dist = g.remap(view_z, 10.0, 560.0, 0.48, 0.14, 'CWU | Capillary Dist Falloff', (-700, -580))
    cap_gust = g.remap(wind_raw, 0.26, 0.76, 0.20, 1.08, 'CWU | Capillary Gust Boost', (-700, -740))
    cap_str = g.math('MULTIPLY', cap_dist, cap_gust, 'CWU | Capillary Strength', (-460, -640))

    # --- Chained Bump Stack ---
    n_swell = g.bump(swell_h, swell_str, 0.18, 'CWU | Bump Tidal Swell', None, (-200, 100))
    n_wavelet = g.bump(wavelet_h, wavelet_str, 0.055, 'CWU | Bump Wind Wavelets', n_swell, (20, -40))
    n_final = g.bump(cap_h, cap_str, 0.018, 'CWU | Bump Capillary Chop', n_wavelet, (240, -180))

    # --- Deep tidal green-slate water absorption ---
    silt_vec = g.vmath('MULTIPLY', pos, (0.045, 0.095, 0.05), 'CWU | Silt Scale', (-940, 660))
    silt_fac = g.noise(silt_vec, 1.0, 3.0, 0.55, 0.25, 'CWU | Tidal Silt Variation', (-700, 660))
    water_col = g.mix_rgba(
        silt_fac,
        (0.010, 0.024, 0.028, 1.0),  # Deep cool tidal slate-teal
        (0.030, 0.044, 0.039, 1.0),  # Murky Thames green-slate silt
        'CWU | Deep Tidal Absorption',
        blend_type='MIX',
        loc=(-420, 660),
    )

    # --- Glossy wind-modulated roughness + subtle aerial anti-aliasing floor ---
    # Calm lanes stay crisp (~0.022) for architectural reflections; gust lanes open
    # slightly (~0.082) for shimmering golden sun streaks without frosted matting.
    wind_rough = g.remap(wind_raw, 0.26, 0.76, 0.022, 0.082, 'CWU | Wind Lane Roughness', (-420, 420))
    far_floor = g.remap(view_z, 90.0, 780.0, 0.0, 0.026, 'CWU | Far Anti-Alias Floor', (-420, 260))
    final_rough = g.math('ADD', wind_rough, far_floor, 'CWU | Final Water Roughness', (-160, 360), clamp=True)

    # --- Principled BSDF ---
    bsdf = g.node('ShaderNodeBsdfPrincipled', 'CWU | Thames Water BSDF', (520, 120))
    g.link(water_col, bsdf.inputs['Base Color'])
    g.link(final_rough, bsdf.inputs['Roughness'])
    bsdf.inputs['IOR'].default_value = 1.333
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.62
    g.link(n_final, bsdf.inputs['Normal'])

    # Subtle wet specular coat driven by the wavelet normal for razor-sharp sun glints
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.16
        bsdf.inputs['Coat Roughness'].default_value = 0.018
        bsdf.inputs['Coat IOR'].default_value = 1.333
        g.link(n_wavelet, bsdf.inputs['Coat Normal'])

    out = g.node('ShaderNodeOutputMaterial', 'CWU | Material Output', (840, 120))
    g.link(bsdf.outputs['BSDF'], out.inputs['Surface'])

    mat['cwu_thames_version'] = '1.0'
    return mat


def setup_cinematic_compositor(scene):
    """Build a movie-grade compositor chain for crisp warm/cool separation and film optics.

    Chain:
    1. Geometry-only Mist aerial perspective: strictly masks out sky pixels at
       Mist >= 0.96 so the deep blue upper sky and volumetric clouds remain vibrant,
       while distant London geometry recedes into cool-slate atmospheric depth
       instead of muddy warm-beige haze.
    2. Calibrated split-tone Color Balance (LIFT_GAMMA_GAIN): pushes shadows cleanly
       toward cool slate-blue/teal and sunlit highlights toward rich golden-amber.
    3. Dual-stage glare: soft FOG_GLOW + tight warm red-orange celluloid Halation on
       bright sun, water glint, and practical lamp highlights.
    4. Subtle CompositorNodeLensdist (index inputs[1]/inputs[2] for Blender 4.3,
       use_fit=True) + soft optical EllipseMask vignette.
    """
    scene.render.use_compositing = True
    scene.use_nodes = True

    if scene.view_layers:
        scene.view_layers[0].use_pass_mist = True

    world = scene.world
    if world is not None and hasattr(world, 'mist_settings'):
        world.mist_settings.start = 160.0
        world.mist_settings.depth = 1850.0
        world.mist_settings.falloff = 'QUADRATIC'

    nt = scene.node_tree
    nt.nodes.clear()
    new_node = nt.nodes.new
    new_link = nt.links.new

    rl = new_node('CompositorNodeRLayers')
    rl.name = 'CWU | Render Layers'
    rl.location = (-1200, 0)

    # 1. Geometry-only aerial perspective (strictly preserve sky at Mist >= 0.96)
    sky_keep = new_node('CompositorNodeMapRange')
    sky_keep.name = 'CWU | Sky Exclusion Mask'
    sky_keep.location = (-920, -240)
    sky_keep.use_clamp = True
    sky_keep.inputs['From Min'].default_value = 0.955
    sky_keep.inputs['From Max'].default_value = 0.996
    sky_keep.inputs['To Min'].default_value = 1.0
    sky_keep.inputs['To Max'].default_value = 0.0
    new_link(rl.outputs['Mist'], sky_keep.inputs['Value'])

    mist_depth = new_node('CompositorNodeMapRange')
    mist_depth.name = 'CWU | Geometry Mist Depth'
    mist_depth.location = (-920, -40)
    mist_depth.use_clamp = True
    mist_depth.inputs['From Min'].default_value = 0.0
    mist_depth.inputs['From Max'].default_value = 0.955
    mist_depth.inputs['To Min'].default_value = 0.0
    mist_depth.inputs['To Max'].default_value = 0.26
    new_link(rl.outputs['Mist'], mist_depth.inputs['Value'])

    mist_masked = new_node('CompositorNodeMath')
    mist_masked.name = 'CWU | Masked Mist Factor'
    mist_masked.location = (-680, -140)
    mist_masked.operation = 'MULTIPLY'
    new_link(mist_depth.outputs['Value'], mist_masked.inputs[0])
    new_link(sky_keep.outputs['Value'], mist_masked.inputs[1])

    mist_mix = new_node('CompositorNodeMixRGB')
    mist_mix.name = 'CWU | Cool-Slate Aerial Haze'
    mist_mix.location = (-440, 0)
    mist_mix.blend_type = 'MIX'
    # Cool Rayleigh slate-blue aerial haze prevents distant buildings from turning muddy brown
    mist_mix.inputs[2].default_value = (0.56, 0.65, 0.78, 1.0)
    new_link(mist_masked.outputs['Value'], mist_mix.inputs['Fac'])
    new_link(rl.outputs['Image'], mist_mix.inputs[1])

    # 2. Calibrated split-tone Color Balance (cool slate-blue/teal shadows vs golden-amber highlights)
    cb = new_node('CompositorNodeColorBalance')
    cb.name = 'CWU | Split-Tone Grade'
    cb.location = (-180, 0)
    cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.935, 0.985, 1.055)
    cb.gamma = (0.996, 1.000, 1.004)
    cb.gain = (1.062, 1.008, 0.918)
    new_link(mist_mix.outputs['Image'], cb.inputs['Image'])

    # 3a. Primary soft Fog Glow
    glare = new_node('CompositorNodeGlare')
    glare.name = 'CWU | Soft Fog Glow'
    glare.location = (120, 80)
    glare.glare_type = 'FOG_GLOW'
    glare.quality = 'HIGH'
    glare.threshold = 1.25
    glare.mix = -0.82
    glare.size = 7
    new_link(cb.outputs['Image'], glare.inputs['Image'])

    # 3b. Tight warm red-orange celluloid Halation on bright sun/water/lamp highlights
    hal = new_node('CompositorNodeGlare')
    hal.name = 'CWU | Halation Extract'
    hal.location = (120, -180)
    hal.glare_type = 'FOG_GLOW'
    hal.quality = 'HIGH'
    hal.threshold = 2.20
    hal.mix = 1.0
    hal.size = 6
    new_link(cb.outputs['Image'], hal.inputs['Image'])

    hal_tint = new_node('CompositorNodeMixRGB')
    hal_tint.name = 'CWU | Halation Red-Orange Tint'
    hal_tint.location = (340, -180)
    hal_tint.blend_type = 'MULTIPLY'
    hal_tint.inputs['Fac'].default_value = 1.0
    hal_tint.inputs[2].default_value = (1.0, 0.28, 0.08, 1.0)
    new_link(hal.outputs['Image'], hal_tint.inputs[1])

    hal_add = new_node('CompositorNodeMixRGB')
    hal_add.name = 'CWU | Halation Add'
    hal_add.location = (560, 0)
    hal_add.blend_type = 'ADD'
    hal_add.inputs['Fac'].default_value = 0.16
    new_link(glare.outputs['Image'], hal_add.inputs[1])
    new_link(hal_tint.outputs['Image'], hal_add.inputs[2])

    # 4a. Subtle cinema lens distortion & chromatic edge dispersion (Blender 4.3 index API)
    ldist = new_node('CompositorNodeLensdist')
    ldist.name = 'CWU | Cinema Lens Distortion'
    ldist.location = (800, 0)
    ldist.use_fit = True
    ldist.inputs[1].default_value = -0.004  # Distort
    ldist.inputs[2].default_value = 0.002   # Dispersion
    new_link(hal_add.outputs['Image'], ldist.inputs['Image'])

    # 4b. Soft optical vignette
    emask = new_node('CompositorNodeEllipseMask')
    emask.name = 'CWU | Vignette Mask'
    emask.location = (560, -300)
    emask.width = 0.88
    emask.height = 0.88

    vblur = new_node('CompositorNodeBlur')
    vblur.name = 'CWU | Vignette Blur'
    vblur.location = (800, -300)
    vblur.filter_type = 'FAST_GAUSS'
    vblur.use_relative = True
    vblur.factor_x = 28.0
    vblur.factor_y = 28.0
    new_link(emask.outputs['Mask'], vblur.inputs['Image'])

    vmix = new_node('CompositorNodeMixRGB')
    vmix.name = 'CWU | Optical Vignette'
    vmix.location = (1060, 0)
    vmix.blend_type = 'MULTIPLY'
    vmix.inputs['Fac'].default_value = 0.16
    new_link(ldist.outputs['Image'], vmix.inputs[1])
    new_link(vblur.outputs['Image'], vmix.inputs[2])

    comp = new_node('CompositorNodeComposite')
    comp.name = 'CWU | Composite'
    comp.location = (1300, 0)
    new_link(vmix.outputs['Image'], comp.inputs['Image'])

    return nt


def tune_golden_hour_lighting(scene):
    """Maximize cool-sky shadow fill vs warm low-angle golden sun contrast under AgX.

    Idempotently adjusts:
    1. Active renderable SUN light(s): warm golden-amber key (1.0, 0.67, 0.36),
       energy 16.0, and tighter 0.85 deg solar angular diameter so Thames capillary
       ripples catch sharper, higher-contrast golden sparkles.
    2. World shader diffuse ray split: keeps camera/glossy sky appearance untouched
       while cooling and boosting diffuse sky fill (0.76, 0.94, 1.22 at 1.18x strength)
       so shadowed recesses read clean slate-blue/cyan instead of warm brown.
    3. AgX color management: 'AgX - Medium High Contrast', exposure 0.12, gamma 1.0.

    Returns a summary dict of applied adjustments.
    """
    adjusted_suns = []
    for obj in scene.objects:
        if obj.type == 'LIGHT' and not obj.hide_render:
            light = obj.data
            if light is not None and light.type == 'SUN':
                light.color = (1.0, 0.67, 0.36)
                light.energy = 16.0
                light.angle = math.radians(0.85)
                adjusted_suns.append(obj.name)

    world_tuned = False
    world = scene.world
    if world is not None and world.use_nodes and world.node_tree is not None:
        wnt = world.node_tree
        out_nd = None
        for nd in wnt.nodes:
            if nd.type == 'OUTPUT_WORLD':
                out_nd = nd
                break

        if out_nd is not None and out_nd.inputs['Surface'].is_linked:
            existing_split = wnt.nodes.get('CWU | World Diffuse Split')
            if existing_split is not None:
                # Idempotent parameter refresh
                tint_nd = wnt.nodes.get('CWU | World Diffuse Tint')
                if tint_nd is not None:
                    tint_nd.inputs[7].default_value = (0.76, 0.94, 1.22, 1.0)
                world_tuned = True
            else:
                surf_sock = out_nd.inputs['Surface'].links[0].from_socket
                src_node = surf_sock.node
                if src_node.type == 'BACKGROUND':
                    orig_strength = src_node.inputs['Strength'].default_value
                    lp = wnt.nodes.new('ShaderNodeLightPath')
                    lp.name = 'CWU | World Light Path'
                    lp.location = (src_node.location.x - 220, src_node.location.y - 260)

                    tint = wnt.nodes.new('ShaderNodeMix')
                    tint.name = 'CWU | World Diffuse Tint'
                    tint.data_type = 'RGBA'
                    tint.blend_type = 'MULTIPLY'
                    tint.location = (src_node.location.x - 40, src_node.location.y - 200)
                    tint.inputs[0].default_value = 1.0
                    tint.inputs[7].default_value = (0.76, 0.94, 1.22, 1.0)
                    if src_node.inputs['Color'].is_linked:
                        wnt.links.new(src_node.inputs['Color'].links[0].from_socket, tint.inputs[6])
                    else:
                        tint.inputs[6].default_value = tuple(src_node.inputs['Color'].default_value)

                    diff_bg = wnt.nodes.new('ShaderNodeBackground')
                    diff_bg.name = 'CWU | World Diffuse BG'
                    diff_bg.location = (src_node.location.x + 180, src_node.location.y - 200)
                    diff_bg.inputs['Strength'].default_value = orig_strength * 1.18
                    wnt.links.new(tint.outputs[2], diff_bg.inputs['Color'])

                    mix_sh = wnt.nodes.new('ShaderNodeMixShader')
                    mix_sh.name = 'CWU | World Diffuse Split'
                    mix_sh.location = (src_node.location.x + 400, src_node.location.y - 60)
                    wnt.links.new(lp.outputs['Is Diffuse Ray'], mix_sh.inputs['Fac'])
                    wnt.links.new(surf_sock, mix_sh.inputs[1])
                    wnt.links.new(diff_bg.outputs['Background'], mix_sh.inputs[2])
                    wnt.links.new(mix_sh.outputs['Shader'], out_nd.inputs['Surface'])
                    world_tuned = True

    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.12
    scene.view_settings.gamma = 1.0

    return {
        'adjusted_suns': adjusted_suns,
        'world_diffuse_split': world_tuned,
        'view_transform': scene.view_settings.view_transform,
        'look': scene.view_settings.look,
        'exposure': scene.view_settings.exposure,
    }


def apply_color_water_upgrade(scene):
    """Apply all Problem #3 upgrades (water, lighting, compositor) to scene."""
    mat = upgrade_thames_water_cinematic(scene)
    lighting = tune_golden_hour_lighting(scene)
    comp = setup_cinematic_compositor(scene)
    return {
        'water_material': mat.name if mat is not None else None,
        'lighting': lighting,
        'compositor_nodes': len(comp.nodes) if comp is not None else 0,
    }

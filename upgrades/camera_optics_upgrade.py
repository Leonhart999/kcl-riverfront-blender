"""Cinema camera optics, arc-length trajectory, and Cycles motion-blur upgrade.

Self-contained drop-in upgrade module for ``render_golden_shots_pack.py`` that
addresses CG sharpness and robotic camera motion:

- Replaces unmotivated 2-6 mm linear micro-zooms with a curated set of cinema
  prime focal lengths (21 mm to 75 mm) plus per-shot optical metadata
  (``fstop``, ``exposure_offset``, ``shift_y``, ``shutter``).
- Reparameterizes Catmull-Rom camera trajectories by true arc length with
  smooth cinematic ease-in / ease-out so unequal control-point spacing never
  produces mechanical mid-shot speed changes.
- Computes low-pass-smoothed banking roll proportional to horizontal path
  curvature, layered multi-frequency helicopter/gimbal micro-drift, vertical
  lens shift, physical depth of field, and F-Curve keyframes (with Euler
  continuity) so Cycles evaluates genuine physical motion blur.
- Configures Cycles OPTIX with 16-bit PNG output, RGB_ALBEDO_NORMAL + ACCURATE
  OIDN denoising, animated seed, physical motion blur, and clean bounce limits.
"""

from __future__ import annotations

import bisect
import copy
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import bpy  # type: ignore
except ImportError:  # pragma: no cover - allows offline import/compile checks
    bpy = None

try:
    from mathutils import Euler, Quaternion, Vector  # type: ignore
except ImportError:  # pragma: no cover - minimal pure-Python fallback
    class Vector:  # type: ignore
        """Minimal 3D vector fallback when mathutils is unavailable."""

        def __init__(self, coords: Sequence[float]) -> None:
            self.x = float(coords[0])
            self.y = float(coords[1])
            self.z = float(coords[2])

        def copy(self) -> "Vector":
            return Vector((self.x, self.y, self.z))

        @property
        def length(self) -> float:
            return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

        def normalized(self) -> "Vector":
            n = self.length
            if n <= 1e-12:
                return Vector((0.0, 0.0, 0.0))
            return Vector((self.x / n, self.y / n, self.z / n))

        def lerp(self, other: "Vector", t: float) -> "Vector":
            return Vector((
                self.x + (other.x - self.x) * t,
                self.y + (other.y - self.y) * t,
                self.z + (other.z - self.z) * t,
            ))

        def __add__(self, other: "Vector") -> "Vector":
            return Vector((self.x + other.x, self.y + other.y, self.z + other.z))

        def __sub__(self, other: "Vector") -> "Vector":
            return Vector((self.x - other.x, self.y - other.y, self.z - other.z))

        def __neg__(self) -> "Vector":
            return Vector((-self.x, -self.y, -self.z))

        def __mul__(self, scalar: float) -> "Vector":
            return Vector((self.x * scalar, self.y * scalar, self.z * scalar))

        def __rmul__(self, scalar: float) -> "Vector":
            return self.__mul__(scalar)

    Euler = None  # type: ignore
    Quaternion = None  # type: ignore


# Per-shot cinema prime lenses, optical metadata, and targeted trajectory
# refinements keyed by shot slug.
SHOT_UPGRADE_SPECS: Dict[str, Dict[str, Any]] = {
    '01_TopDown_District_Drift': {
        'lens_start': 24.0,
        'lens_end': 24.0,
        'fstop': 11.0,
        'exposure_offset': -0.08,
        'shift_y': 0.0,
        'shutter': 0.18,
    },
    '02_TopDown_Somerset_PullUp': {
        'lens_start': 21.0,
        'lens_end': 21.0,
        'fstop': 11.0,
        'exposure_offset': -0.08,
        'shift_y': 0.0,
        'shutter': 0.18,
    },
    '03_Flyover_Thames_LowSkim': {
        'lens_start': 35.0,
        'lens_end': 35.0,
        'fstop': 8.0,
        'exposure_offset': 0.0,
        'shift_y': 0.03,
        'shutter': 0.12,
        'cam_pts': [
            (-125.0, -145.0, 5.2),
            (-20.0, -138.0, 9.0),
            (95.0, -132.0, 15.0),
            (205.0, -128.0, 23.0),
        ],
    },
    '04_Flyover_Waterloo_Bridge': {
        'lens_start': 40.0,
        'lens_end': 40.0,
        'fstop': 8.0,
        'exposure_offset': 0.0,
        'shift_y': 0.02,
        'shutter': 0.20,
    },
    '05_Flyover_Strand_Corridor': {
        'lens_start': 32.0,
        'lens_end': 32.0,
        'fstop': 5.6,
        'exposure_offset': 0.06,
        'shift_y': 0.03,
        'shutter': 0.14,
    },
    '06_Orbit_StMary_LeStrand': {
        'lens_start': 65.0,
        'lens_end': 65.0,
        'fstop': 5.0,
        'exposure_offset': 0.0,
        'shift_y': 0.03,
        'shutter': 0.22,
    },
    '07_Orbit_StClement_Danes': {
        'lens_start': 75.0,
        'lens_end': 75.0,
        'fstop': 5.0,
        'exposure_offset': 0.0,
        'shift_y': 0.03,
        'shutter': 0.22,
    },
    '08_Flyover_Aldwych_Crescent': {
        'lens_start': 35.0,
        'lens_end': 35.0,
        'fstop': 8.0,
        'exposure_offset': -0.02,
        'shift_y': 0.02,
        'shutter': 0.18,
    },
    '09_Dive_Kingsway_Axis': {
        'lens_start': 24.0,
        'lens_end': 24.0,
        'fstop': 8.0,
        'exposure_offset': -0.04,
        'shift_y': 0.0,
        'shutter': 0.18,
    },
    '10_Street_Essex_Descent': {
        'lens_start': 28.0,
        'lens_end': 28.0,
        'fstop': 4.5,
        'exposure_offset': 0.18,
        'shift_y': 0.06,
        'shutter': 0.35,
    },
    '11_Street_Wellington_Push': {
        'lens_start': 24.0,
        'lens_end': 24.0,
        'fstop': 4.5,
        'exposure_offset': 0.18,
        'shift_y': 0.06,
        'shutter': 0.35,
    },
    '12_Flyover_Temple_Roofs': {
        'lens_start': 50.0,
        'lens_end': 50.0,
        'fstop': 6.3,
        'exposure_offset': 0.02,
        'shift_y': 0.02,
        'shutter': 0.20,
    },
    '13_Reveal_KCL_Riverfront': {
        'lens_start': 54.0,
        'lens_end': 54.0,
        'fstop': 5.6,
        'exposure_offset': 0.0,
        'shift_y': -0.01,
        'shutter': 0.16,
    },
    '14_PullBack_Grand_Sunset': {
        'lens_start': 35.0,
        'lens_end': 35.0,
        'fstop': 9.0,
        'exposure_offset': -0.04,
        'shift_y': 0.03,
        'shutter': 0.18,
        'cam_pts': [
            (160.0, -108.0, 36.0),
            (210.0, -155.0, 56.0),
            (260.0, -205.0, 76.0),
            (310.0, -255.0, 96.0),
        ],
    },
}


# Arc-length lookup cache keyed by control-point coordinate tuples.
_ARCLENGTH_CACHE: Dict[Tuple[Tuple[float, float, float], ...], Tuple[List[float], List[float], float]] = {}


def _to_vec(pt: Any) -> Vector:
    if isinstance(pt, Vector):
        return pt.copy()
    return Vector((float(pt[0]), float(pt[1]), float(pt[2])))


def _smootherstep(u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def _cinematic_ease(u: float) -> float:
    """Smooth ease-in / ease-out that keeps gentle cruising velocity at endpoints."""
    u_clamped = max(0.0, min(1.0, float(u)))
    return 0.40 * _smootherstep(u_clamped) + 0.60 * u_clamped


def _catmull_rom(points: Sequence[Vector], t: float) -> Vector:
    n = len(points)
    if n == 0:
        raise ValueError('Catmull-Rom requires at least one control point.')
    if n == 1:
        return points[0].copy()
    if n == 2:
        return points[0].lerp(points[1], max(0.0, min(1.0, t)))

    t = max(0.0, min(1.0, float(t)))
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


def _get_arclength_lut(points: Sequence[Vector], samples: int = 256) -> Tuple[List[float], List[float], float]:
    """Return cached (t_values, normalized_s_values, total_length) for a spline."""
    key = tuple((round(p.x, 5), round(p.y, 5), round(p.z, 5)) for p in points)
    cached = _ARCLENGTH_CACHE.get(key)
    if cached is not None:
        return cached

    t_vals: List[float] = [i / samples for i in range(samples + 1)]
    cum_s: List[float] = [0.0]
    prev = _catmull_rom(points, 0.0)
    total = 0.0
    for i in range(1, samples + 1):
        cur = _catmull_rom(points, t_vals[i])
        total += (cur - prev).length
        cum_s.append(total)
        prev = cur

    if total > 1e-6:
        s_norm = [s / total for s in cum_s]
        s_norm[-1] = 1.0
    else:
        s_norm = list(t_vals)

    result = (t_vals, s_norm, total)
    _ARCLENGTH_CACHE[key] = result
    return result


def _invert_arclength(points: Sequence[Vector], s_target: float) -> float:
    """Map normalized arc-length fraction s_target in [0, 1] to spline parameter t."""
    s_target = max(0.0, min(1.0, float(s_target)))
    if s_target <= 0.0:
        return 0.0
    if s_target >= 1.0:
        return 1.0

    t_vals, s_norm, total = _get_arclength_lut(points)
    if total <= 1e-6:
        return s_target

    idx = bisect.bisect_right(s_norm, s_target) - 1
    idx = max(0, min(len(s_norm) - 2, idx))
    s0 = s_norm[idx]
    s1 = s_norm[idx + 1]
    frac = 0.0 if (s1 - s0) <= 1e-12 else (s_target - s0) / (s1 - s0)
    return t_vals[idx] + (t_vals[idx + 1] - t_vals[idx]) * frac


def upgrade_shots_cinematography(shots: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return a deep-copied, cinematography-upgraded list of shot definitions.

    Eliminates unmotivated linear micro-zooms in favor of cinema prime focal
    lengths spanning 21 mm to 75 mm, attaches per-shot optical metadata
    (``fstop``, ``exposure_offset``, ``shift_y``, ``shutter``), and applies
    clearance-verified trajectory refinements for hero shots #03 and #14.
    """
    upgraded: List[Dict[str, Any]] = []
    for raw in shots:
        shot = {}
        for k, v in raw.items():
            if k in ('cam_pts', 'tgt_pts'):
                shot[k] = [_to_vec(p) for p in v]
            else:
                shot[k] = copy.deepcopy(v)

        slug = shot.get('slug', '')
        spec = SHOT_UPGRADE_SPECS.get(slug)
        if spec is not None:
            shot['lens_start'] = float(spec['lens_start'])
            shot['lens_end'] = float(spec['lens_end'])
            shot['fstop'] = float(spec['fstop'])
            shot['exposure_offset'] = float(spec['exposure_offset'])
            shot['shift_y'] = float(spec['shift_y'])
            shot['shutter'] = float(spec['shutter'])
            if 'cam_pts' in spec:
                shot['cam_pts'] = [_to_vec(p) for p in spec['cam_pts']]
            if 'tgt_pts' in spec:
                shot['tgt_pts'] = [_to_vec(p) for p in spec['tgt_pts']]
        else:
            # Sensible cinema prime fallback for any custom shot not in the 14-shot table
            lens_mid = round(0.5 * (float(shot.get('lens_start', 35.0)) + float(shot.get('lens_end', 35.0))), 1)
            shot['lens_start'] = lens_mid
            shot['lens_end'] = lens_mid
            cat = str(shot.get('category', ''))
            is_street = 'Street' in cat
            is_orbit = 'Orbit' in cat
            shot.setdefault('fstop', 4.8 if is_street else (5.6 if is_orbit else 8.0))
            shot.setdefault('exposure_offset', 0.14 if is_street else 0.0)
            shot.setdefault('shift_y', 0.05 if is_street else 0.02)
            shot.setdefault('shutter', 0.35 if is_street else 0.18)

        upgraded.append(shot)
    return upgraded


def eval_shot_pose_arclength(shot: Dict[str, Any], u: float) -> Tuple[Vector, Vector, float]:
    """Evaluate camera position, look-at target, and focal length at normalized time ``u``.

    Uses true arc-length reparameterization of ``shot['cam_pts']`` combined with
    a smooth cinematic ease-in / ease-out curve so uneven control-point spacing
    never causes robotic mid-shot speed changes.
    """
    cam_pts = [_to_vec(p) for p in shot['cam_pts']]
    tgt_pts = [_to_vec(p) for p in shot['tgt_pts']]

    s_target = _cinematic_ease(u)
    t_arc = _invert_arclength(cam_pts, s_target)
    loc = _catmull_rom(cam_pts, t_arc)
    tgt = _catmull_rom(tgt_pts, t_arc)

    lens_start = float(shot['lens_start'])
    lens_end = float(shot['lens_end'])
    lens = lens_start + (lens_end - lens_start) * s_target
    return loc, tgt, lens


def _sample_horizontal_turn_rate(shot: Dict[str, Any], u: float, du: float = 0.02) -> float:
    """Estimate signed horizontal turn angle per unit arc step at ``u``."""
    u_prev = max(0.0, u - du)
    u_next = min(1.0, u + du)
    if (u_next - u_prev) < 1e-4:
        return 0.0
    p_prev, _, _ = eval_shot_pose_arclength(shot, u_prev)
    p_curr, _, _ = eval_shot_pose_arclength(shot, u)
    p_next, _, _ = eval_shot_pose_arclength(shot, u_next)

    v1x, v1y = p_curr.x - p_prev.x, p_curr.y - p_prev.y
    v2x, v2y = p_next.x - p_curr.x, p_next.y - p_curr.y
    n1 = math.hypot(v1x, v1y)
    n2 = math.hypot(v2x, v2y)
    if n1 < 0.25 or n2 < 0.25:
        return 0.0

    # Signed angle between consecutive horizontal velocity vectors
    cross_z = (v1x * v2y - v1y * v2x) / (n1 * n2)
    dot_xy = (v1x * v2x + v1y * v2y) / (n1 * n2)
    return math.atan2(cross_z, dot_xy)


def _compute_smoothed_banking_roll(shot: Dict[str, Any], u: float, loc: Vector, tgt: Vector) -> float:
    """Compute low-pass-smoothed banking roll (up to ~3.5 deg) on turns and orbits.

    Returns roll angle in radians. Suppressed for near-nadir top-down shots so
    plan-view aerials stay level.
    """
    view_vec = tgt - loc
    vlen = view_vec.length
    if vlen > 1e-5:
        # Suppress banking when camera looks nearly straight down (top-down shots)
        horiz_ratio = math.hypot(view_vec.x, view_vec.y) / vlen
        if horiz_ratio < 0.28:
            return 0.0
    else:
        return 0.0

    # 5-tap Gaussian low-pass stencil across u to eliminate spline-knot jitter
    stencil = (
        (-0.04, 0.10),
        (-0.02, 0.20),
        (0.00, 0.40),
        (0.02, 0.20),
        (0.04, 0.10),
    )
    weighted_turn = 0.0
    for offset, weight in stencil:
        u_s = max(0.0, min(1.0, u + offset))
        weighted_turn += weight * _sample_horizontal_turn_rate(shot, u_s, du=0.02)

    # Smoothly map horizontal curvature into cinema banking range (1.5-3.5 deg on orbits/turns)
    max_roll_rad = math.radians(3.5)
    # Soft saturation via tanh so gentle arcs sit around 1.5-2.5 deg and tight orbits peak ~3.2-3.5 deg
    roll_rad = max_roll_rad * math.tanh(weighted_turn * 11.0)
    return roll_rad


def _compute_gimbal_micro_drift(shot: Dict[str, Any], u: float) -> Tuple[float, float, float, float]:
    """Compute organic multi-frequency helicopter/gimbal micro-drift.

    Returns ``(pitch_rad, yaw_rad, roll_rad, drift_z_m)`` with attitude bounded
    within +/-0.12 deg and gentle vertical breathing.
    """
    shot_id = float(shot.get('id', 1))
    base_phase = u * math.pi * 2.0
    seed_a = shot_id * 1.73
    seed_b = shot_id * 2.91
    seed_c = shot_id * 0.87

    def _layered_wave(p1: float, p2: float, p3: float) -> float:
        # Normalized sum of 3 incommensurate sinusoids in [-1.0, 1.0]
        raw = (
            0.55 * math.sin(base_phase * 1.3 + p1)
            + 0.30 * math.sin(base_phase * 2.7 + p2)
            + 0.15 * math.sin(base_phase * 4.3 + p3)
        )
        return max(-1.0, min(1.0, raw))

    max_att_rad = math.radians(0.12)
    pitch_rad = max_att_rad * 0.75 * _layered_wave(seed_a, seed_b, seed_c)
    yaw_rad = max_att_rad * 0.65 * _layered_wave(seed_b + 1.1, seed_c + 2.3, seed_a + 0.5)
    roll_rad = max_att_rad * 1.00 * _layered_wave(seed_c + 2.0, seed_a + 0.9, seed_b + 1.7)

    cat = str(shot.get('category', ''))
    z_amp = 0.04 if 'Street' in cat else 0.09
    drift_z = z_amp * _layered_wave(seed_a + 0.6, seed_c + 1.4, seed_b + 2.2)
    return pitch_rad, yaw_rad, roll_rad, drift_z


def apply_cinema_camera_frame(
    cam_obj: Any,
    cam_data: Any,
    shot: Dict[str, Any],
    u: float,
    frame_idx: Optional[int] = None,
) -> Tuple[Vector, Vector, float]:
    """Position, orient, focus, and optionally keyframe a cinema camera at ``u``.

    Features:
    - Arc-length reparameterized Catmull-Rom pose via ``eval_shot_pose_arclength``
    - Low-pass-smoothed banking roll (1.5-3.5 deg on turns/orbits)
    - Multi-frequency helicopter/gimbal micro-drift (attitude +/-0.12 deg, Z breathing)
    - Architectural vertical lens shift (``cam_data.shift_y``)
    - Physical depth of field (``use_dof=True``, 7-blade aperture, per-shot f-stop)
    - F-Curve keyframe insertion for ``location``, ``rotation_euler``, ``lens``,
      ``focus_distance``, and ``shift_y`` when ``frame_idx`` is provided so
      Cycles computes genuine physical motion blur.
    """
    loc, tgt, lens = eval_shot_pose_arclength(shot, u)

    bank_roll = _compute_smoothed_banking_roll(shot, u, loc, tgt)
    drift_pitch, drift_yaw, drift_roll, drift_z = _compute_gimbal_micro_drift(shot, u)

    loc = Vector((loc.x, loc.y, loc.z + drift_z))
    focus_dist = max(4.0, (tgt - loc).length)

    q_base = (tgt - loc).to_track_quat('-Z', 'Y')
    if Quaternion is not None:
        q_drift = (
            Quaternion((0.0, 0.0, 1.0), bank_roll + drift_roll)
            @ Quaternion((1.0, 0.0, 0.0), drift_pitch)
            @ Quaternion((0.0, 1.0, 0.0), drift_yaw)
        )
        q_final = q_base @ q_drift
    else:
        q_final = q_base

    # Preserve Euler continuity across consecutive frames so Cycles motion blur
    # never interpolates across a +/-180 deg angle wrap.
    prev_euler = getattr(cam_obj, 'rotation_euler', None)
    if prev_euler is not None and frame_idx is not None and frame_idx > 1:
        euler_rot = q_final.to_euler('XYZ', prev_euler)
    else:
        euler_rot = q_final.to_euler('XYZ')

    cam_obj.location = loc
    cam_obj.rotation_euler = euler_rot
    cam_data.lens = float(lens)
    cam_data.shift_y = float(shot.get('shift_y', 0.0))

    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = focus_dist
    cam_data.dof.aperture_fstop = float(shot.get('fstop', 8.0))
    cam_data.dof.aperture_blades = 7

    if frame_idx is not None:
        cam_obj.keyframe_insert(data_path='location', frame=frame_idx)
        cam_obj.keyframe_insert(data_path='rotation_euler', frame=frame_idx)
        cam_data.keyframe_insert(data_path='lens', frame=frame_idx)
        cam_data.keyframe_insert(data_path='shift_y', frame=frame_idx)
        cam_data.dof.keyframe_insert(data_path='focus_distance', frame=frame_idx)

    return loc, tgt, float(lens)


def apply_shot_scene_settings(
    scene: Any,
    shot: Dict[str, Any],
    base_exposure: float = 0.14,
) -> None:
    """Apply per-shot shutter speed and exposure offset to the active scene."""
    if 'shutter' in shot:
        scene.render.motion_blur_shutter = float(shot['shutter'])
    if 'exposure_offset' in shot and hasattr(scene, 'view_settings'):
        scene.view_settings.exposure = float(base_exposure) + float(shot['exposure_offset'])


def configure_cycles_cinema(
    scene: Any,
    width: int,
    height: int,
    samples: int,
    shutter: float = 0.18,
) -> str:
    """Configure Cycles for cinema-grade rendering with physical motion blur.

    Enables OPTIX GPU (with CUDA/HIP/ONEAPI/CPU fallback), 16-bit RGB PNG,
    physical motion blur, RGB_ALBEDO_NORMAL + ACCURATE OIDN denoising, animated
    sampling seed, and tuned path-tracing bounce limits with caustics disabled.

    Returns the selected compute device family string (e.g. ``'OPTIX'``).
    """
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.use_persistent_data = True

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = float(shutter)
    if hasattr(scene.render, 'motion_blur_position'):
        scene.render.motion_blur_position = 'CENTER'

    scene.cycles.samples = int(samples)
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

    selected = 'CPU'
    if bpy is not None:
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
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
        except Exception:
            pass
    if selected == 'CPU':
        scene.cycles.device = 'CPU'

    print(
        f'CYCLES_CINEMA_READY: {selected} | {width}x{height} | samples={samples} | '
        f'motion_blur=True (shutter={shutter:.2f})',
        flush=True,
    )
    return selected


def verify_shot_clearance_arclength(
    scene: Any,
    shot: Dict[str, Any],
    samples: int = 25,
) -> Dict[str, Any]:
    """Raycast clearance check along an arc-length-reparameterized shot path."""
    if bpy is None:
        raise RuntimeError('verify_shot_clearance_arclength requires Blender (bpy).')

    dg = bpy.context.evaluated_depsgraph_get()
    dirs = [
        Vector((1.0, 0.0, 0.0)), Vector((-1.0, 0.0, 0.0)),
        Vector((0.0, 1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, -1.0)),
    ]
    min_clear = 999.0
    min_ground = 999.0
    los_blocked = 0
    for i in range(samples):
        u = i / max(1, samples - 1)
        loc, tgt, _ = eval_shot_pose_arclength(shot, u)
        for d in dirs:
            hit, hloc, _, _, _, _ = scene.ray_cast(dg, loc, d, distance=15.0)
            if hit:
                dist = (hloc - loc).length
                if d.z < -0.5:
                    min_ground = min(min_ground, dist)
                else:
                    min_clear = min(min_clear, dist)
        vec = tgt - loc
        vlen = vec.length
        if vlen > 1.0:
            hit, hloc, _, _, _, _ = scene.ray_cast(
                dg, loc, vec.normalized(), distance=min(12.0, vlen * 0.5)
            )
            if hit and (hloc - loc).length < 4.0:
                los_blocked += 1

    return {
        'min_lateral_m': round(min_clear, 2),
        'min_ground_m': round(min_ground, 2),
        'near_los_blocks': los_blocked,
    }

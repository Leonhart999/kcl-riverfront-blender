"""King's / THE TIDE COURT · a traversable camera rig for Blender 4.3.2.

The route follows the elevated quadrangle, through the South West Block, to
the upper river terrace. The lower pavement and the view across the water
are independent scout cameras, NOT teleports in the walk.

Local axes: +X east along the river, +Y inland, +Z up. Units: metres.
Yaw in degrees: 0 faces the river (-Y), +90 looks east, -90 west.
Control points: (x, y, floor_z, yaw, pitch, lens_shift_y).
Pass route, shots and/or measured levels to build_cameras(...) to adapt.
All travel and framing are baked. No handlers, scripts or files are required
to play or edit the resulting .blend. Camera switches are never bound.
"""
import bisect
import collections
import json
import math
import os

import bpy
from mathutils import Vector, Euler

RIG = "KCL | 90 • Camera department"
NAMES = ("CAM_01_Quadrangle", "CAM_02_Arch", "CAM_03_Terrace",
         "CAM_04_Embankment", "CAM_05_River", "CAM_06_Walk")
EYE = 1.635


def _ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def _euler(yaw, pitch):
    # Intrinsic X then Z leaves the horizon dead level, even across 180°.
    return (math.pi * 0.5 + math.radians(pitch), 0.0,
            math.pi + math.radians(yaw))


def _headings(a, b):
    """Shortest signed angular displacement; a may be unwrapped."""
    return ((b - a + 180.0) % 360.0) - 180.0


def _slopes(h, values):
    # Shape-preserving cubic Hermite interpolation; no swerving around knots.
    d = [(b - a) / width for a, b, width in zip(values, values[1:], h)]
    if len(d) == 1:
        return [d[0], d[0]]

    def cap(a, b, w, v):
        est = ((2 * w + v) * a - w * b) / (w + v)
        if est * a <= 0:
            return 0.0
        return math.copysign(min(abs(est), 3.0 * abs(a)), a)

    out = [cap(d[0], d[1], h[0], h[1])]
    for i, (a, b) in enumerate(zip(d, d[1:])):
        u, v = 2 * h[i+1] + h[i], 2 * h[i] + h[i+1]
        out.append((u + v) / (u / a + v / b) if a * b > 0.0 else 0.0)
    out.append(cap(d[-1], d[-2], h[-1], h[-2]))
    return out


class Path:
    """Convert a non-uniform authored rail to approximately constant m/s."""
    def __init__(self, controls):
        self.knots = [list(map(float, p)) for p in controls]
        if len(self.knots) < 2 or any(len(p) != 6 or not all(map(math.isfinite, p))
                                     for p in self.knots):
            raise ValueError("Supply at least two finite (x,y,z,yaw,pitch,shift) rows")
        self.chords = []
        for a, b in zip(self.knots, self.knots[1:]):
            length = math.dist(a[:3], b[:3])
            if length < 1e-4:
                raise ValueError("Coincident route controls; change position or omit")
            self.chords.append(length)
            b[3] = a[3] + _headings(a[3], b[3])
        self.deriv = list(zip(*[_slopes(self.chords, col) for col in zip(*self.knots)]))
        self.distances = [0.0]
        self.params = [0.0]
        self.knot_s = [0.0]
        prev = self.knots[0][:3]
        for seg, length in enumerate(self.chords):
            n = max(12, int(math.ceil(length / .06)))
            for j in range(1, n+1):
                t = seg + j/n
                pos = self.evaluate(t)[:3]
                self.distances.append(self.distances[-1] + math.dist(prev, pos))
                self.params.append(t)
                prev = pos
            self.knot_s.append(self.distances[-1])
        self.length = self.distances[-1]

    def evaluate(self, t):
        i = min(int(t), len(self.chords)-1)
        u = t - i
        v = 1.0 - u
        a, b = v*v*(1+2*u), u*u*(1+2*v)
        c, d = u*v*v*self.chords[i], -v*u*u*self.chords[i]
        return tuple(a*p + b*q + c*j + d*k for p, q, j, k in zip(
            self.knots[i], self.knots[i+1], self.deriv[i], self.deriv[i+1]))

    def at(self, metres):
        metres = min(self.length, max(0.0, float(metres)))
        i = max(0, bisect.bisect_left(self.distances, metres)-1)
        d0 = self.distances[i]
        r = (metres-d0) / max(1e-9, self.distances[i+1] - d0)
        return self.evaluate(self.params[i] + r*(self.params[i+1]-self.params[i]))


def default_route(deck_z=12.35, axis_x=7.0, arch_y=14.0, terrace_y=6.0,
                  start_y=87.0, west_x=-48.0, deck_height=None):
    """Deck remains level unless an explicit function deck_height(x,y) is supplied."""
    a, t, x, e, z = arch_y, terrace_y, axis_x, start_y, deck_z
    if e - a < 26 or a - t < 4 or x - west_x < 19:
        raise ValueError("Provide a custom route for a shorter court / tighter terrace")
    # Bird's eye: forward, deliberate glance to portico on left, straighten,
    # thread centre of the vault, absorb water, curve west to the riverfront.
    controls = [
        (x-.78, e, z, 16.0, 3.75, .095),
        (x-.85, a+.85*(e-a), z, 18.5, 4.1, .108),
        (x-.82, a+.68*(e-a), z, 34.5, 7.8, .124),
        (x-.75, a+.56*(e-a), z, 54.0, 10.3, .136),
        (x-.49, a+.43*(e-a), z, 23.0, 5.9, .104),
        (x-.12, a+.29*(e-a), z, 5.6, 2.6, .078),
        (x, a+.15*(e-a), z, 1.2, 2.0, .065),
        (x, a+2.2, z, 0.0, 0.8, .046),
        (x, a-1.3, z, -.5, -.3, .042),
        (x-.08, t+.48*(a-t), z, -8.0, -.9, .035),
        (x-.84, t+.185*(a-t), z, -24.5, -1.85, .027),
        (x-2.45, t+.32, z, -49.0, -1.2, .033),
        (x-4.65, t, z, -78.0, .6, .048),
        (x-8.0, t, z, -98.0, 2.2, .068),
        (x-.60*(x-west_x), t-.28, z, -106.0, 2.55, .072),
        (west_x, t-.55, z, -70.5, -.85, .042)]
    if deck_height:
        for i, row in enumerate(controls):
            controls[i] = (*row[:2], float(deck_height(*row[:2])), *row[3:])
    return controls


def default_shots(controls, deck_z, road_z, axis_x, arch_y, terrace_y,
                  walk_lens=24.0, river_z=0.0, eye=EYE):
    """Shot rows use CAMERA height and additional lens in mm (not floor height)."""
    x, y, z, yaw, pitch, shift = controls[0]
    a = axis_x
    return [
        (x, y, z+eye, yaw, pitch, shift, walk_lens),
        (a-.6, arch_y+13.2, deck_z+eye, 4.7, 4.0, .104, 29.5),
        (a-2.7, terrace_y-2.2, deck_z+eye, -106.0, 2.5, .078, 28.0),
        (a+19.6, -33.5, road_z+eye, -148.0, 5.4, .115, 27.5),
        (a+50, -268, river_z+6.1, -162.0, .55, .026, 66.0)]


def _new_camera(collection, name, row):
    x, y, z, yaw, tilt, shift, lens = row
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    collection.objects.link(cam)
    data.lens, data.sensor_width, data.sensor_fit = lens, 36.0, 'HORIZONTAL'
    data.shift_y, data.clip_start, data.clip_end = shift, .045, 4500
    data.dof.use_dof = False
    data.display_size = .52
    data.passepartout_alpha = .925
    data.show_passepartout = True
    data.show_composition_thirds = True
    cam.rotation_mode = 'XYZ'
    cam.location = (x, y, z)
    cam.rotation_euler = _euler(yaw, tilt)
    cam["rig"] = RIG
    return cam


def _curve_keys(block, channel, index, frames, values):
    # Bulk insertion avoids thousands of dependency graph updates in a city.
    if not block.animation_data:
        block.animation_data_create()
    if block.animation_data.action is None:
        block.animation_data.action = bpy.data.actions.new(block.name + ' | Travel')
    action = block.animation_data.action
    if hasattr(action, 'fcurves'):
        fc = action.fcurves.new(channel, index=index)
        fc.keyframe_points.add(len(frames))
        fc.keyframe_points.foreach_set('co', [p for pair in zip(frames,values) for p in pair])
        for point in fc.keyframe_points:
            point.interpolation = 'LINEAR'
        fc.update()
    else:
        # Fallback for post-legacy Actions. Curves use standard key insertion.
        for frame, value in zip(frames, values):
            if channel == 'shift_y':
                setattr(block, channel, value)
                block.keyframe_insert(data_path=channel, frame=frame)
            else:
                getattr(block, channel)[index] = value
                block.keyframe_insert(data_path=channel, index=index, frame=frame)


def _travel_distance(sec, seconds, length, ramp):
    # 0.9s soft starts / finishes. Integrate smoothstep for exact end positions.
    sec = min(seconds, max(0.0, sec))
    if ramp <= 0:
        return sec * length / seconds
    if sec > seconds-ramp:
        return length - _travel_distance(seconds-sec, seconds, length, ramp)
    if sec < ramp:
        x = sec / ramp
        return length / (seconds-ramp) * ramp * (x**3 - .5*x**4)
    return length / (seconds-ramp) * (sec-ramp*.5)


def build_cameras(deck_z=12.35, road_z=3.35, axis_x=7.0, arch_y=14.0,
                  terrace_y=6., start_y=87., west_x=-48., route=None, shots=None,
                  speed=1.35, eye=EYE, walk_lens=24.0, deck_height=None,
                  river_z=0.0, fps=None, activate=True, set_range=True,
                  markers=True, stride=3, sway=.0, scene=None):
    """Install 5 stills + 1 smooth continuous walk. Does not save or render.

    Supply 5 shots, each (x,y,camera_z,yaw,pitch,shift_y,lens_mm), if custom.
    A non-zero sway is a real displacement in metres (try .005). Zero = gimbal.
    Use the final object as scene.camera to play. First object is the hero.
    """
    scene = scene or bpy.context.scene
    if any(bpy.data.objects.get(n) for n in NAMES):
        raise ValueError('KCL cameras already exist; use an empty build scene')
    if not (speed > 0.0 and 1 <= stride <= 12 and 0 <= sway <= .05):
        raise ValueError('Camera speed, key stride or sway out of bounds')
    controls = list(route) if route is not None else default_route(
        deck_z, axis_x, arch_y, terrace_y, start_y, west_x, deck_height)
    rail = Path(controls)
    if shots is None:
        shots = default_shots(controls, deck_z, road_z, axis_x, arch_y,
                              terrace_y, walk_lens, river_z, eye)
    if len(shots) != 5 or any(len(row) != 7 for row in shots):
        raise ValueError('Provide exactly 5 stills of 7 fields each')
    if fps is not None:
        scene.render.fps, scene.render.fps_base = round(fps), 1.0
    rate = scene.render.fps / scene.render.fps_base
    ramp = min(.95, .3*rail.length/speed)
    total_frames = max(1, round((rail.length/speed + ramp) * rate))
    seconds = total_frames/rate
    start = 1
    end = start+total_frames
    frames = list(range(start,end,int(stride))) + [end]
    samples, ds = [], []
    for f in frames:
        t = (f-start)/rate
        d = _travel_distance(t, seconds, rail.length, ramp)
        ds.append(d)
        x,y,z,yaw,tilt,shift = rail.at(d)
        if sway > 0:
            bob = sway * _ease(d/2) * _ease((rail.length-d)/2)
            phase = d*(2*math.pi/1.53)
            z += bob*.7 * math.sin(phase*2)
            x += bob * math.cos(math.radians(yaw)) * math.sin(phase)
            y += bob * math.sin(math.radians(yaw)) * math.sin(phase)
        samples.append((x,y,z+eye,*_euler(yaw,tilt),shift))
    collection = bpy.data.collections.new(RIG)
    scene.collection.children.link(collection)
    cameras = [_new_camera(collection, n, row) for n,row in zip(NAMES,shots)]
    x,y,z,a,b,s = controls[0]
    walk = _new_camera(collection, NAMES[-1], (x,y,z+eye,a,b,s,walk_lens))
    for i in range(6):
        _curve_keys(walk, 'location' if i<3 else 'rotation_euler', i%3,
                    frames, [row[i] for row in samples])
    _curve_keys(walk.data,'shift_y',0,frames,[r[6] for r in samples])
    walk["walk_anchors"] = json.dumps(controls, ensure_ascii=False)
    walk["walk_length_m"] = rail.length
    walk["walk_seconds"] = seconds
    walk["walk_speed_mps"] = speed
    walk["walk_eye_m"] = eye
    walk["walk_first"] = start
    walk["walk_last"] = end
    walk["walk_rate"] = rate
    walk["walk_key_stride"] = int(stride)
    walk["walk_notes"] = "Select this camera, Ctrl-Numpad 0, then play. Unbound timeline markers."
    cameras.append(walk)
    if set_range:
        scene.frame_start, scene.frame_end = start, end
    if markers:
        for i, st in enumerate(rail.knot_s):
            if len(controls) == 16:
                names = {0:"I · Quad",3:"II · Portico",6:"III · Arch",
                         8:"IV · Threshold",10:"V · Thames",13:"VI · Terrace",15:"VII · West"}
                if i not in names:
                    continue
                label = names[i]
            else:
                label = "Gate %02d" % (i+1)
            f = frames[min(len(frames)-1,bisect.bisect_left(ds,st))]
            scene.timeline_markers.new("KCL · "+label, frame=f)
    if activate:
        scene.camera = cameras[0]
    return cameras


# --------------------------- Inspection only ------------------------------
def image_audit():
    missing, external, untested = [], [], []
    def check_image(im):
        if im.source in {'GENERATED','VIEWER'} or im.packed_file:
            return
        if not im.filepath or im.source in {'TILED','SEQUENCE'}:
            untested.append(im.name)
            return
        path = bpy.path.abspath(im.filepath, library=im.library)
        (external if os.path.isfile(path) else missing).append(im.name)
    for im in bpy.data.images:
        if im.users > 0:
            check_image(im)
    for lib in bpy.data.libraries:
        if lib.filepath and not os.path.isfile(bpy.path.abspath(lib.filepath)):
            missing.append("LIB: " + lib.name)
    return {"missing":sorted(missing), "external":sorted(external),
            "manual_check":sorted(untested)}


class _Neighborhood:
    """Sparse broadphase in world space; query Blender's evaluated local BVHs.

    One depsgraph snapshot for the whole shot. Ignores render-hidden proxies.
    Designed for a static scene; moving geometry needs a separate review.
    """
    def __init__(self, positions, radius=2.25):
        self.bucket = collections.defaultdict(list)
        self.r = radius
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.cell = 4.0
        self.untested = set()
        self.geometry = 0
        keys = {self._key(p) for p in positions}
        self.occupied = keys
        ix, iy = zip(*keys)
        lowx, lowy = min(ix), min(iy)
        highx, highy = max(ix), max(iy)
        zlo, zhi = min(p.z for p in positions)-radius, max(p.z for p in positions)+radius
        for inst in self.dg.object_instances:
            ob = inst.object
            if (ob.type not in {'MESH','CURVE','FONT','SURFACE','META'} or
                ob.hide_render or ob.get("kcl_noncolliding",False)):
                continue
            mw = inst.matrix_world.copy()
            if not ob.bound_box:
                continue
            corners = [mw @ Vector(v) for v in ob.bound_box]
            xx,yy,zz = zip(*corners)
            if min(zz) > zhi or max(zz) < zlo:
                continue
            left = max(lowx, math.floor((min(xx)-radius)/self.cell))
            right = min(highx, math.floor((max(xx)+radius)/self.cell))
            bottom = max(lowy, math.floor((min(yy)-radius)/self.cell))
            top = min(highy, math.floor((max(yy)+radius)/self.cell))
            if left > right or bottom > top:
                continue
            hits = [(i,j) for i in range(left,right+1)
                    for j in range(bottom,top+1) if (i,j) in keys]
            if not hits:
                continue
            if ob.type == 'MESH' and not len(ob.data.polygons):
                continue
            try:
                inv = mw.inverted()
            except ValueError:
                self.untested.add(ob.name)
                continue
            record = (ob, inv, inv.to_3x3(), min(xx),max(xx),min(yy),max(yy),min(zz),max(zz))
            for key in hits:
                self.bucket[key].append(record)
            self.geometry += 1

    def _key(self,p):
        return (math.floor(p.x/self.cell), math.floor(p.y/self.cell))

    def cast(self, centre, p0, p1):
        direction = p1-p0
        length = direction.length
        if length <= 1e-6:
            return None
        x0,y0,z0 = p0
        x1,y1,z1 = p1
        xl, xh = min(x0,x1)-.0001, max(x0,x1)+.0001
        yl, yh = min(y0,y1)-.0001, max(y0,y1)+.0001
        zl, zh = min(z0,z1)-.0001, max(z0,z1)+.0001
        best = None
        for ob, inv, rotation, a,b,c,d,e,f in self.bucket[self._key(centre)]:
            if b<xl or a>xh or d<yl or c>yh or f<zl or e>zh:
                continue
            start = inv @ p0
            local = rotation @ direction
            l = local.length
            if l < 1e-10:
                continue
            try:
                hit, loc, normal, face = ob.ray_cast(
                    start,local/l,distance=l+1e-5,depsgraph=self.dg)
            except (RuntimeError, TypeError, ValueError):
                self.untested.add(ob.name)
                continue
            if hit:
                dt = (loc - start).length / l
                if best is None or dt < best[0]:
                    n = rotation.transposed() @ normal
                    n.normalize()
                    best = (dt, ob.name, n)
        if best is not None:
            return (best[1], length*best[0], best[2])
        return None


def _values(cam, frames):
    """Read baked animation, including any subsequent direct key edits."""
    act = cam.animation_data.action if cam.animation_data else None
    if act is None or not hasattr(act, 'fcurves') or cam.parent or cam.constraints:
        raise ValueError('Audit requires an unparented 4.x baked walk rig')
    curves = [act.fcurves.find(kind,index=i)
              for kind in ("location","rotation_euler") for i in range(3)]
    if not all(curves):
        raise ValueError('Incomplete camera location/euler tracks')
    return [([fc.evaluate(f) for fc in curves]) for f in frames]


def audit_route(camera=None, spacing=.22, radius=.28, detailed=False,
                scene=None, max_examples=32):
    """Check the actual baked F-curves against a snapshot of evaluated geometry.

    For initial pass try spacing=.4, for final review .10 and detailed=True.
    No files are modified. Findings are sample checks, not a walkable guarantee.
    Exclude intentional fog boxes or trigger volumes via kcl_noncolliding=True.
    """
    scene = scene or bpy.context.scene
    cam = camera or bpy.data.objects[NAMES[-1]]
    a, b = cam['walk_first'], cam['walk_last']
    eye = cam['walk_eye_m']
    fps = scene.render.fps/scene.render.fps_base
    if not (0 < spacing < 1.0 and .10 <= radius <= .7):
        raise ValueError('Spacing 0–1m and test radius .1–.7m expected')
    stride = max(1, math.floor(spacing*fps / cam['walk_speed_mps']))
    frames = list(range(a,b,stride)) + [b]
    values = _values(cam,frames)
    pp = [Vector(r[:3]) for r in values]
    bpy.context.view_layer.update()
    env = _Neighborhood(pp,radius=max(eye+.6, 2.25))
    counters = collections.Counter()
    notes, seen = [], set()
    ground_types = collections.Counter()
    speed_peak, pan_peak = 0, 0
    travelled, min_eye, max_eye = 0, None, None
    def flag(reason, obj=None, number=None):
        counters[reason] += 1
        key = (reason,obj,round(f/fps/4))
        if len(notes) < max_examples and key not in seen:
            seen.add(key)
            notes.append({"frame":int(f),"position":[round(v,3) for v in p],
                          "check":reason,"object":obj,
                          "value":round(number,3) if number is not None else None})
    up = Vector((0,0,1))
    axes = [Vector((math.cos(t*math.pi/4),math.sin(t*math.pi/4),0))
            for t in range(4 if detailed else 2)]
    if not detailed:
        axes[1] = Vector((0,1,0))
    for i, (f,p,row) in enumerate(zip(frames, pp, values)):
        if i:
            dt = (f-frames[i-1])/fps
            distance = (p-pp[i-1]).length
            travelled += distance
            speed_peak = max(speed_peak,distance/dt)
            pan_peak = max(pan_peak,abs(math.degrees(row[5]-values[i-1][5]))/dt)
            if distance/dt > cam['walk_speed_mps'] * 1.13:
                flag('speed_spike',None,distance/dt)
        ground = env.cast(p,p,p-up*(eye+.55))
        if ground:
            name,height,normal = ground
            ground_types[name]+=1
            min_eye = min(height,min_eye) if min_eye is not None else height
            max_eye = max(height,max_eye) if max_eye is not None else height
            if abs(height-eye) > .14:
                flag('elevation_or_obstacle',name,height)
            if abs(normal.z) < .84:
                flag('steep_support',name,normal.z)
        else:
            flag('no_support')
        hit = env.cast(p,p,p+up*.32)
        if hit:
            flag('head_clearance',hit[0],hit[1])
        for level in ((.18,.52,1.03,eye) if detailed else (.25,1.05,eye)):
            q = p + up*(level-eye)
            if i:
                hit = env.cast(p,pp[i-1]+up*(level-eye),q)
                if hit:
                    flag('crossing',hit[0],level)
            for axis in axes:
                hit = env.cast(p,q-axis*radius,q+axis*radius)
                if hit:
                    flag('body_clearance',hit[0],level)
                    break
        rot = Euler(row[3:6]).to_matrix()
        far = p + (rot @ Vector((0,0,-1)))*1.75
        hit = env.cast(p,p,far)
        if hit:
            flag('view_blocked',hit[0],hit[1])
        if detailed:
            for sx, sy in ((-1,1),(1,1),(-1,-1),(1,-1)):
                direction = rot @ Vector((sx*.80,sy*.64,-1)).normalized()
                hit = env.cast(p,p,p+direction*.25)
                if hit:
                    flag('near_lens',hit[0],hit[1])
                    break
            for side in (-1,1):
                # Sample ground under shoulders perpendicular to motion, not gaze.
                delta = pp[min(i+1,len(pp)-1)] - pp[max(0,i-1)]
                right = Vector((-delta.y, delta.x,0)).normalized()
                q = p+side*right*radius
                hit = env.cast(p,q,q-up*(eye+.38))
                if not hit or abs(hit[1]-eye) > .18:
                    flag('edge_or_step',hit[0] if hit else None,side)
    files = image_audit()
    return {"camera":cam.name,"frame_start":a,"frame_end":b,"samples":len(frames),
            "snapshot":int(scene.frame_current),"geometry_nearby":env.geometry,
            "distance_m":round(travelled,3),"duration_s":round((b-a)/fps,3),
            "max_speed_mps":round(speed_peak,3),"peak_yaw_deg_s":round(pan_peak,2),
            "eye_clearance_m":[round(x,3) if x is not None else None for x in (min_eye,max_eye)],
            "supports":dict(ground_types.most_common(12)),
            "flags":dict(counters),"examples":notes,"manual_geometry":sorted(env.untested),
            "images":files,"sample_checks_pass":not counters and not env.untested
                         and not files["missing"] and not files["manual_check"]}


def render_frame_check(path, sample_limit=1536):
    """Review a PNG/JPEG/EXR proof via Blender. No saved image edits.

    Alert on blank, mostly clipped or magenta frames. Exposure and composition
    still require visual judgment. Also returns the image dimensions.
    """
    path = bpy.path.abspath(os.fspath(path))
    if not os.path.isfile(path):
        return {"ok":False,"alerts":["missing_frame"]}
    im = bpy.data.images.load(path,check_existing=False)
    try:
        w,h = map(int,im.size)
        if not w or not h:
            return {"ok":False,"alerts":["empty_image"]}
        # A single slice per sampled row avoids per-channel RNA lookups.
        ch = im.channels
        step = max(1,int(math.sqrt(w*h/max(16,sample_limit))))
        if ch < 3:
            return {"ok":False,"alerts":["not_RGB"],"channels":ch}
        lum, mag, trans = [],0,0
        pixels = im.pixels
        for y in range(min(step//2,h-1),h,step):
            line = pixels[y*w*ch:(y+1)*w*ch]
            for x in range(min(step//2,w-1),w,step):
                r,g,b = line[x*ch:x*ch+3]
                lum.append(.2126*r + .7152*g + .0722*b)
                mag += r>.75 and g<.045 and b>.75
                trans += ch>3 and line[x*ch+3] < .025
        lum.sort()
        n = len(lum)
        p2,p50,p98 = (lum[int((n-1)*p)] for p in (.02,.50,.98))
        problems = []
        if not all(math.isfinite(x) for x in lum):
            problems.append("non_finite")
        if p98 < .006 or p98-p2 < .0025:
            problems.append("dark_or_blank")
        if p2 > .93 and im.file_format not in {'OPEN_EXR','OPEN_EXR_MULTILAYER'}:
            problems.append("clipped_highlights")
        if mag/n > .002:
            problems.append("possible_missing_texture")
        if trans/n > .6:
            problems.append("mostly_transparent")
        return {"size":[w,h],"p02_p50_p98_linear":[round(x,5) for x in (p2,p50,p98)],
                "magenta_fraction":round(mag/n,5),"transparent_fraction":round(trans/n,5),
                "alerts":problems,"ok":not problems}
    finally:
        bpy.data.images.remove(im)

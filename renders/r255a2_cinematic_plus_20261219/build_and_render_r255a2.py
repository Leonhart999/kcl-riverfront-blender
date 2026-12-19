"""R255a2: Restrained cinematic golden hour (dotR255a + gently lifted Tyndall shafts & warm cloud-edge lining).
Built cleanly from R253 source in Blender 4.3.2 so dotR255a remains untouched for comparison.
"""
from pathlib import Path
import math, sys, time
import bpy
from mathutils import Vector

ROOT = Path(r"D:\modeling\KCL_Riverfront_20261214")
SRC = ROOT / "versions/KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"
OUT = ROOT / "versions/KCL_Riverfront_dotR255a2_GoldenHourCinematicPlus.blend"
D = ROOT / "renders/r255a2_cinematic_plus_20261219"
D.mkdir(parents=True, exist_ok=True)

MODE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "final"
assert MODE in {"preview", "final"} and Path(bpy.data.filepath).resolve() == SRC.resolve()
assert bpy.app.version[:3] == (4, 3, 2)

s = bpy.data.scenes["R253 | Afternoon After Rain - God Rays"]
river, embank = (s.objects[n] for n in ("CAM_R253_River_85mm_GodRays", "CAM_R253_Embankment_50mm_GodRays"))
assert abs(river.data.lens - 85) < 0.001 and abs(embank.data.lens - 50) < 0.001
s.name = "R255a2 | Golden Hour After Rain - Cinematic Plus"
for w in bpy.context.window_manager.windows:
    w.scene = s
assert bpy.context.scene == s
s.camera = river


class Field:
    def __init__(self, tree):
        self.tree = tree

    def n(self, typ, label=None):
        node = self.tree.nodes.new(typ)
        if label:
            node.label = label
            node.name = label
        return node

    def wire(self, arg, dst):
        if isinstance(arg, bpy.types.NodeSocket):
            self.tree.links.new(arg, dst)
        else:
            dst.default_value = arg

    def math(self, op, a, b=None):
        n = self.n("ShaderNodeMath")
        n.operation = op
        self.wire(a, n.inputs[0])
        if b is not None:
            self.wire(b, n.inputs[1])
        return n.outputs[0]

    def vec(self, op, a, b):
        n = self.n("ShaderNodeVectorMath")
        n.operation = op
        self.wire(a, n.inputs[0])
        self.wire(b, n.inputs[1])
        return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def sep(self, p):
        n = self.n("ShaderNodeSeparateXYZ")
        self.wire(p, n.inputs[0])
        return tuple(n.outputs)

    def remap(self, value, a, b, c, d, label=None):
        n = self.n("ShaderNodeMapRange", label)
        n.interpolation_type = "SMOOTHERSTEP"
        n.clamp = True
        for sock, val in zip(n.inputs[:5], (value, a, b, c, d)):
            self.wire(val, sock)
        return n.outputs[0]

    def noise(self, p, scale, detail, roughness, distortion=0, label=None):
        n = self.n("ShaderNodeTexNoise", label)
        self.wire(p, n.inputs["Vector"])
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", roughness), ("Distortion", distortion)):
            n.inputs[k].default_value = v
        return n.outputs["Fac"]

    def color(self, f, a, b, label):
        n = self.n("ShaderNodeMixRGB", label)
        for sock, v in zip(n.inputs, (f, a, b)):
            self.wire(v, sock)
        return n.outputs[0]

    def add(self, a, b):
        return self.math("ADD", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def centered(self, x):
        return self.sub(x, 0.5)

    def layout(self):
        cache = {}

        def col(n):
            if n.name not in cache:
                cache[n.name] = 1 + max((col(i.links[0].from_node) for i in n.inputs if i.is_linked), default=-1)
            return cache[n.name]

        used = {}
        for n in self.tree.nodes:
            c = col(n)
            r = used.get(c, 0)
            n.location = (c * 215, -r * 230)
            used[c] = r + 1


# 1. World sky: preserve R255a cool rain-cleared vault & champagne horizon break
sky = s.world.copy()
sky.name = "R255a2 | cool upper vault, champagne at the western break"
s.world = sky
sky.use_nodes = True
sky.node_tree.nodes.clear()
f = Field(sky.node_tree)
tc = f.n("ShaderNodeTexCoord", "Direction at infinity").outputs["Generated"]
_, _, zz = f.sep(tc)
elev = math.radians(15.0)
az = math.radians(201.0)
sunward = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
sundot = f.vec("DOT_PRODUCT", tc, sunward)
grad = f.remap(zz, 0.01, 0.215, 0, 1, "Pearl horizon to clear upper sky")
vault = f.color(grad, (0.735, 0.757, 0.779, 1), (0.13, 0.245, 0.44, 1), "Rain-cleared blue vault")
glow = f.remap(sundot, 0.76, 0.99, 0, 0.86, "West-southwest aureole")
vault = f.color(glow, vault, (1.52, 1.16, 0.77, 1), "Aureole outside the cameras, visible to all rays")
wh = f.vec("MULTIPLY", tc, (3.8, 4.6, 21.0))
veil = f.remap(f.noise(wh, 1.8, 3, 0.56, 0.12), 0.43, 0.69, 0, 0.12)
vault = f.color(veil, vault, (0.77, 0.79, 0.82, 1), "Thin high veil")
bg = f.n("ShaderNodeBackground", "Atmospheric daylight")
f.wire(vault, bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.96
wo = f.n("ShaderNodeOutputWorld")
f.wire(bg.outputs[0], wo.inputs["Surface"])
f.layout()

# 2. Sun & Gobo: tiny sun lift (12.8 -> 13.6) + slightly crisper shaft separation in gobo
sun = s.objects["KCL | SW | broad cloud opening"]
sun.rotation_euler = (-sunward).to_track_quat("-Z", "Y").to_euler()
sun.data.color = (1.0, 0.732, 0.452)
sun.data.energy = 13.6
sun.data.angle = math.radians(0.62)
sun["R255a2 elevation deg"] = 15.0
sun["R255a2 azimuth from +X deg"] = 201.0

gobo = s.objects["R253_Cloud_Gobo"]
focus = Vector((-8.0, -53.0, 12.0))
gobo.location = focus + sunward * 490
gobo.rotation_euler = sunward.to_track_quat("Z", "Y").to_euler()
gobo.visible_camera = False
gobo.visible_glossy = False
gobo.visible_shadow = True
gobo.visible_diffuse = False
gobo.visible_transmission = False
gm = gobo.data.materials[0]
gm.node_tree.nodes.clear()
g = Field(gm.node_tree)
guv = g.n("ShaderNodeTexCoord", "Up-sun opening").outputs["Generated"]
gu = g.vec("MULTIPLY", guv, (2.8, 1.2, 1.0))
coarse = g.noise(gu, 1.7, 3.5, 0.61, 0.46, "Patchy WSW cloud shadow")
wave = g.n("ShaderNodeTexWave", "Split shafts through the break")
wave.wave_type = "BANDS"
wave.bands_direction = "X"
g.wire(gu, wave.inputs["Vector"])
wave.inputs["Scale"].default_value = 1.68
wave.inputs["Distortion"].default_value = 5.7
wave.inputs["Detail"].default_value = 3
wave.inputs["Detail Scale"].default_value = 1.7
# Gently deepen cloud-shadow contrast so oblique shafts read clearly without harsh stripes
shadow = g.remap(g.add(coarse, g.mul(g.centered(wave.outputs["Fac"]), 0.48)), 0.32, 0.66, 0.005, 0.78)
transparent = g.n("ShaderNodeBsdfTransparent")
opaque = g.n("ShaderNodeBsdfDiffuse")
opaque.inputs["Color"].default_value = (0.05, 0.055, 0.06, 1)
mix = g.n("ShaderNodeMixShader", "No black stage stripes")
g.wire(shadow, mix.inputs[0])
g.wire(transparent.outputs[0], mix.inputs[1])
g.wire(opaque.outputs[0], mix.inputs[2])
go = g.n("ShaderNodeOutputMaterial")
g.wire(mix.outputs[0], go.inputs["Surface"])
g.layout()

# 3. Tyndall volume box: lower Anisotropy (0.42) so ~95 deg side-scatter in 85mm river shot is actually visible,
# while keeping near air clean and lifting oblique sunlit mist pockets along the WSW rays
vol = s.objects["R253_Tyndall_Volume_Box"].data.materials[0]
scatter = next(n for n in vol.node_tree.nodes if n.type == "VOLUME_SCATTER")
scatter.inputs["Anisotropy"].default_value = 0.42
scatter.inputs["Color"].default_value = (1.0, 0.91, 0.78, 1.0)
ff = Field(vol.node_tree)
pos = ff.n("ShaderNodeNewGeometry", "World height in mist").outputs["Position"]
_, _, height = ff.sep(pos)
aerial = ff.remap(height, 4.0, 52.0, 0.00022, 0.00105)
hz = Vector((sunward.y, -sunward.x, 0)).normalized()
vz = hz.cross(sunward).normalized()


def lit_pocket(centre, width, depth, length):
    rp = ff.vec("SUBTRACT", pos, centre)
    h = ff.math("DIVIDE", ff.vec("DOT_PRODUCT", rp, hz), width)
    v = ff.math("DIVIDE", ff.vec("DOT_PRODUCT", rp, vz), depth)
    r2 = ff.add(ff.mul(h, h), ff.mul(v, v))
    along = ff.math("ABSOLUTE", ff.vec("DOT_PRODUCT", rp, sunward))
    return ff.mul(ff.remap(r2, 0.16, 1.45, 1, 0), ff.remap(along, length * 0.42, length, 1, 0))


# Legible yet restrained oblique Tyndall pockets slicing from upper-left across dome & riverfront
pocket = ff.add(
    ff.mul(lit_pocket((-32, -34, 40), 30, 10.5, 92), 0.0042),
    ff.mul(lit_pocket((-108, -45, 36), 24, 8.0, 86), 0.0032),
)
ff.wire(ff.add(ff.mul(aerial, 0.78), pocket), scatter.inputs["Density"])
ff.layout()

# 4. Layered 3D volumetric storm-clearing clouds: same restrained geometry/coverage, gently warmer sunlit rims
col = bpy.data.collections.new("R255a2 | layered clearing storm front")
s.collection.children.link(col)


def bank(camera, dist, shift, alt, dims, seed, far=False, kind="north"):
    q = camera.matrix_world.to_quaternion()
    forward = q @ Vector((0, 0, -1))
    forward.z = 0
    forward.normalize()
    right = Vector((forward.y, -forward.x, 0))
    loc = camera.matrix_world.translation + dist * forward + shift * right
    loc.z = alt
    width, depth, height = dims
    X, Y, Z = (v / 2 for v in dims)
    verts = [(-X, -Y, -Z), (X, -Y, -Z), (X, Y, -Z), (-X, Y, -Z), (-X, -Y, Z), (X, -Y, Z), (X, Y, Z), (-X, Y, Z)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    name = "R255a2 | " + kind + (" distant wisps" if far else " clearing stratocumulus shelf")
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler.z = math.atan2(right.y, right.x)
    ob.display_type = "WIRE"
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    ob.data.materials.append(mat)
    f = Field(mat.node_tree)
    uv = f.n("ShaderNodeTexCoord", "Bank coordinates").outputs["Generated"]
    x, y, z = f.sep(uv)
    fixed = f.vec("ADD", f.vec("MULTIPLY", uv, (width / 233, depth / 228, 0.49)), (seed * 1.91, seed * 0.81, 1.32))
    pore = f.vec("ADD", f.vec("MULTIPLY", uv, (width / 82, depth / 92, height / 65)), (seed * 0.55, seed * 1.43, 0.87))
    syn = f.noise(fixed, 1.0, 3.7, 0.59, 0.45, "Advected weather cells")
    relief = f.noise(pore, 1.17, 4.0, 0.56, 0.28, "Convective billows")
    crumbs = f.noise(pore, 3.95, 2.7, 0.59, 0.14, "Ragged fine-scale edge")
    heightmap = f.noise(f.vec("ADD", fixed, (2.8, 8.1, 1.0)), 1.18, 3, 0.54, 0.22, "Base altitude across the front")
    base = f.add(0.16 if not far else 0.24, f.add(f.mul(f.centered(heightmap), 0.72), f.mul(f.centered(relief), 0.27)))
    crown = f.add(0.77 if not far else 0.69, f.add(f.mul(f.centered(syn), 0.77), f.mul(f.centered(relief), 0.36)))
    rr = f.sub(z, base)
    ss = f.sub(crown, z)
    skin = f.mul(f.remap(rr, -0.028, 0.115, 0, 1), f.remap(ss, -0.041, 0.18, 0, 1))
    score = f.add(syn, f.add(f.mul(f.centered(relief), 0.61), f.mul(f.centered(crumbs), 0.30)))
    core = f.remap(
        score,
        (0.478 if not far else 0.50) if kind == "north" else (0.452 if not far else 0.464),
        (0.596 if not far else 0.627) if kind == "north" else (0.575 if not far else 0.591),
        0,
        1,
        "Cell cores with open interstices",
    )
    gp = f.n("ShaderNodeNewGeometry", "World coordinates in bank").outputs["Position"]
    rp = f.vec("SUBTRACT", gp, camera.matrix_world.translation)
    radial = f.vec("DOT_PRODUCT", rp, forward)
    across = f.math("DIVIDE", f.vec("DOT_PRODUCT", rp, right), radial)
    elevs = f.math("DIVIDE", f.sep(rp)[2], radial)
    scallop_noise = f.noise(f.vec("MULTIPLY", rp, (0.010, 0.009, 0.014)), 1.0, 3.3, 0.6, 0.33, "Wind-toothed margins")
    gx = 0.051 if kind == "north" else 0.092
    wav = f.mul(f.centered(scallop_noise), 0.036 if kind == "north" else 0.059)
    edge = f.add(gx, f.add(f.mul(f.sub(elevs, 0.125), 0.80), wav))
    half = 0.063 if kind == "north" else 0.047
    fissure = f.remap(f.math("ABSOLUTE", f.sub(across, edge)), half, half * 1.57, 0, 1, "Aligned break through the physical storm front")
    margin = f.mul(f.remap(x, 0, 0.105, 0, 1), f.remap(x, 0.89, 1, 1, 0))
    ends = f.mul(f.remap(y, 0, 0.18, 0, 1), f.remap(y, 0.78, 1, 1, 0))
    caps = f.mul(f.remap(z, 0, 0.08, 0, 1), f.remap(z, 0.88, 1, 1, 0))
    density = f.mul(
        f.mul(f.mul(f.mul(core, skin), fissure), f.mul(margin, f.mul(ends, caps))),
        (0.034 if not far else 0.0095) if kind == "north" else (0.033 if not far else 0.014),
    )
    color = f.color(f.remap(z, 0.26, 0.79, 0, 1), (0.285, 0.405, 0.59, 1), (0.992, 0.979, 0.925, 1), "Cool wet underside / neutral droplets above")
    delta = (sunward.dot(right) * 55 / 233, sunward.dot(forward) * 55 / 228, sunward.z * 55 / height * 0.49)
    ahead = f.noise(f.vec("ADD", fixed, delta), 1.0, 3.7, 0.59, 0.45)
    flank = f.remap(f.sub(syn, ahead), 0.008, 0.14, 0, 1)
    skim = f.mul(flank, f.remap(score, 0.53, 0.68, 1, 0))
    lee = f.mul(f.remap(f.sub(ahead, syn), 0.012, 0.14, 0, 0.36), f.remap(z, 0.24, 0.77, 1, 0.12))
    color = f.color(lee, color, (0.29, 0.42, 0.59, 1), "Cool self-shadow in recessed folds")
    color = f.color(skim, color, (1.0, 0.90, 0.70, 1), "Pale warm gold on exposed up-sun scallops")
    pv = f.n("ShaderNodeVolumePrincipled", "Suspended water droplets")
    f.wire(density, pv.inputs["Density"])
    f.wire(color, pv.inputs["Color"])
    pv.inputs["Anisotropy"].default_value = 0.56 if not far else 0.50
    shoulder = f.remap(score, 0.507, 0.65, 1, 0)
    lit = f.mul(flank, shoulder)
    signed = f.mul(f.sub(across, edge), -1.0 if sunward.dot(right) > 0 else 1.0)
    band = f.mul(f.remap(signed, half * 1.02, half * 1.24, 0, 1), f.remap(signed, half * 1.25, half * 1.82, 1, 0))
    mottling = f.mul(f.remap(crumbs, 0.45, 0.62, 0.018, 0.95), f.remap(relief, 0.45, 0.58, 0.15, 1))
    crown_edge = f.mul(flank, f.remap(ss, 0.016, 0.185, 1, 0))
    # Clearly readable yet restrained champagne-gold cloud-edge lining (texture-mottled, zero hard stripe)
    recovered = f.add(f.mul(lit, 2.35), f.add(f.mul(f.mul(band, mottling), 2.15), f.mul(crown_edge, 0.95)))
    pv.inputs["Emission Color"].default_value = (1.0, 0.70, 0.34, 1.0)
    f.wire(f.mul(density, recovered), pv.inputs["Emission Strength"])
    target = f.n("ShaderNodeOutputMaterial")
    f.wire(pv.outputs["Volume"], target.inputs["Volume"])
    f.layout()
    return ob


bank(river, 1320, -20, 158, (1260, 485, 224), 2.7)
bank(river, 1940, -16, 212, (1840, 494, 205), 8.3, True)
bank(embank, 1305, 0, 231, (1840, 535, 378), 6.6, kind="west")
bank(embank, 1940, 0, 394, (2680, 480, 392), 10.8, True, kind="west")

# 5. Water & wet paving reflectance + subtle glare (kept faithful to R255a)
water = bpy.data.materials["KCL | Thames | tidal silt and chop"]
assert water.use_nodes and any(n.type == "OUTPUT_MATERIAL" for n in water.node_tree.nodes)
for key, far_value in (("Wet | Normal response 2", 0.302), ("Wet | Normal response 3", 0.072)):
    water.node_tree.nodes[key].inputs["To Max"].default_value = far_value
wg = water.node_tree.nodes["Wet | Wind gloss"]
wg.inputs["To Min"].default_value = 0.053
wg.inputs["To Max"].default_value = 0.149

river_air = bpy.data.materials["After rain • altitude graded aerial diffusion"].node_tree
haze = next(n for n in river_air.nodes if n.type == "MAP_RANGE" and abs(n.inputs["To Min"].default_value - 0.00058) < 0.00001)
haze.inputs["To Min"].default_value = 0.00034

glare = next(n for n in s.node_tree.nodes if n.type == "GLARE")
glare.glare_type = "FOG_GLOW"
glare.threshold = 1.55
glare.mix = -0.88
glare.size = 7

# 6. Cycles GPU OptiX setup
prefs = bpy.context.preferences.addons["cycles"].preferences
chosen = []
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
    except TypeError:
        continue
    prefs.refresh_devices()
    chosen = [d for d in prefs.devices if d.type == backend]
    if chosen:
        break
if not chosen:
    raise RuntimeError("No Cycles OptiX/CUDA GPU; refusing CPU fallback")
for d in prefs.devices:
    d.use = d in chosen
print("R255A2_GPU", backend, [(d.name, d.type, d.use) for d in prefs.devices], flush=True)

s.render.engine = "CYCLES"
s.cycles.device = "GPU"
s.cycles.samples = 64
s.cycles.use_denoising = True
s.cycles.use_adaptive_sampling = False
s.cycles.time_limit = 0
s.cycles.volume_bounces = 2
s.cycles.volume_step_rate = 0.93
s.cycles.volume_max_steps = 384
s.cycles.max_bounces = max(7, s.cycles.max_bounces)
s.cycles.seed = 255
s.render.resolution_x = 1600
s.render.resolution_y = 900
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.color_depth = "8"
s.render.film_transparent = False
s.render.use_compositing = True
s.render.use_border = False
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = 0.16

names = ("01_River_85mm_GoldenCinematicPlus.png", "02_Embankment_50mm_GoldenCinematicPlus.png")
s.camera = river
s.render.filepath = str(D / names[0])
bpy.context.preferences.filepaths.save_version = 0

if MODE == "final":
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), check_existing=False, relative_remap=True)
    assert Path(bpy.data.filepath).resolve() == OUT.resolve() and OUT.stat().st_size > 0
    print("R255A2_SAVED", OUT, OUT.stat().st_size, flush=True)
else:
    s.cycles.samples = 12
    s.render.resolution_percentage = 38
    names = ("proof_river.png", "proof_embankment.png")

for cam, name in zip((river, embank), names):
    s.camera = cam
    s.render.filepath = str(D / name)
    t = time.monotonic()
    bpy.ops.render.render(write_still=True, scene=s.name)
    assert (D / name).is_file() and (D / name).stat().st_size > 0
    print("R255A2_RENDERED", name, round(time.monotonic() - t, 2), flush=True)

print("R255A2_PASS", MODE, flush=True)

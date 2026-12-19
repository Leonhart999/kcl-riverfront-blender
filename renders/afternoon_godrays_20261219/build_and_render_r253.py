import os
import math
import bpy
from mathutils import Vector

OUT_DIR = r"D:\modeling\KCL_Riverfront_20261214\renders\afternoon_godrays_20261219"
OUT_BLEND = r"D:\modeling\KCL_Riverfront_20261214\versions\KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"
os.makedirs(OUT_DIR, exist_ok=True)

sc = bpy.data.scenes["R252 | Two winter London planes at the unchanged river walk"]
setattr(sc, "name", "R253 | Afternoon After Rain - God Rays")

wm = bpy.context.window_manager
for win in wm.windows:
    win.scene = sc

# 1. Deeper, cooler rainy-sky ambient fill so shadows are crisp and rich (not washed out)
w = getattr(sc, "world")
if w and w.use_nodes:
    bg = w.node_tree.nodes.get("Soft ambient fill")
    if bg:
        bg.inputs["Strength"].default_value = 0.28

# 2. Strong late-afternoon golden sun breaking through dark rainclouds (~24 deg elevation)
sun_obj = sc.objects.get("KCL | SW | broad cloud opening")
if sun_obj is None:
    sun_data = getattr(bpy.data.lights, "new")("R253_Afternoon_Sun", type="SUN")
    sun_obj = getattr(bpy.data.objects, "new")("R253_Afternoon_Sun", sun_data)
    sc.collection.objects.link(sun_obj)

sun_obj.data.type = "SUN"
sun_obj.data.energy = 15.0
sun_obj.data.color = (1.0, 0.76, 0.48)
sun_obj.data.angle = math.radians(0.8)
# Sun from West-Southwest at 24 deg elevation: crisp diagonal rays upper-left to lower-right
sun_obj.rotation_euler = (math.radians(66.0), 0.0, math.radians(-70.0))

col_name = "R253 • Afternoon God Rays"
r253_col = bpy.data.collections.get(col_name)
if r253_col is None:
    r253_col = getattr(bpy.data.collections, "new")(col_name)
    sc.collection.children.link(r253_col)

# 3. High-contrast broken-cloud Gobo with distinct narrow openings to carve unmistakable Tyndall shafts
sun_dir_to_sky = -(sun_obj.matrix_world.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
gobo_center = Vector((-10.0, -40.0, 22.0)) + sun_dir_to_sky * 300.0

bpy.ops.mesh.primitive_plane_add(size=1.0, location=gobo_center)
gobo = bpy.context.active_object
setattr(gobo, "name", "R253_Cloud_Gobo")
gobo.scale = (560.0, 340.0, 1.0)
gobo.rotation_euler = sun_dir_to_sky.to_track_quat("Z", "Y").to_euler()
for c in list(gobo.users_collection):
    c.objects.unlink(gobo)
r253_col.objects.link(gobo)

gobo.visible_camera = False
gobo.visible_diffuse = False
gobo.visible_glossy = False
gobo.visible_transmission = False
gobo.visible_volume_scatter = False
gobo.visible_shadow = True

gobo_mat = getattr(bpy.data.materials, "new")("R253_CloudGobo_Mat")
gobo_mat.use_nodes = True
gnt = gobo_mat.node_tree
gnt.nodes.clear()
gnew = getattr(gnt.nodes, "new")
glink = getattr(gnt.links, "new")

tex_coord = gnew("ShaderNodeTexCoord")
mapping = gnew("ShaderNodeMapping")
# Elongated slits across the gobo plane produce bold, distinct diagonal shafts
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)

wave = gnew("ShaderNodeTexWave")
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 4.2
wave.inputs["Distortion"].default_value = 2.8
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Phase Offset"].default_value = 0.8

ramp = gnew("ShaderNodeValToRGB")
# ~30% open sunlit slits (0=transparent), ~70% dark cloud shadow (1=opaque blocker)
ramp.color_ramp.elements[0].position = 0.28
ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp.color_ramp.elements[1].position = 0.42
ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

transp = gnew("ShaderNodeBsdfTransparent")
blocker = gnew("ShaderNodeBsdfDiffuse")
blocker.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)

mix_sh = gnew("ShaderNodeMixShader")
out_mat = gnew("ShaderNodeOutputMaterial")

glink(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
glink(mapping.outputs["Vector"], wave.inputs["Vector"])
glink(wave.outputs["Fac"], ramp.inputs["Fac"])
glink(ramp.outputs["Color"], mix_sh.inputs["Fac"])
glink(transp.outputs["BSDF"], mix_sh.inputs[1])
glink(blocker.outputs["BSDF"], mix_sh.inputs[2])
glink(mix_sh.outputs["Shader"], out_mat.inputs["Surface"])

gobo.data.materials.append(gobo_mat)

# 4. Crisp, low-density Volumetric Box (clean un-hazed shadows, glowing golden shafts)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-15.0, -45.0, 62.0))
vol_box = bpy.context.active_object
setattr(vol_box, "name", "R253_Tyndall_Volume_Box")
vol_box.scale = (460.0, 340.0, 145.0)
vol_box.display_type = "WIRE"
for c in list(vol_box.users_collection):
    c.objects.unlink(vol_box)
r253_col.objects.link(vol_box)

vol_mat = getattr(bpy.data.materials, "new")("R253_TyndallVolume_Mat")
vol_mat.use_nodes = True
vnt = vol_mat.node_tree
vnt.nodes.clear()
vnew = getattr(vnt.nodes, "new")
vlink = getattr(vnt.links, "new")

vol_scatter = vnew("ShaderNodeVolumeScatter")
vol_scatter.inputs["Color"].default_value = (1.0, 0.90, 0.74, 1.0)
vol_scatter.inputs["Density"].default_value = 0.0014
vol_scatter.inputs["Anisotropy"].default_value = 0.78

vol_out = vnew("ShaderNodeOutputMaterial")
vlink(vol_scatter.outputs["Volume"], vol_out.inputs["Volume"])
vol_box.data.materials.append(vol_mat)

# 5. Subtle Compositor Fog Glow + clean contrast
sc.use_nodes = True
cnt = sc.node_tree
cnt.nodes.clear()
cnew = getattr(cnt.nodes, "new")
clink = getattr(cnt.links, "new")

rl = cnew("CompositorNodeRLayers")
rl.location = (-300, 0)

glare = cnew("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.quality = "HIGH"
glare.threshold = 1.5
glare.size = 7
glare.mix = -0.80
glare.location = (0, 0)

comp = cnew("CompositorNodeComposite")
comp.location = (300, 0)

clink(rl.outputs["Image"], glare.inputs["Image"])
clink(glare.outputs["Image"], comp.inputs["Image"])

# 6. Dedicated R253 hero cameras
def make_aimed_camera(name: str, loc, target, lens: float):
    cam_data = getattr(bpy.data.cameras, "new")(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 5000.0
    cam_obj = getattr(bpy.data.objects, "new")(name, cam_data)
    r253_col.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    vec = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = vec.to_track_quat("-Z", "Y").to_euler()
    return cam_obj

cam05 = sc.objects["CAM_05_River"]
cam_river = make_aimed_camera(
    "CAM_R253_River_85mm_GodRays",
    loc=cam05.location,
    target=(-20.0, 0.0, 22.0),
    lens=85.0,
)

cam_embank = make_aimed_camera(
    "CAM_R253_Embankment_50mm_GodRays",
    loc=(75.0, -72.0, 7.5),
    target=(-45.0, -5.0, 22.0),
    lens=50.0,
)

setattr(sc, "camera", cam_river)
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 64
sc.cycles.use_denoising = True
sc.cycles.volume_bounces = 0
sc.cycles.volume_step_rate = 1.2
sc.cycles.volume_max_steps = 256
sc.render.resolution_x = 1600
sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"

save_fn = getattr(bpy.ops.wm, "save_as_mainfile")
save_fn(filepath=OUT_BLEND)
print("SAVED_BLEND:", OUT_BLEND)

setattr(sc, "camera", cam_river)
p1 = os.path.join(OUT_DIR, "01_River_85mm_AfternoonGodRays_v2.png")
sc.render.filepath = p1
bpy.ops.render.render(write_still=True)
print("RENDERED:", p1)

setattr(sc, "camera", cam_embank)
p2 = os.path.join(OUT_DIR, "02_Embankment_50mm_AfternoonGodRays_v2.png")
sc.render.filepath = p2
bpy.ops.render.render(write_still=True)
print("RENDERED:", p2)

print("ALL_DONE")
import os
import math
import bpy
from mathutils import Vector

OUT_BLEND = r"D:\modeling\KCL_Riverfront_20261214\versions\KCL_Riverfront_dotR254_AfternoonVolumetricClouds.blend"
OUT_DIR = r"D:\modeling\KCL_Riverfront_20261214\renders\afternoon_clouds_20261219"
os.makedirs(OUT_DIR, exist_ok=True)

sc = bpy.data.scenes["R253 | Afternoon After Rain - God Rays"]
setattr(sc, "name", "R254 | Afternoon After Rain - Volumetric Clouds & God Rays")

wm = bpy.context.window_manager
for win in wm.windows:
    win.scene = sc

col_name = "R254 • Volumetric Clouds"
cloud_col = bpy.data.collections.get(col_name)
if cloud_col is None:
    cloud_col = getattr(bpy.data.collections, "new")(col_name)
    sc.collection.children.link(cloud_col)

# 1. Keep foreground Tyndall box ultra-clean so buildings stay razor-sharp
vol_mat = bpy.data.materials.get("R253_TyndallVolume_Mat")
if vol_mat and vol_mat.use_nodes:
    for n in vol_mat.node_tree.nodes:
        if n.type == "VOLUME_SCATTER":
            n.inputs["Density"].default_value = 0.00065
            n.inputs["Anisotropy"].default_value = 0.80

# 2. Clean post-rain afternoon blue-to-silver sky behind the 3D volumetric clouds
w = getattr(sc, "world")
if w and w.use_nodes:
    wnt = w.node_tree
    wnew = getattr(wnt.nodes, "new")
    wlink = getattr(wnt.links, "new")
    bg = wnt.nodes.get("Soft ambient fill")
    if bg:
        bg.inputs["Strength"].default_value = 0.42
        tc = wnew("ShaderNodeTexCoord")
        sep = wnew("ShaderNodeSeparateXYZ")
        mr = wnew("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.01
        mr.inputs["From Max"].default_value = 0.25
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 1.0
        mr.clamp = True

        sky_grad = wnew("ShaderNodeMix")
        sky_grad.data_type = "RGBA"
        sky_grad.inputs["A"].default_value = (0.64, 0.62, 0.60, 1.0)
        sky_grad.inputs["B"].default_value = (0.12, 0.22, 0.40, 1.0)

        wlink(tc.outputs["Generated"], sep.inputs["Vector"])
        wlink(sep.outputs["Z"], mr.inputs["Value"])
        wlink(mr.outputs["Result"], sky_grad.inputs["Factor"])
        wlink(sky_grad.outputs["Result"], bg.inputs["Color"])

# 3. Photorealistic Wispy & Billowing Stratocumulus Shader
# Uses domain-warped coordinates + multi-octave FBM erosion so ZERO oval/pillow silhouette remains
cloud_mat = getattr(bpy.data.materials, "new")("R254_CumulusCloud_Mat")
cloud_mat.use_nodes = True
cnt = cloud_mat.node_tree
cnt.nodes.clear()
cnew = getattr(cnt.nodes, "new")
clink = getattr(cnt.links, "new")

tc = cnew("ShaderNodeTexCoord")
obj_info = cnew("ShaderNodeObjectInfo")

# Unique per-cloud offset in 3D space
rand_off = cnew("ShaderNodeVectorMath")
rand_off.operation = "SCALE"
rand_off.inputs["Scale"].default_value = 0.013
clink(obj_info.outputs["Location"], rand_off.inputs[0])

world_p = cnew("ShaderNodeVectorMath")
world_p.operation = "ADD"
clink(tc.outputs["Object"], world_p.inputs[0])
clink(rand_off.outputs["Vector"], world_p.inputs[1])

# Domain warp: strongly distort object coordinates with 3D turbulent noise BEFORE radial falloff
warp_noise = cnew("ShaderNodeTexNoise")
warp_noise.inputs["Scale"].default_value = 1.9
warp_noise.inputs["Detail"].default_value = 6.0
warp_noise.inputs["Roughness"].default_value = 0.65
clink(world_p.outputs["Vector"], warp_noise.inputs["Vector"])

# Center noise color around (0,0,0) -> (Color - 0.5) * 0.72
warp_center = cnew("ShaderNodeVectorMath")
warp_center.operation = "SUBTRACT"
warp_center.inputs[1].default_value = (0.5, 0.5, 0.5)
clink(warp_noise.outputs["Color"], warp_center.inputs[0])

warp_amp = cnew("ShaderNodeVectorMath")
warp_amp.operation = "SCALE"
warp_amp.inputs["Scale"].default_value = 0.78
clink(warp_center.outputs["Vector"], warp_amp.inputs[0])

warped_pos = cnew("ShaderNodeVectorMath")
warped_pos.operation = "ADD"
clink(tc.outputs["Object"], warped_pos.inputs[0])
clink(warp_amp.outputs["Vector"], warped_pos.inputs[1])

# Soft containment inside unit sphere (keeps cloud within mesh bounds cleanly without clipping)
vlen_raw = cnew("ShaderNodeVectorMath")
vlen_raw.operation = "LENGTH"
clink(tc.outputs["Object"], vlen_raw.inputs[0])

contain = cnew("ShaderNodeMapRange")
contain.inputs["From Min"].default_value = 0.65
contain.inputs["From Max"].default_value = 0.98
contain.inputs["To Min"].default_value = 1.0
contain.inputs["To Max"].default_value = 0.0
contain.clamp = True
clink(vlen_raw.outputs["Value"], contain.inputs["Value"])

# Warped radial falloff breaks up the oval into organic cloud lobes
vlen_warp = cnew("ShaderNodeVectorMath")
vlen_warp.operation = "LENGTH"
clink(warped_pos.outputs["Vector"], vlen_warp.inputs[0])

rad_warp = cnew("ShaderNodeMapRange")
rad_warp.inputs["From Min"].default_value = 0.10
rad_warp.inputs["From Max"].default_value = 0.85
rad_warp.inputs["To Min"].default_value = 1.0
rad_warp.inputs["To Max"].default_value = 0.0
rad_warp.clamp = True
clink(vlen_warp.outputs["Value"], rad_warp.inputs["Value"])

# Natural flat-ish rainy cloud base
sep_w = cnew("ShaderNodeSeparateXYZ")
clink(warped_pos.outputs["Vector"], sep_w.inputs["Vector"])
base_cut = cnew("ShaderNodeMapRange")
base_cut.inputs["From Min"].default_value = -0.52
base_cut.inputs["From Max"].default_value = -0.05
base_cut.inputs["To Min"].default_value = 0.0
base_cut.inputs["To Max"].default_value = 1.0
base_cut.clamp = True
clink(sep_w.outputs["Z"], base_cut.inputs["Value"])

shape1 = cnew("ShaderNodeMath")
shape1.operation = "MULTIPLY"
clink(rad_warp.outputs["Result"], shape1.inputs[0])
clink(base_cut.outputs["Result"], shape1.inputs[1])

shape2 = cnew("ShaderNodeMath")
shape2.operation = "MULTIPLY"
clink(shape1.outputs["Value"], shape2.inputs[0])
clink(contain.outputs["Result"], shape2.inputs[1])

# High-detail multi-octave billowing & wispy erosion
n_med = cnew("ShaderNodeTexNoise")
n_med.inputs["Scale"].default_value = 3.8
n_med.inputs["Detail"].default_value = 10.0
n_med.inputs["Roughness"].default_value = 0.72
n_med.inputs["Distortion"].default_value = 0.45
clink(world_p.outputs["Vector"], n_med.inputs["Vector"])

n_fine = cnew("ShaderNodeTexNoise")
n_fine.inputs["Scale"].default_value = 12.0
n_fine.inputs["Detail"].default_value = 8.0
n_fine.inputs["Roughness"].default_value = 0.75
clink(world_p.outputs["Vector"], n_fine.inputs["Vector"])

n_blend = cnew("ShaderNodeMix")
n_blend.data_type = "FLOAT"
n_blend.inputs["Factor"].default_value = 0.38
clink(n_med.outputs["Fac"], n_blend.inputs["A"])
clink(n_fine.outputs["Fac"], n_blend.inputs["B"])

erode_amp = cnew("ShaderNodeMath")
erode_amp.operation = "MULTIPLY"
erode_amp.inputs[1].default_value = 1.05
clink(n_blend.outputs["Result"], erode_amp.inputs[0])

carve = cnew("ShaderNodeMath")
carve.operation = "SUBTRACT"
clink(shape2.outputs["Value"], carve.inputs[0])
clink(erode_amp.outputs["Value"], carve.inputs[1])

# Softer, wispy density ramp (max 0.055 gives delicate feathery edges & realistic internal light scattering)
dens_map = cnew("ShaderNodeMapRange")
dens_map.inputs["From Min"].default_value = 0.01
dens_map.inputs["From Max"].default_value = 0.36
dens_map.inputs["To Min"].default_value = 0.0
dens_map.inputs["To Max"].default_value = 0.055
dens_map.clamp = True
clink(carve.outputs["Value"], dens_map.inputs["Value"])

pvol = cnew("ShaderNodeVolumePrincipled")
pvol.inputs["Color"].default_value = (0.95, 0.94, 0.92, 1.0)
pvol.inputs["Anisotropy"].default_value = 0.62
clink(dens_map.outputs["Result"], pvol.inputs["Density"])

out_mat = cnew("ShaderNodeOutputMaterial")
clink(pvol.outputs["Volume"], out_mat.inputs["Volume"])

# 4. Wide, layered, naturally broken London post-rain stratocumulus banks (higher & wider, never pill-like)
cloud_specs = [
    # Hero distant North sky deck (fills upper sky behind Somerset House & King's Building)
    ("R254_Cloud_N_01", (-560.0, 1400.0, 265.0), (340.0, 220.0, 125.0), 8.0),
    ("R254_Cloud_N_02", (-240.0, 1520.0, 290.0), (380.0, 240.0, 135.0), -11.0),
    ("R254_Cloud_N_03", (110.0, 1460.0, 270.0), (350.0, 220.0, 120.0), 15.0),
    ("R254_Cloud_N_04", (-390.0, 1180.0, 225.0), (260.0, 175.0, 95.0), -6.0),
    ("R254_Cloud_N_05", (-70.0, 1220.0, 215.0), (270.0, 180.0, 90.0), 12.0),
    ("R254_Cloud_N_06", (-680.0, 1750.0, 340.0), (420.0, 260.0, 150.0), 19.0),
    ("R254_Cloud_N_07", (-140.0, 1850.0, 360.0), (440.0, 270.0, 155.0), -14.0),
    ("R254_Cloud_N_08", (260.0, 1700.0, 325.0), (390.0, 240.0, 140.0), 7.0),
    # West-Northwest broken storm-clearing clouds (for 50mm Embankment view)
    ("R254_Cloud_WNW_01", (-1020.0, 620.0, 245.0), (330.0, 230.0, 120.0), 28.0),
    ("R254_Cloud_WNW_02", (-1280.0, 860.0, 315.0), (400.0, 260.0, 145.0), 20.0),
    ("R254_Cloud_WNW_03", (-820.0, 480.0, 210.0), (260.0, 185.0, 95.0), 36.0),
    ("R254_Cloud_WNW_04", (-1180.0, 420.0, 275.0), (340.0, 225.0, 125.0), 14.0),
    ("R254_Cloud_WNW_05", (-900.0, 960.0, 330.0), (380.0, 250.0, 140.0), 11.0),
    ("R254_Cloud_WNW_06", (-1420.0, 680.0, 355.0), (420.0, 270.0, 150.0), 24.0),
]

for cname, loc, scl, rz in cloud_specs:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=loc)
    obj = bpy.context.active_object
    setattr(obj, "name", cname)
    obj.scale = scl
    obj.rotation_euler = (0.0, 0.0, math.radians(rz))
    obj.display_type = "WIRE"
    obj.data.materials.append(cloud_mat)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    cloud_col.objects.link(obj)

# 5. Cycles volume settings
sc.cycles.volume_bounces = 2
sc.cycles.volume_step_rate = 1.2
sc.cycles.volume_max_steps = 256
sc.cycles.samples = 64
sc.cycles.use_denoising = True

# 6. Save R254 blend
save_fn = getattr(bpy.ops.wm, "save_as_mainfile")
save_fn(filepath=OUT_BLEND)
print("SAVED_BLEND:", OUT_BLEND)

# 7. Render both stills
cam_river = sc.objects["CAM_R253_River_85mm_GodRays"]
cam_embank = sc.objects["CAM_R253_Embankment_50mm_GodRays"]

setattr(sc, "camera", cam_river)
p1 = os.path.join(OUT_DIR, "01_River_85mm_VolumetricClouds_v3.png")
sc.render.filepath = p1
bpy.ops.render.render(write_still=True)
print("RENDERED:", p1)

setattr(sc, "camera", cam_embank)
p2 = os.path.join(OUT_DIR, "02_Embankment_50mm_VolumetricClouds_v3.png")
sc.render.filepath = p2
bpy.ops.render.render(write_still=True)
print("RENDERED:", p2)

print("ALL_DONE")
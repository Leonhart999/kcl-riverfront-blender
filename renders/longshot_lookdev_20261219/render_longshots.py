import os
import math
import bpy
from mathutils import Vector

OUT_DIR = r"D:\modeling\KCL_Riverfront_20261214\renders\longshot_lookdev_20261219"
os.makedirs(OUT_DIR, exist_ok=True)

sc = bpy.data.scenes["R252 | Two winter London planes at the unchanged river walk"]
bpy.context.window.scene = sc

# Render settings: crisp 1600x900 Cycles GPU with denoising
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.resolution_x = 1600
sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"

# Enable mist pass on active view layer
vl = sc.view_layers[0]
vl.use_pass_mist = True
sc.world.mist_settings.use_mist = True
sc.world.mist_settings.start = 95.0
sc.world.mist_settings.depth = 700.0
sc.world.mist_settings.falloff = "QUADRATIC"


def set_mist_compositor(enabled: bool, mist_strength: float = 0.42):
    sc.use_nodes = enabled
    if not enabled:
        return
    nt = sc.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-400, 0)

    # Scale mist factor for subtle, natural rainy haze
    mul = nt.nodes.new("CompositorNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = mist_strength
    mul.location = (-120, -160)

    clamp = nt.nodes.new("CompositorNodeMath")
    clamp.operation = "MINIMUM"
    clamp.inputs[1].default_value = 0.72
    clamp.location = (60, -160)

    mix = nt.nodes.new("CompositorNodeMixRGB")
    mix.blend_type = "MIX"
    # Cool overcast London rainy-air color (linear)
    mix.inputs[2].default_value = (0.34, 0.37, 0.41, 1.0)
    mix.location = (260, 0)

    comp = nt.nodes.new("CompositorNodeComposite")
    comp.location = (500, 0)

    nt.links.new(rl.outputs["Mist"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], clamp.inputs[0])
    nt.links.new(clamp.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(rl.outputs["Image"], mix.inputs[1])
    nt.links.new(mix.outputs["Image"], comp.inputs["Image"])


def make_aimed_camera(name: str, loc, target, lens: float, fstop: float = 5.6):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 5000.0
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new(name, cam_data)
    sc.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def render_still(cam_obj, filename: str, use_mist: bool, mist_strength: float = 0.42):
    sc.camera = cam_obj
    set_mist_compositor(use_mist, mist_strength)
    out_path = os.path.join(OUT_DIR, filename)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", out_path)


# 1. Baseline: existing CAM_05_River (66mm) without mist
cam05 = sc.objects["CAM_05_River"]
render_still(cam05, "01_CAM05_River_66mm_Raw.png", use_mist=False)

# 2. Tighter telephoto 85mm from CAM_05_River position + subtle rainy mist
cam05_tele = make_aimed_camera(
    "TMP_River_85mm",
    loc=cam05.location,
    target=(-20.0, 0.0, 18.0),
    lens=85.0,
)
render_still(cam05_tele, "02_CAM05_River_85mm_RainMist.png", use_mist=True, mist_strength=0.45)

# 3. Waterloo Bridge telephoto return (55mm from CAM_08_BridgeReturn position) + rainy mist
cam08 = sc.objects["CAM_08_BridgeReturn"]
cam08_tele = make_aimed_camera(
    "TMP_BridgeReturn_55mm",
    loc=cam08.location,
    target=(5.0, -5.0, 17.0),
    lens=55.0,
)
render_still(cam08_tele, "03_BridgeReturn_55mm_RainMist.png", use_mist=True, mist_strength=0.42)

# 4. South Bank low telephoto panorama (85mm) compressing river reflection + Somerset House + KCL + St Paul's
cam_sb = make_aimed_camera(
    "TMP_SouthBank_85mm",
    loc=(-55.0, -330.0, 7.5),
    target=(10.0, -15.0, 19.0),
    lens=85.0,
)
render_still(cam_sb, "04_SouthBank_85mm_RainMist.png", use_mist=True, mist_strength=0.48)

print("ALL_DONE")
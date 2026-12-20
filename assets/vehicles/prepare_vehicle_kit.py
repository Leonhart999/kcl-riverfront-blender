"""
Prepare normalized, London-styled photorealistic vehicle meshes from downloaded
BlenderKit assets and pack them into assets/vehicles/london_vehicles_kit.blend.

Each output mesh:
- Faces +X (matching upgrades/city_life_and_fixes.py corridor yaw convention)
- Centered in X/Y with tire contact plane at Z = 0.0
- Modifiers evaluated cleanly (Subsurf capped to level 1 for fast Cycles BVH)
- London-authentic materials (TfL crimson red double-decker bus, glossy dark cars)
"""

import math
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_KIT = os.path.join(BASE_DIR, "london_vehicles_kit.blend")
PROOF_PNG = os.path.join(os.path.dirname(BASE_DIR), "previews", "vehicle_kit_proof.png")


def _worker_export_single():
    import bpy
    import bmesh
    from mathutils import Matrix, Vector

    src_blend = sys.argv[-4]
    out_blend = sys.argv[-3]
    mesh_name = sys.argv[-2]
    mode = sys.argv[-1]

    bpy.ops.wm.open_mainfile(filepath=src_blend)

    # Cap subdivision levels to 1 for crisp silhouettes without excessive poly bloat
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for mod in obj.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = min(mod.levels, 1)
                mod.render_levels = min(mod.render_levels, 1)

    # Customize materials per vehicle before baking
    def _set_car_paint(mat, rgb, metallic=0.18, rough=0.15, coat=1.0, coat_rough=0.04):
        if mat is None:
            return
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = coat_rough
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _set_glass(mat, rgb=(0.03, 0.035, 0.042), rough=0.05, emit_rgb=None, emit_str=0.0):
        if mat is None:
            return
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.85
            bsdf.inputs["Coat Roughness"].default_value = 0.02
        if emit_rgb and emit_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_str
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if mode == "bus":
        # London TfL crimson red glossy bus body ('color freshnel paint' only)
        _set_car_paint(bpy.data.materials.get("color freshnel paint"), (0.36, 0.012, 0.012), metallic=0.16, rough=0.14, coat=1.0)
        # Side upper & lower deck window bands ('color freshnel paint.001') -> dark glossy tinted bus glazing
        _set_glass(
            bpy.data.materials.get("color freshnel paint.001"),
            rgb=(0.014, 0.017, 0.022),
            rough=0.04,
            emit_rgb=(1.0, 0.68, 0.30),
            emit_str=0.06,
        )
        # Front upper & lower windshields ('clear_glass.001') -> dark glossy tinted windshield
        _set_glass(
            bpy.data.materials.get("clear_glass.001"),
            rgb=(0.014, 0.017, 0.022),
            rough=0.04,
            emit_rgb=(1.0, 0.68, 0.30),
            emit_str=0.04,
        )
        # Front headlight lens warm glow
        _set_glass(
            bpy.data.materials.get("clear_glass.002"),
            rgb=(0.95, 0.90, 0.78),
            rough=0.08,
            emit_rgb=(1.0, 0.88, 0.68),
            emit_str=14.0,
        )
    elif mode == "etron":
        # Glossy obsidian black executive sedan
        _set_car_paint(bpy.data.materials.get("Car paint"), (0.010, 0.011, 0.014), metallic=0.25, rough=0.14, coat=1.0)
        _set_car_paint(bpy.data.materials.get("Material.002"), (0.008, 0.009, 0.012), metallic=0.22, rough=0.14, coat=1.0)
    elif mode == "rsq3":
        # Default to sleek London dark graphite (instances can override this slot)
        _set_car_paint(bpy.data.materials.get("carPaint_color"), (0.035, 0.038, 0.044), metallic=0.35, rough=0.15, coat=1.0)
        # Keep headlights/taillights emissive but balanced for golden hour
        em = bpy.data.materials.get("emission")
        if em and em.use_nodes:
            for n in em.node_tree.nodes:
                if n.type == "EMISSION":
                    n.inputs["Strength"].default_value = 16.0
        rl = bpy.data.materials.get("rearlights")
        if rl and rl.use_nodes:
            for n in rl.node_tree.nodes:
                if n.type == "EMISSION":
                    n.inputs["Strength"].default_value = 10.0

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    # Collect valid renderable meshes
    valid_objs = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if obj.name.startswith("WGT"):
            continue
        if mode == "rsq3" and obj.name == "BezierCircle":
            continue
        if len(obj.data.vertices) == 0:
            continue
        valid_objs.append(obj)

    # Bake each valid object's evaluated mesh + world transform, then join natively
    # (native bpy.ops.object.join preserves all material slot indices, UVs, and normals).
    baked_objs = []
    tmp_col = bpy.data.collections.new("_tmp_bake")
    bpy.context.scene.collection.children.link(tmp_col)

    for obj in valid_objs:
        ev = obj.evaluated_get(dg)
        tmp_me = bpy.data.meshes.new_from_object(
            ev, preserve_all_data_layers=True, depsgraph=dg
        )
        if tmp_me is None or len(tmp_me.vertices) == 0:
            if tmp_me is not None:
                bpy.data.meshes.remove(tmp_me)
            continue
        tmp_me.transform(obj.matrix_world)
        new_obj = bpy.data.objects.new(f"_baked_{obj.name}", tmp_me)
        tmp_col.objects.link(new_obj)
        baked_objs.append(new_obj)

    bpy.ops.object.select_all(action="DESELECT")
    for o in baked_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = baked_objs[0]
    if len(baked_objs) > 1:
        bpy.ops.object.join()

    joined_obj = bpy.context.view_layer.objects.active
    out_me = joined_obj.data
    out_me.name = mesh_name

    # Rotate to +X forward
    if mode == "bus":
        rot = Matrix.Rotation(-math.pi * 0.5, 4, "Z")
    else:
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Z")
    out_me.transform(rot)

    # Compute bounds after rotation
    coords = [v.co for v in out_me.vertices]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    cur_l = max(xs) - min(xs)
    cur_w = max(ys) - min(ys)
    cur_h = max(zs) - min(zs)

    # Center XY and ground min_z to 0.0
    out_me.transform(Matrix.Translation((-cx, -cy, -min_z)))

    # Normalize scale to authentic London dimensions
    if mode == "bus":
        sx = 11.0 / max(cur_l, 1e-3)
        sy = 2.50 / max(cur_w, 1e-3)
        sz = 4.28 / max(cur_h, 1e-3)
        out_me.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))
    elif mode == "etron":
        s = 4.95 / max(cur_l, 1e-3)
        out_me.transform(Matrix.Diagonal((s, s, s, 1.0)))
    elif mode == "rsq3":
        s = 4.52 / max(cur_l, 1e-3)
        out_me.transform(Matrix.Diagonal((s, s, s, 1.0)))

    out_me.update()

    # Re-check final bounds
    coords = [v.co for v in out_me.vertices]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    print(
        f"[BAKED {mesh_name}] verts={len(out_me.vertices)} faces={len(out_me.polygons)} "
        f"L={max(xs)-min(xs):.2f} W={max(ys)-min(ys):.2f} H={max(zs)-min(zs):.2f} "
        f"min_z={min(zs):.3f} mats={len(out_me.materials)}"
    )

    # Write clean standalone blend with only this mesh + its materials
    out_obj = bpy.data.objects.new(mesh_name, out_me)
    col = bpy.data.collections.new(mesh_name)
    col.objects.link(out_obj)
    bpy.data.libraries.write(out_blend, {out_obj, out_me, col}, compress=True)
    print(f"[SAVED] {out_blend}")


def _worker_assemble_and_proof():
    import bpy
    from mathutils import Vector

    parts = [
        (os.path.join(BASE_DIR, "_tmp_bus.blend"), "LondonBus_DoubleDecker", (0.0, 4.0, 0.0)),
        (os.path.join(BASE_DIR, "_tmp_etron.blend"), "LondonCar_AudiEtronBlack", (-3.5, -2.5, 0.0)),
        (os.path.join(BASE_DIR, "_tmp_rsq3.blend"), "LondonCar_AudiRSQ3", (3.5, -2.5, 0.0)),
    ]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("LondonVehiclesKit")
    scene.collection.children.link(col)

    for p, name, loc in parts:
        with bpy.data.libraries.load(p, link=False) as (data_from, data_to):
            data_to.objects = [n for n in data_from.objects if n == name]
        for obj in data_to.objects:
            if obj is not None:
                col.objects.link(obj)
                obj.location = Vector(loc)

    # Save master kit blend (clean, compressed, no studio lights/camera)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_KIT, compress=True)
    print(f"[KIT SAVED] {OUT_KIT} ({os.path.getsize(OUT_KIT)/1024/1024:.2f} MB)")

    # Add temporary studio ground + sun + camera for visual proof render
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("ProofAsphalt")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.07, 0.072, 0.078, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
    ground.data.materials.append(gm)

    world = bpy.data.worlds.new("ProofWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.45, 0.52, 0.65, 1.0)
    bg.inputs["Strength"].default_value = 1.2

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 4.5
    sun_data.color = (1.0, 0.90, 0.76)
    sun_obj = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((12.5, -11.5, 4.8))
    direction = Vector((0.0, 1.0, 1.4)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = PROOF_PNG
    bpy.ops.render.render(write_still=True)
    print(f"[PROOF RENDERED] {PROOF_PNG}")


def main():
    if "--worker-single" in sys.argv:
        _worker_export_single()
        return
    if "--worker-assemble" in sys.argv:
        _worker_assemble_and_proof()
        return

    jobs = [
        ("bus_neoplan_skyliner.blend", "_tmp_bus.blend", "LondonBus_DoubleDecker", "bus"),
        ("car_audi_etron_black.blend", "_tmp_etron.blend", "LondonCar_AudiEtronBlack", "etron"),
        ("car_audi_rsq3.blend", "_tmp_rsq3.blend", "LondonCar_AudiRSQ3", "rsq3"),
    ]
    for src, tmp, mname, mode in jobs:
        cmd = [
            "blender", "-b", "--python", __file__, "--",
            "--worker-single",
            os.path.join(BASE_DIR, src),
            os.path.join(BASE_DIR, tmp),
            mname,
            mode,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        for line in res.stdout.splitlines():
            if line.startswith(("[BAKED", "[SAVED", "Error", "Traceback")):
                print(line)
        if res.returncode != 0:
            print(res.stderr[-1500:])
            sys.exit(res.returncode)

    cmd2 = ["blender", "-b", "--python", __file__, "--", "--worker-assemble"]
    res2 = subprocess.run(cmd2, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in res2.stdout.splitlines():
        if line.startswith(("[KIT", "[PROOF", "Error", "Traceback")):
            print(line)
    if res2.returncode != 0:
        print(res2.stderr[-1500:])
        sys.exit(res2.returncode)

    # Clean up temporary per-vehicle blends
    for _, tmp, _, _ in jobs:
        tp = os.path.join(BASE_DIR, tmp)
        if os.path.exists(tp):
            os.remove(tp)


if __name__ == "__main__":
    main()
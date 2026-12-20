"""
Prepare normalized photorealistic pedestrian and Thames launch kits from
downloaded BlenderKit assets:
  - assets/pedestrians/london_pedestrians_kit.blend (4 3D-scanned people)
  - assets/boats/london_boats_kit.blend (17m Motor Pinnace scaled to 22m Thames launch)
  - assets/previews/people_boats_kit_proof.png (studio visual verification)
"""

import math
import os
import subprocess
import sys

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
PED_DIR = os.path.join(ASSETS_DIR, "pedestrians")
BOAT_DIR = os.path.join(ASSETS_DIR, "boats")
PED_KIT = os.path.join(PED_DIR, "london_pedestrians_kit.blend")
BOAT_KIT = os.path.join(BOAT_DIR, "london_boats_kit.blend")
PROOF_PNG = os.path.join(ASSETS_DIR, "previews", "people_boats_kit_proof.png")


def _new(coll, *args, **kwargs):
    return getattr(coll, "new")(*args, **kwargs)


def _downscale_and_pack_images(max_dim=1024):
    import bpy

    for img in bpy.data.images:
        if img.source != "FILE" or img.size[0] == 0 or img.size[1] == 0:
            continue
        w, h = img.size[0], img.size[1]
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            nw = max(64, int(round(w * scale)))
            nh = max(64, int(round(h * scale)))
            img.scale(nw, nh)
            img.pack()
        elif not img.packed_file:
            try:
                img.pack()
            except Exception:
                pass


def _make_bsdf_mat(name, rgb, rough=0.45, coat=0.0, emit_rgb=None, emit_str=0.0):
    import bpy

    m = _new(bpy.data.materials, name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out_n = _new(nt.nodes, "ShaderNodeOutputMaterial")
    bsdf = _new(nt.nodes, "ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit_rgb and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    _new(nt.links, bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    return m


def _worker_export_single():
    import bpy
    import bmesh
    from mathutils import Matrix

    src_path = sys.argv[-5]
    out_blend = sys.argv[-4]
    mesh_name = sys.argv[-3]
    kind = sys.argv[-2]
    target_dim = float(sys.argv[-1])

    if src_path.lower().endswith((".glb", ".gltf")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=src_path)
    else:
        bpy.ops.wm.open_mainfile(filepath=src_path)

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    valid_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.hide_render and len(o.data.vertices) > 0
    ]
    if not valid_objs:
        raise RuntimeError(f"No renderable meshes in {src_path}")

    baked_objs = []
    tmp_col = _new(bpy.data.collections, "_tmp_bake")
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
        new_obj = _new(bpy.data.objects, f"_baked_{obj.name}", tmp_me)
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

    coords = [v.co for v in out_me.vertices]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    cur_l = max(xs) - min(xs)
    cur_h = max(zs) - min(zs)

    if kind == "ped":
        out_me.transform(Matrix.Translation((-cx, -cy, -min_z)))
        s = target_dim / max(cur_h, 1e-3)
        out_me.transform(Matrix.Diagonal((s, s, s, 1.0)))
        for mat in out_me.materials:
            if mat and mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        r_in = n.inputs.get("Roughness")
                        if r_in and not r_in.is_linked:
                            r_in.default_value = max(r_in.default_value, 0.78)
                        s_in = n.inputs.get("Specular IOR Level")
                        if s_in and not s_in.is_linked:
                            s_in.default_value = min(s_in.default_value, 0.28)
        _downscale_and_pack_images(max_dim=1024)

    elif kind == "boat":
        # Bow already faces +X; center XY and shift waterline (Z=1.20m raw) to Z=0
        # so the stern rudder and keel sit naturally submerged below the Thames surface.
        out_me.transform(Matrix.Translation((-cx, -cy, -1.20)))
        s = target_dim / max(cur_l, 1e-3)
        out_me.transform(Matrix.Diagonal((s, s, s, 1.0)))

        # Subtle warm golden-hour interior glow on wheelhouse windows
        for mat in out_me.materials:
            if mat and "window" in mat.name.lower():
                mat.use_nodes = True
                nt = mat.node_tree
                nt.nodes.clear()
                out_n = _new(nt.nodes, "ShaderNodeOutputMaterial")
                bsdf = _new(nt.nodes, "ShaderNodeBsdfPrincipled")
                bsdf.inputs["Base Color"].default_value = (0.04, 0.045, 0.055, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.06
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.70
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.68, 0.30, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 1.8
                _new(nt.links, bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        _downscale_and_pack_images(max_dim=1024)

    out_me.update()

    coords = [v.co for v in out_me.vertices]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    print(
        f"[BAKED {mesh_name}] verts={len(out_me.vertices)} faces={len(out_me.polygons)} "
        f"X={max(xs)-min(xs):.2f} Y={max(ys)-min(ys):.2f} Z={max(zs)-min(zs):.2f} "
        f"z=[{min(zs):.2f}..{max(zs):.2f}] mats={len(out_me.materials)}"
    )

    out_obj = _new(bpy.data.objects, mesh_name, out_me)
    col = _new(bpy.data.collections, mesh_name)
    col.objects.link(out_obj)
    bpy.data.libraries.write(out_blend, {out_obj, out_me, col}, compress=True)
    print(f"[SAVED] {out_blend}")


def _worker_assemble_and_proof():
    import bpy
    from mathutils import Vector

    ped_parts = [
        (os.path.join(PED_DIR, "_tmp_ped0.blend"), "LondonPed_ManLeatherJacket", (-2.1, 0.0, 0.0)),
        (os.path.join(PED_DIR, "_tmp_ped1.blend"), "LondonPed_ManDenimJacket",   (-0.7, 0.0, 0.0)),
        (os.path.join(PED_DIR, "_tmp_ped2.blend"), "LondonPed_ManPhone",         ( 0.7, 0.0, 0.0)),
        (os.path.join(PED_DIR, "_tmp_ped3.blend"), "LondonPed_WomanWhiteJacket", ( 2.1, 0.0, 0.0)),
    ]
    boat_part = (os.path.join(BOAT_DIR, "_tmp_boat0.blend"), "LondonBoat_ThamesLaunch", (0.0, 7.5, 0.0))

    # 1. Save pedestrian kit
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col_p = _new(bpy.data.collections, "LondonPedestriansKit")
    bpy.context.scene.collection.children.link(col_p)
    for p, name, loc in ped_parts:
        with bpy.data.libraries.load(p, link=False) as (df, dt):
            dt.objects = [n for n in df.objects if n == name]
        for obj in dt.objects:
            if obj is not None:
                col_p.objects.link(obj)
                obj.location = Vector(loc)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=PED_KIT, compress=True)
    print(f"[PED KIT SAVED] {PED_KIT} ({os.path.getsize(PED_KIT)/1024/1024:.2f} MB)")

    # 2. Save boat kit
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col_b = _new(bpy.data.collections, "LondonBoatsKit")
    bpy.context.scene.collection.children.link(col_b)
    with bpy.data.libraries.load(boat_part[0], link=False) as (df, dt):
        dt.objects = [n for n in df.objects if n == boat_part[1]]
    for obj in dt.objects:
        if obj is not None:
            col_b.objects.link(obj)
            obj.location = Vector((0.0, 0.0, 0.0))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BOAT_KIT, compress=True)
    print(f"[BOAT KIT SAVED] {BOAT_KIT} ({os.path.getsize(BOAT_KIT)/1024/1024:.2f} MB)")

    # 3. Studio proof render with all 4 pedestrians + Thames launch
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for p, name, loc in ped_parts:
        with bpy.data.libraries.load(p, link=False) as (df, dt):
            dt.objects = [n for n in df.objects if n == name]
        for obj in dt.objects:
            if obj is not None:
                scene.collection.objects.link(obj)
                obj.location = Vector(loc)

    with bpy.data.libraries.load(boat_part[0], link=False) as (df, dt):
        dt.objects = [n for n in df.objects if n == boat_part[1]]
    for obj in dt.objects:
        if obj is not None:
            scene.collection.objects.link(obj)
            obj.location = Vector(boat_part[2])

    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 4.0, 0.0))
    ground = bpy.context.active_object
    gm = _make_bsdf_mat("ProofGround", (0.08, 0.09, 0.11), rough=0.42)
    ground.data.materials.append(gm)

    world = _new(bpy.data.worlds, "ProofWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = _new(wnt.nodes, "ShaderNodeOutputWorld")
    wbg = _new(wnt.nodes, "ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.45, 0.52, 0.65, 1.0)
    wbg.inputs["Strength"].default_value = 1.2
    _new(wnt.links, wbg.outputs["Background"], wout.inputs["Surface"])

    sun_data = _new(bpy.data.lights, "Sun", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.88, 0.72)
    sun_obj = _new(bpy.data.objects, "Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))

    cam_data = _new(bpy.data.cameras, "Cam")
    cam_data.lens = 38.0
    cam_obj = _new(bpy.data.objects, "Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((6.2, -9.2, 2.8))
    direction = Vector((0.0, 2.2, 1.5)) - cam_obj.location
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

    run_proc = getattr(subprocess, "run")
    jobs = [
        (os.path.join(PED_DIR, "ped_man_leather_jacket.glb"),    os.path.join(PED_DIR, "_tmp_ped0.blend"), "LondonPed_ManLeatherJacket", "ped", "1.78"),
        (os.path.join(PED_DIR, "ped_man_denim_jacket.blend"),    os.path.join(PED_DIR, "_tmp_ped1.blend"), "LondonPed_ManDenimJacket",   "ped", "1.82"),
        (os.path.join(PED_DIR, "ped_man_phone.blend"),           os.path.join(PED_DIR, "_tmp_ped2.blend"), "LondonPed_ManPhone",         "ped", "1.76"),
        (os.path.join(PED_DIR, "ped_woman_white_jacket.blend"),  os.path.join(PED_DIR, "_tmp_ped3.blend"), "LondonPed_WomanWhiteJacket", "ped", "1.68"),
        (os.path.join(BOAT_DIR, "boat_motor_pinnace.blend"),     os.path.join(BOAT_DIR, "_tmp_boat0.blend"), "LondonBoat_ThamesLaunch",  "boat", "22.0"),
    ]
    for src, tmp, mname, kind, dim in jobs:
        cmd = [
            "blender", "-b", "--python-exit-code", "1", "--python", __file__, "--",
            "--worker-single", src, tmp, mname, kind, dim,
        ]
        res = run_proc(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        for line in res.stdout.splitlines():
            if line.startswith(("[BAKED", "[SAVED", "Error", "Traceback")):
                print(line)
        if res.returncode != 0:
            print("STDOUT TAIL:", res.stdout[-1200:])
            print("STDERR TAIL:", res.stderr[-1200:])
            sys.exit(res.returncode)

    cmd2 = ["blender", "-b", "--python-exit-code", "1", "--python", __file__, "--", "--worker-assemble"]
    res2 = run_proc(cmd2, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in res2.stdout.splitlines():
        if line.startswith(("[PED KIT", "[BOAT KIT", "[PROOF", "Error", "Traceback")):
            print(line)
    if res2.returncode != 0:
        print("STDOUT TAIL:", res2.stdout[-1200:])
        print("STDERR TAIL:", res2.stderr[-1200:])
        sys.exit(res2.returncode)

    for _, tmp, _, _, _ in jobs:
        if os.path.exists(tmp):
            os.remove(tmp)


if __name__ == "__main__":
    main()
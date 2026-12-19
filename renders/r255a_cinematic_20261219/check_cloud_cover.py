"""Optical-coverage audit on an in-memory scene, never save the modified blend.
At 320x180, render an opaque skyline matte and the same view with the full cloud
density field used as neutral extinction. Report coverage behind the actual
skyline above three preregistered optical-depth thresholds.
"""
from pathlib import Path
import bpy
D=Path(r"D:\modeling\KCL_Riverfront_20261214\renders\r255a_cinematic_20261219")
Q=D/"coverage";Q.mkdir(exist_ok=True)
s=bpy.context.scene;assert s.name=="R255a | Golden Hour After Rain - Cinematic"
clouds=list(bpy.data.collections["R255a | layered clearing storm front"].objects); cm={o.data.materials[0] for o in clouds}
for o in s.objects:
    if o.type=="LIGHT": o.hide_render=True
    elif o.type in ("MESH","CURVE","FONT","SURFACE","META") and o not in clouds:
        mats=[m for m in o.data.materials if m]
        volume_only=bool(mats) and all(m.use_nodes and any(n.type=="OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked and not n.inputs["Surface"].is_linked for n in m.node_tree.nodes) for m in mats)
        if volume_only:o.hide_render=True
for m in bpy.data.materials:
    if m in cm or not m.use_nodes or not m.node_tree:continue
    for n in list(m.node_tree.nodes):
        if n.type!="OUTPUT_MATERIAL" or not n.inputs["Surface"].is_linked:continue
        ink=m.node_tree.nodes.new("ShaderNodeEmission");ink.inputs["Color"].default_value=(0,0,0,1)
        m.node_tree.links.new(ink.outputs[0],n.inputs["Surface"])
        if n.inputs["Volume"].is_linked:m.node_tree.links.remove(n.inputs["Volume"].links[0])
for m in cm:
    nt=m.node_tree;target=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked)
    original=target.inputs["Volume"].links[0].from_node
    dens=original.inputs["Density"].links[0].from_socket
    ext=nt.nodes.new("ShaderNodeVolumeAbsorption");ext.inputs["Color"].default_value=(0,0,0,1)
    nt.links.new(dens,ext.inputs["Density"]);nt.links.new(ext.outputs[0],target.inputs["Volume"])
w=s.world;w.node_tree.nodes.clear();bg=w.node_tree.nodes.new("ShaderNodeBackground");bg.inputs["Color"].default_value=(1,1,1,1);bg.inputs["Strength"].default_value=1
target=w.node_tree.nodes.new("ShaderNodeOutputWorld");w.node_tree.links.new(bg.outputs[0],target.inputs["Surface"])
prefs=bpy.context.preferences.addons["cycles"].preferences;prefs.compute_device_type="OPTIX";prefs.refresh_devices()
gpu=[d for d in prefs.devices if d.type=="OPTIX"];assert gpu
for dev in prefs.devices:dev.use=(dev in gpu)
s.cycles.device="GPU";s.cycles.samples=12;s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False;s.cycles.volume_bounces=0
s.render.use_compositing=False;s.render.film_transparent=False;s.render.resolution_percentage=20
s.view_settings.view_transform="Raw";s.view_settings.look="None";s.view_settings.exposure=0;s.view_settings.gamma=1;s.render.dither_intensity=0
for cam,n in [(s.objects["CAM_R253_River_85mm_GodRays"],"river"),(s.objects["CAM_R253_Embankment_50mm_GodRays"],"embankment")]:
    for show,tag in [(False,"clear"),(True,"through_clouds")]:
        for ob in clouds:ob.hide_render=not show
        s.camera=cam;s.render.filepath=str(Q/(n+"_"+tag+".png"))
        r=bpy.ops.render.render(write_still=True,scene=s.name)
        assert r=={"FINISHED"}
print("R255A_MASK_OK",flush=True)

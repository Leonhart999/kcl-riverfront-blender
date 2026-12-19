"""Read-only validation of a freshly reopened R255a, plus a numerical geometry comparison with R253."""
from pathlib import Path
from array import array
import bpy,struct,hashlib,json,math
from mathutils import Vector
ROOT=Path(r"D:\modeling\KCL_Riverfront_20261214")
D=ROOT/"renders/r255a_cinematic_20261219"
SRC=ROOT/"versions/KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"
OUT=ROOT/"versions/KCL_Riverfront_dotR255a_GoldenHourCinematic.blend"
assert Path(bpy.data.filepath).resolve()==OUT.resolve() and bpy.app.version[:3]==(4,3,2)
s=bpy.context.scene
assert s.name=="R255a | Golden Hour After Rain - Cinematic" and s.camera.name=="CAM_R253_River_85mm_GodRays"
assert s.render.engine=="CYCLES" and s.cycles.device=="GPU" and s.cycles.samples==64 and s.cycles.use_denoising
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1600,900,100)
assert len(bpy.data.collections["R255a | layered clearing storm front"].objects)==4
for ob in bpy.data.collections["R255a | layered clearing storm front"].objects:
    mat=ob.data.materials[0];output=next(n for n in mat.node_tree.nodes if n.type=="OUTPUT_MATERIAL")
    assert output.inputs["Volume"].is_linked and not output.inputs["Surface"].is_linked
sun=s.objects["KCL | SW | broad cloud opening"]
direction=-(sun.matrix_world.to_quaternion()@Vector((0,0,-1)))
assert abs(math.degrees(math.asin(direction.z))-15)<.002
def stable(sc):
    h=hashlib.sha256()
    bymesh={}
    names=[]
    for ob in sorted(sc.objects,key=lambda o:o.name):
        if ob.type!="MESH" or ob.name.startswith("R255a |"): continue
        m=ob.data
        if m.name not in bymesh:
            g=hashlib.sha256()
            for collection,attr,kind,n in ((m.vertices,"co","f",len(m.vertices)*3),(m.loops,"vertex_index","i",len(m.loops)),(m.polygons,"loop_total","i",len(m.polygons))):
                a=array(kind,[0])*n;collection.foreach_get(attr,a);g.update(memoryview(a).cast("B"))
            bymesh[m.name]=g.digest()
        names.append(ob.name);h.update(ob.name.encode("utf8")+b"\0");h.update(m.name.encode("utf8")+b"\0");h.update(bymesh[m.name])
        # The gobo is explicitly re-aimed with the low sun; all other preexisting mesh placements are protected.
        if ob.name!="R253_Cloud_Gobo":
            h.update(struct.pack("<16f",*(v for row in ob.matrix_world for v in row)))
        h.update(json.dumps([slot.material.name if slot.material else None for slot in ob.material_slots],ensure_ascii=False).encode("utf8")+b"\0")
    return {"mesh_objects":len(names),"mesh_datablocks":len(bymesh),"mesh_signature":h.hexdigest()}
c=stable(s)
with SRC.open("rb") as f:
    h=hashlib.sha256()
    for block in iter(lambda:f.read(2**20),b""):h.update(block)
assert h.hexdigest()=="e8938a2745e3d7759f63326834628ebcd4e2744a9a73e5709404941f1ffc7cfd"
sizes={}
for n in ("01_River_85mm_GoldenCinematic.png","02_Embankment_50mm_GoldenCinematic.png"):
    p=D/n
    with p.open("rb") as f:
        sig=f.read(24)
    assert sig[:8]==b"\x89PNG\r\n\x1a\n" and sig[12:16]==b"IHDR" and struct.unpack(">II",sig[16:24])==(1600,900)
    im=bpy.data.images.load(str(p),check_existing=False)
    assert tuple(im.size)==(1600,900);sizes[n]=p.stat().st_size
    bpy.data.images.remove(im)
report={"scene":s.name,"active_camera":s.camera.name,"blend_bytes":OUT.stat().st_size,"lens_pair":[85,50],"sun_elevation_deg":round(math.degrees(math.asin(direction.z)),5),"device":s.cycles.device,"samples":s.cycles.samples,"denoising":s.cycles.use_denoising,"png_bytes":sizes,"source_sha256":h.hexdigest(),"original_meshes":c}
bpy.ops.wm.open_mainfile(filepath=str(SRC),load_ui=False,use_scripts=False)
o=stable(bpy.data.scenes["R253 | Afternoon After Rain - God Rays"])
assert c==o,("source/candidate mesh or transform differs",o,c)
print("R255A_REOPEN_OK",json.dumps(report,ensure_ascii=True),flush=True)

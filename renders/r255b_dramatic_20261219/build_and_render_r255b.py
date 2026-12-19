"""R255b: sculpt two overlapping three-dimensional storm fronts; no image cards or overlays.
Blender 4.3.2: -b --disable-autoexec <R253 blend> --python-exit-code 1 --python <this file> -- preview|final
Reopen the resulting file with the same flags and 'verify' to check the saved state.
"""
import bpy, hashlib, json, math, sys
from mathutils import Vector, Matrix
from pathlib import Path

ROOT = Path(r"D:\modeling\KCL_Riverfront_20261214")
OUT = ROOT / "renders/r255b_dramatic_20261219"
SOURCE = ROOT / "versions/KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"
TARGET = ROOT / "versions/KCL_Riverfront_dotR255b_GoldenHourDramatic.blend"
S0 = "R253 | Afternoon After Rain - God Rays"
SN = "R255b | Golden Hour After Rain - Dramatic"
CAMS = ("CAM_R253_River_85mm_GodRays", "CAM_R253_Embankment_50mm_GodRays")
FILES = ("01_River_85mm_GoldenDramatic.png", "02_Embankment_50mm_GoldenDramatic.png")
MODE = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "final"
assert bpy.app.version[:3] == (4,3,2) and MODE in ("preview","final","verify"), (bpy.app.version,MODE)
assert Path(__file__).resolve().parent == OUT.resolve()
RAD = math.radians
D = Vector((math.cos(RAD(13.3))*math.cos(RAD(23.8)), math.cos(RAD(13.3))*math.sin(RAD(23.8)), -math.sin(RAD(13.3)))).normalized()
SIDE = Vector((-D.y,D.x,0)).normalized()
UP = Vector((0,0,1))-D*D.z
UP.normalize()
def info(k,x): print("R255B_"+k, json.dumps(x, ensure_ascii=True), flush=True)
def architecture(s):
    keep = []
    for o in s.objects:
        if o.type not in {"MESH","CURVE","SURFACE","META","FONT"} or o.name in ("Atmosphere | moist Thames air","Thames • tidal water surface") or o.name.startswith(("R253_Cloud_Gobo","R253_Tyndall_Volume_Box","R255b |")):
            continue
        keep.append((o.name,o.data.name,len(getattr(o.data,'vertices',())),len(getattr(o.data,'polygons',())),
          [x.material.name if x.material else None for x in o.material_slots],tuple(round(q,6) for row in o.matrix_world for q in row)))
    return len(keep),hashlib.sha256(json.dumps(sorted(keep),ensure_ascii=True).encode()).hexdigest()
def gpu(s):
    p=bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type="OPTIX"
    p.refresh_devices()
    for dev in p.devices: dev.use=dev.type=="OPTIX"
    enabled=[(x.name,x.type) for x in p.devices if x.use]
    assert enabled and all(t=="OPTIX" for _,t in enabled),enabled
    s.render.engine="CYCLES"; s.cycles.device="GPU"
    info("RENDER_DEVICE",enabled)
def check_saved():
    assert Path(bpy.data.filepath).resolve()==TARGET.resolve()
    s=bpy.context.scene;s.view_layers[0].update()
    assert s.name==SN and s.camera and s.camera.name==CAMS[0],(s.name,s.camera)
    assert tuple((s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage))==(1600,900,100)
    assert s.render.engine=="CYCLES" and s.cycles.device=="GPU" and s.cycles.samples==64 and s.cycles.use_denoising
    assert all(s.objects[x].data.lens==l for x,l in zip(CAMS,(85,50)))
    assert json.loads(s["R255b_arch_fingerprint"])==list(architecture(s)),architecture(s)
    assert len([o for o in s.objects if o.name.startswith("R255b | cloud")])==5
    tide=s.objects.get("R255b | Thames water - grazing reflection");base_tide=bpy.data.objects["Thames • tidal water surface"]
    if tide: assert tide.data==base_tide.data and tide.matrix_world==base_tide.matrix_world and tide.material_slots[0].link=="OBJECT"
    assert len([o for o in s.objects if o.name.startswith("R255b | shaft")])==5
    assert any(n.type=="GLARE" and n.glare_type=="FOG_GLOW" for n in s.node_tree.nodes)
    import struct
    out={}
    for n in FILES:
        at=OUT/n; blob=at.read_bytes()
        assert blob[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",blob[16:24])==(1600,900) and blob[-8:-4]==b"IEND" and len(blob)>4096
        out[n]={"bytes":len(blob),"sha256":hashlib.sha256(blob).hexdigest()}
    info("REOPEN_OK",{"active_scene":s.name,"active_camera":s.camera.name,"scene_count":len(bpy.data.scenes),
       "architecture":architecture(s),"samples":s.cycles.samples,"denoising":s.cycles.use_denoising,"engine":s.render.engine,"device":s.cycles.device,
       "dimensions":[1600,900],"blend_bytes":TARGET.stat().st_size,"stills":out})
# Small shader-graph helpers; typed links never depend on the Blender UI's translated names.
class Graph:
    def __init__(self,tree):
        self.t=tree; tree.nodes.clear()
    def node(self,id,label=None):
        n=self.t.nodes.new(id)
        if label: n.label=label;n.name=label
        return n
    def set(self,s,v):
        if isinstance(v,bpy.types.NodeSocket): self.t.links.new(v,s)
        else: s.default_value=v
    def op(self,op,a,b=0,label=None):
        n=self.node("ShaderNodeMath",label);n.operation=op
        self.set(n.inputs[0],a);self.set(n.inputs[1],b);return n.outputs[0]
    def vec(self,op,a,b):
        n=self.node("ShaderNodeVectorMath");n.operation=op
        self.set(n.inputs[0],a);self.set(n.inputs[1],b)
        return n.outputs["Value" if op in ("DOT_PRODUCT","DISTANCE") else "Vector"]
    def map(self,x,a,b,c=0,d=1):
        n=self.node("ShaderNodeMapRange");n.clamp=True;n.interpolation_type="SMOOTHERSTEP"
        for i,v in enumerate((x,a,b,c,d)):self.set(n.inputs[i],v)
        return n.outputs["Result"]
    def noise(self,p,k,detail=3,dist=.25):
        n=self.node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value=k;n.inputs["Detail"].default_value=detail;n.inputs["Roughness"].default_value=.59;n.inputs["Distortion"].default_value=dist
        self.set(n.inputs["Vector"],p);return n.outputs["Fac"]
    def sep(self,p):
        n=self.node("ShaderNodeSeparateXYZ");self.set(n.inputs[0],p);return [n.outputs[i] for i in ("X","Y","Z")]
    def ramp(self,p,stops,label):
        n=self.node("ShaderNodeValToRGB",label);r=n.color_ramp;r.interpolation="EASE"
        for i,(pos,col) in enumerate(stops):
            e=r.elements[i] if i<2 else r.elements.new(pos)
            e.position=pos;e.color=(*col,1.)
        self.set(n.inputs[0],p);return n.outputs["Color"]
    def mix(self,f,a,b):
        n=self.node("ShaderNodeMixRGB");self.set(n.inputs[0],f);self.set(n.inputs[1],a);self.set(n.inputs[2],b);return n.outputs[0]
    def plus(self,a,b):return self.op("ADD",a,b)
    def sub(self,a,b):return self.op("SUBTRACT",a,b)
    def mul(self,a,b):return self.op("MULTIPLY",a,b)
    def band(self,v,a,b):return self.map(v,a,b,1.,0.)
    def matout(self,sock,which):
        n=self.node("ShaderNodeOutputMaterial");self.set(n.inputs[which],sock)
    def layout(self):
        # Lay out by dependency depth, even when two branches share a socket.
        nodes=list(self.t.nodes);depth={}
        def level(n):
            if n.name not in depth:
                depth[n.name]=max((level(l.from_node)+1 for x in n.inputs for l in x.links),default=0)
            return depth[n.name]
        rows={}
        for n in nodes:
            c=level(n);row=rows.get(c,0);rows[c]=row+1;n.location=(c*205,-row*245)
def mat(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;return m,Graph(m.node_tree)
def sky(s):
    w=bpy.data.worlds.new("R255b | breaking rain over the western reach");w.use_nodes=True;s.world=w
    g=Graph(w.node_tree);tc=g.node("ShaderNodeTexCoord").outputs["Generated"];z=g.sep(tc)[2]
    # Below the horizon the world supplies restrained bounce, not a second luminary.
    q=g.map(z,-.11,.40)
    col=g.ramp(q,[(0,(.043,.057,.093)),(.04,(.43,.30,.23)),(.115,(.92,.48,.19)),(.30,(.35,.29,.39)),(.50,(.11,.20,.43)),(.83,(.055,.14,.34)),(1,(.044,.105,.29))],"Pearl horizon to rain-indigo")
    veil=g.noise(g.vec("MULTIPLY",tc,(7.,7.,35.)),1.05,4,.33)
    streaks=g.mul(g.map(veil,.38,.75),g.mul(g.map(z,.01,.11),.28))
    col=g.mix(streaks,col,(.14,.21,.37,1))
    solar=g.vec("DOT_PRODUCT",tc,tuple(-D))
    warm=g.mul(g.map(solar,.63,.98),g.band(z,.035,.25))
    col=g.mix(warm,col,(2.5,1.00,.33,1))
    halo=g.mul(g.map(solar,.93,.998),.86)
    col=g.mix(halo,col,(4.8,2.10,.64,1))
    bg=g.node("ShaderNodeBackground","Cloudbreak skylight");g.set(bg.inputs[0],col);bg.inputs[1].default_value=.90
    out=g.node("ShaderNodeOutputWorld");g.set(out.inputs["Surface"],bg.outputs[0]);g.layout()
def solar_light(s):
    old=s.objects["KCL | SW | broad cloud opening"]
    # The source light is directly shared across many scene masters. Isolate when direct.
    if old.name in s.collection.objects and sum(1 for c in old.users_collection if c==s.collection)==1:
        new=old.copy();new.data=old.data.copy();s.collection.objects.unlink(old);s.collection.objects.link(new)
        new.name="R255b | WSW break at 13.3 deg";new.data.name="R255b | amber directional key";sun=new
    else: sun=old
    sun.rotation_euler=D.to_track_quat("-Z","Y").to_euler()
    sun.data.color=(1.,.57,.255);sun.data.energy=12.2;sun.data.angle=RAD(.86)
def cube(col,name,loc,dims,angle=0):
    vs=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.location=loc;ob.rotation_euler.z=angle;ob.scale=tuple(x/2 for x in dims);ob.display_type="WIRE"
    return ob
def bounds(g,x,side):
    return g.mul(g.map(x,0.,side),g.map(x,1.,1.-side))
def bank_material(idx,tier,gap):
    m,g=mat("R255b | cloud medium %02d - lobes, eroded edge, silver-gold lining"%idx)
    tc=g.node("ShaderNodeTexCoord").outputs["Generated"];x,y,z=g.sep(tc)
    seed=(idx*4.79,idx*1.83,idx*.71)
    def field(xyz,scale,detail,dist):return g.noise(g.vec("ADD",g.vec("MULTIPLY",tc,xyz),seed),scale,detail,dist)
    weather=field((3.5,1.3,.08),1.,2.1,.40)
    lobe=field((7.8,3.4,1.7),.89,3.6,.46)
    billow=field((17.,6.,3.2),.98,3.2,.27)
    tatters=field((34.,9.,6.),1.,3.0,.31)
    height=g.plus(.49,g.plus(g.mul(g.sub(weather,.5),.58),g.mul(g.sub(x,.5), .37 if idx%2 else -.42)))
    dz=g.sub(z,height)
    cross=g.mul(bounds(g,y,.25),bounds(g,x,.13))
    thick=g.plus(.225 if tier=="front" else .265,g.plus(g.mul(g.sub(lobe,.49),.96),g.plus(g.mul(g.sub(billow,.5),.51),g.mul(g.sub(tatters,.5),.23))))
    bend=g.plus(x,g.mul(g.sub(weather,.5),.12))
    opening=g.band(g.op("ABSOLUTE",g.sub(bend,gap)),.028,.148)
    cells=g.node("ShaderNodeTexVoronoi","Scalloped cumulus rolls");cells.feature="SMOOTH_F1";cells.inputs["Scale"].default_value=1.;cells.inputs["Smoothness"].default_value=.26
    g.set(cells.inputs["Vector"],g.vec("ADD",g.vec("MULTIPLY",tc,(24.,7.,4.1)),seed));roll=g.map(cells.outputs["Distance"],.16,.80,1.,0.)
    thick=g.sub(g.plus(thick,g.mul(g.sub(roll,.5),.19)),g.mul(opening,.405))
    mass=g.sub(g.mul(thick,cross),g.op("ABSOLUTE",dz))
    edges=g.mul(bounds(g,z,.075),g.mul(bounds(g,y,.075),bounds(g,x,.055)))
    sigma=g.mul(g.map(mass,-.004,.105,0,.029 if tier=="front" else .023),edges)
    v=g.node("ShaderNodeVolumePrincipled","Rain-blue interior; amber side scatter")
    dye=g.map(g.plus(dz,g.plus(g.mul(g.sub(lobe,.5),.32),g.mul(g.sub(tatters,.5),.13))),-.01,.235)
    g.set(v.inputs["Color"],g.mix(dye,(.016,.061,.18,1),(.71,.70,.56,1)));g.set(v.inputs["Density"],sigma)
    v.inputs["Anisotropy"].default_value=.43
    # A thin physically situated warm shell adds the bounce from the breaking western sky.
    thin=g.mul(g.map(mass,-.003,.026),g.band(mass,.024,.091))
    light_side=g.plus(.32,g.mul(.68,g.map(g.plus(dz,g.mul(g.sub(weather,.48),.6)),-.10,.10)))
    emit=g.mul(g.mul(g.mul(thin,edges),light_side),.021 if tier=="front" else .025)
    emit=g.mul(emit,g.mul(g.map(billow,.33,.70,.42,1.38),g.map(roll,.12,.86,.73,1.21)))
    cool=g.mul(g.mul(sigma,g.band(dye,.10,.86)),.55)
    col=g.vec("ADD",g.vec("MULTIPLY",emit,(1.,.49,.048)),g.vec("MULTIPLY",cool,(.025,.11,.48)))
    v.inputs["Emission Strength"].default_value=1.;g.set(v.inputs["Emission Color"],col)
    absorb=g.node("ShaderNodeVolumeAbsorption","Deep shadow in wet storm cores");absorb.inputs["Color"].default_value=(.13,.30,.64,1);g.set(absorb.inputs["Density"],g.mul(sigma,.87))
    add=g.node("ShaderNodeAddShader");g.set(add.inputs[0],v.outputs["Volume"]);g.set(add.inputs[1],absorb.outputs["Volume"]);g.matout(add.outputs[0],"Volume");g.layout()
    return m
def bank(col,cam,idx,desc,dist,side,z,dims,tier,gap):
    fw=cam.matrix_world.to_quaternion()@Vector((0,0,-1));fw.z=0;fw.normalize()
    rt=Vector((fw.y,-fw.x,0)); center=cam.matrix_world.translation+dist*fw+side*rt;center.z=z
    o=cube(col,"R255b | cloud %02d | %s"%(idx,desc),center,dims,math.atan2(rt.y,rt.x))
    o.data.materials.append(bank_material(idx,tier,gap))
    return o

def shaft_field(g,p,center):
    rel=g.vec("SUBTRACT",p,tuple(center)); h=g.vec("DOT_PRODUCT",rel,tuple(UP)); cross=g.vec("DOT_PRODUCT",rel,tuple(SIDE))
    # Project finite, differently spaced apertures perpendicular to the actual solar vector.
    # Width in depth is wider than in height; gaps and feathered penumbrae stay legible edge-on.
    total=0.
    for v0,rh,t0,rv,power in [(21.,4.4,-60.,39.,.81),(6.3,3.4,-95.,43.,1.0),(-2.4,1.9,-103.,26.,.68),(-14.,4.1,-119.,38.,.80)]:
        u=g.mul(g.sub(h,v0),1/rh);v=g.mul(g.sub(cross,t0),1/rv)
        core=g.sub(1.,g.plus(g.mul(u,u),g.mul(v,v)))
        total=g.op("MAXIMUM",total,g.mul(g.map(core,-.23,.88),power))
    return total
def weather_beams(s,center):
    box=s.objects["R253_Tyndall_Volume_Box"]; box.location=(-102,9,108);box.dimensions=(620,570,254)
    m,g=mat("R255b | post-rain aerosols - finite WSW shafts")
    p=g.node("ShaderNodeNewGeometry").outputs["Position"]
    tc=g.node("ShaderNodeTexCoord").outputs["Generated"];x,y,z=g.sep(tc)
    edge=g.mul(g.mul(bounds(g,x,.12),bounds(g,y,.14)),bounds(g,z,.15))
    shafts=shaft_field(g,p,center)
    drift=g.noise(g.vec("MULTIPLY",p,(.014,.019,.024)),1.,2.3,.28)
    shafts=g.mul(shafts,g.map(drift,.20,.80,.64,1.07))
    near_cam=g.vec("DISTANCE",p,tuple(s.objects[CAMS[1]].matrix_world.translation));shafts=g.mul(shafts,g.map(near_cam,34.,118.))
    v=g.node("ShaderNodeVolumePrincipled","Atmospheric particulate, backlit")
    g.set(v.inputs["Density"],g.mul(edge,g.plus(.00023,g.mul(shafts,.00250))))
    v.inputs["Color"].default_value=(.90,.86,.79,1);v.inputs["Anisotropy"].default_value=.47
    # Directional in-scatter is inside the damp air, depth-tested by the opaque city.
    g.set(v.inputs["Emission Strength"],g.mul(g.mul(shafts,edge),.0028))
    v.inputs["Emission Color"].default_value=(1,.64,.30,1)
    g.matout(v.outputs["Volume"],"Volume");g.layout()
    box.data.materials[0]=m
    go=s.objects["R253_Cloud_Gobo"]; gc=center-D*305
    pts=[tuple(gc+SIDE*a+UP*b) for a,b in ((-470,-200),(470,-200),(470,240),(-470,240))]
    geo=bpy.data.meshes.new("R255b | shadow aperture plane");geo.from_pydata(pts,[],[(0,1,2,3)]);geo.update()
    go.data=geo; go.matrix_world=Matrix.Identity(4);go.display_type="WIRE"
    m,g=mat("R255b | fragmented solar aperture - shadow rays only")
    p=g.node("ShaderNodeNewGeometry").outputs["Position"]; shafts=shaft_field(g,p,center)
    mott=g.noise(g.vec("MULTIPLY",p,(.014,.011,.016)),1.,2.3,.25)
    h=g.vec("DOT_PRODUCT",g.vec("SUBTRACT",p,tuple(center)),tuple(UP))
    cut=g.band(g.op("ABSOLUTE",g.sub(h,g.plus(3.,g.mul(g.sub(mott,.5),23.)))),8.,31.)
    low_slot=g.band(g.op("ABSOLUTE",g.sub(h,g.plus(-43.,g.mul(g.sub(mott,.5),13.)))),3.8,13.)
    open_sun=g.op("MAXIMUM",g.op("MAXIMUM",g.mul(shafts,.95),g.mul(cut,.88)),g.mul(low_slot,.93))
    shade=g.mul(g.map(mott,.30,.72,.56,.94),g.sub(1.,open_sun))
    tr=g.node("ShaderNodeBsdfTransparent");dif=g.node("ShaderNodeBsdfDiffuse");dif.inputs[0].default_value=(.09,.10,.15,1)
    mix=g.node("ShaderNodeMixShader","Broken cloud shadow");g.set(mix.inputs[0],shade);g.set(mix.inputs[1],tr.outputs[0]);g.set(mix.inputs[2],dif.outputs[0])
    g.matout(mix.outputs[0],"Surface");g.layout();go.data.materials.append(m)
    for prop in ("visible_camera","visible_diffuse","visible_glossy","visible_transmission","visible_volume_scatter"):
        setattr(go,prop,False)
    go.visible_shadow=True
def bounded_shafts(col,cam,specs):
    fw=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
    rt=cam.matrix_world.to_quaternion()@Vector((1,0,0))
    sky=cam.matrix_world.to_quaternion()@Vector((0,1,0))
    fw2=cam.data.sensor_width/cam.data.lens
    for i,(u,v,depth,L,sw,sh,energy) in enumerate(specs):
        # Frustum coordinates place the real scattered-light volumes. They remain ordinary
        # world-space media visible to either camera and to glossy/reflected rays.
        point=cam.matrix_world.translation+fw*depth+rt*((u-.5)*fw2*depth)+sky*((v-.5)*fw2*depth*9/16)
        name="R255b | shaft %s-%d"%("river" if cam.data.lens>60 else "reach",i+1)
        o=cube(col,name,point,(1,1,1))
        o.matrix_world=Matrix.Translation(point)@Matrix((D,SIDE,UP)).transposed().to_4x4()@Matrix.Diagonal((L/2,sw,sh,1))
        m,g=mat(name+" | broken sunlight in rain aerosol")
        tc=g.node("ShaderNodeTexCoord").outputs["Generated"]; x,y,z=g.sep(tc)
        phase=g.noise(g.vec("MULTIPLY",tc,(2.8,1.7,1.4)),1.,2.4,.28)
        sy=g.mul(g.sub(y,.5),2.);sz=g.mul(g.sub(z,g.plus(.5,g.mul(g.sub(phase,.5),.08))),2.)
        rr=g.plus(g.mul(sy,sy),g.mul(sz,sz))
        footprint=g.mul(g.band(rr,.06,.98),g.mul(g.map(x,0.,.24),g.band(x,.61,1.)))
        dust=g.noise(g.vec("ADD",g.vec("MULTIPLY",tc,(4.2,2.7,1.65)),(i*1.9,cam.data.lens*.065,i*.75)),1.,3.1,.38)
        field=g.mul(footprint,g.map(dust,.26,.77,.42,1.18))
        medium=g.node("ShaderNodeVolumePrincipled","Finite Tyndall shaft")
        g.set(medium.inputs["Density"],g.mul(field,.0021));medium.inputs["Color"].default_value=(1,.85,.61,1);medium.inputs["Anisotropy"].default_value=.50
        g.set(medium.inputs["Emission Strength"],g.mul(field,energy));medium.inputs["Emission Color"].default_value=(1.,.54,.19,1)
        g.matout(medium.outputs[0],"Volume");g.layout();o.data.materials.append(m)
def local_haze_and_water(s):
    # Only source scene ownership is changed in this derivative. Shared master-scene
    # materials and meshes are not edited.
    h=s.objects["Atmosphere | moist Thames air"]
    if h.name in s.collection.objects:
        cp=h.copy();cp.data=h.data.copy();cp.name="R255b | diluted river-valley haze";m=h.data.materials[0].copy();m.name="R255b | graded lower atmosphere"
        cp.data.materials[0]=m;s.collection.objects.unlink(h);s.collection.objects.link(cp)
        mp=next(n for n in m.node_tree.nodes if n.type=="MAP_RANGE");mp.inputs["To Min"].default_value=.00020;mp.inputs["To Max"].default_value=.000018
    tide=s.objects["Thames • tidal water surface"]
    if tide.name in s.objects:
        water=tide.copy();water.name="R255b | Thames water - grazing reflection"
        def detach_active(parent):
            if tide.name in parent.objects:parent.objects.unlink(tide)
            for child in list(parent.children):
                if tide.name not in child.all_objects:continue
                clone=child.copy();clone.name="R255b local | "+child.name
                parent.children.link(clone);parent.children.unlink(child);detach_active(clone)
        detach_active(s.collection);s.collection.objects.link(water)
        slot=water.material_slots[0];m=tide.material_slots[0].material.copy();m.name="R255b | tidal chop - longer live reflections";slot.link="OBJECT";slot.material=m
        # Preserve actual geometry, silt colour, 3 scales of chop and physical IOR.
        # Vary only the pre-existing slope and reflection-roughness responses.
        ns=m.node_tree.nodes
        ns["Wet | Normal response 1"].inputs["To Min"].default_value= .74;ns["Wet | Normal response 1"].inputs["To Max"].default_value=.70
        ns["Wet | Normal response 2"].inputs["To Min"].default_value=.79;ns["Wet | Normal response 2"].inputs["To Max"].default_value=.46
        ns["Rolling water"].inputs["Distance"].default_value=.208;ns["Reflected skyline breakup"].inputs["Distance"].default_value=.049
        ns["Wet | Wind gloss"].inputs["To Min"].default_value=.043;ns["Wet | Wind gloss"].inputs["To Max"].default_value=.153
        assert water.data==tide.data and water.matrix_world==tide.matrix_world
        info("WATER",{"mesh_shared_unchanged":True,"new_shader":m.name})
    else: info("WATER",{"mesh_unchanged":True,"shader":"source unchanged; nested shared collection"})
def build():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    s=bpy.data.scenes[S0]
    for win in bpy.context.window_manager.windows:win.scene=s
    s.view_layers[0].update()
    arch0=architecture(s)
    # The camera target is measured from the source object's mesh bounds, not its zero origin.
    dome=s.objects["15 | Somerset House · ribbed dome and lantern"]
    center=sum((dome.matrix_world@Vector(v) for v in dome.bound_box),Vector())/8.
    info("SOURCE_GEOMETRY",{"dome_bounds_center":list(center),"architecture":arch0,"R253_objects":len(s.objects)})
    s.name=SN; cams=[s.objects[n] for n in CAMS];s.camera=cams[0]
    sky(s);solar_light(s);local_haze_and_water(s);weather_beams(s,center)
    c=bpy.data.collections.new("R255b | WSW clearing - storm fronts");s.collection.children.link(c)
    # A broad rectangular cloud opening is reflected by existing glazing; no facade materials are changed.
    rl=bpy.data.lights.new("R255b | south sky break - golden return","AREA");rl.shape="RECTANGLE";rl.size=48.;rl.size_y=10.;rl.energy=123000.;rl.color=(1.,.66,.25)
    ro=bpy.data.objects.new(rl.name,rl);c.objects.link(ro);ro.location=center+Vector((-100.,-230.,52.));ro.rotation_euler=(center-ro.location).to_track_quat("-Z","Y").to_euler()
    blue=bpy.data.lights.new("R255b | cool opening beyond the receding squall","AREA");blue.shape="RECTANGLE";blue.size=128.;blue.size_y=65.;blue.energy=270000.;blue.color=(.20,.40,1.)
    bo=bpy.data.objects.new(blue.name,blue);c.objects.link(bo);bo.location=(139.,-145.,67.);bo.rotation_euler=(Vector((44.,-29.,13.))-bo.location).to_track_quat("-Z","Y").to_euler()
    bounded_shafts(c,cams[0],[(.29,.81,187.,181.,16.5,2.45,.033),(.48,.91,226.,164.,10.,1.25,.020),(.62,.23,184.,142.,17.,2.75,.023)])
    bounded_shafts(c,cams[1],[(.22,.77,170.,135.,14.,2.05,.023),(.25,.62,190.,105.,9.,1.15,.012)])
    # Extents are in metres along camera-right/line of sight/height. Tall forms are allowed to extend off frame.
    bank(c,cams[0],1,"north overhead anvil",1300,115,201,(1150,355,148),"rear",.30)
    bank(c,cams[0],2,"far broken banks behind Somerset",1690,-185,180,(1000,320,102),"rear",.62)
    bank(c,cams[0],3,"rain fringe rolling out to the east",970,170,114,(628,218,74),"front",.28)
    bank(c,cams[1],4,"clearing west-northwest shelf",1010,-68,224,(1215,340,160),"rear",.50)
    bank(c,cams[1],5,"low returning scud over the wet reach",1240,-155,174,(1120,295,107),"front",.32)
    s.use_nodes=True
    gl=next(n for n in s.node_tree.nodes if n.type=="GLARE")
    gl.glare_type="FOG_GLOW";gl.quality="HIGH";gl.threshold=1.26;gl.mix=-.49;gl.size=8
    s.render.use_compositing=True;s.render.use_sequencer=False;s.render.film_transparent=False
    s.render.resolution_x=1600;s.render.resolution_y=900;s.render.resolution_percentage=100
    s.render.pixel_aspect_x=1.;s.render.pixel_aspect_y=1.;s.render.use_border=False
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB";s.render.image_settings.color_depth="8"
    s.render.image_settings.compression=22
    s.view_settings.view_transform="AgX";s.view_settings.look="AgX - Medium High Contrast";s.view_settings.exposure=.08
    gpu(s);s.cycles.samples=64;s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True
    s.cycles.volume_bounces=2;s.cycles.volume_step_rate=1.8;s.cycles.volume_max_steps=180;s.cycles.seed=255
    s.render.filepath="//../renders/r255b_dramatic_20261219/"+FILES[0]
    s.view_layers[0].update(); assert arch0==architecture(s), (arch0,architecture(s))
    s["R255b_arch_fingerprint"]=json.dumps(arch0)
    s["R255b_sun_elevation_deg"]=13.3;s["R255b_notes"]="Five illuminated multi-scale 3D storm banks and finite post-rain aerosol shafts. Source water mesh, paving, facade and trees unchanged; local tide slope/roughness adjusted if independently linked."
    if MODE=="final":
        bpy.context.preferences.filepaths.save_version=0
        ans=bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),check_existing=False)
        assert "FINISHED" in ans and TARGET.is_file();info("SAVED",str(TARGET))
    else:
        s.render.resolution_percentage=48;s.cycles.samples=18;s.cycles.volume_step_rate=2.3;s.cycles.volume_max_steps=138
    for i,(cam,fn) in enumerate(zip(cams,FILES)):
        s.camera=cam;s.render.filepath=str(OUT/(("preview_" if MODE=="preview" else "")+fn))
        info("START_FRAME",{"mode":MODE,"camera":cam.name,"samples":s.cycles.samples,"percent":s.render.resolution_percentage})
        ans=bpy.ops.render.render(write_still=True,scene=s.name)
        assert "FINISHED" in ans and Path(s.render.filepath).stat().st_size>4096
        info("WRITTEN",str(s.render.filepath))
    info("END",MODE)
if MODE=="verify":check_saved()
else:build()

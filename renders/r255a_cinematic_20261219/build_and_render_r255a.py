"""R255a: low WSW sun after rain. Run from the R253 source in Blender 4.3.2.
-- preview renders proofs; -- final saves the sibling blend and renders the two full stills.
All visible cloud mass is participating 3D volume. No sky plates, pixel overlays or painted rays.
"""
from pathlib import Path
import hashlib, json, math, sys, time
import bpy
from mathutils import Vector

ROOT = Path(r"D:\modeling\KCL_Riverfront_20261214")
SRC = ROOT/"versions/KCL_Riverfront_dotR253_AfternoonSunGodRays.blend"
OUT = ROOT/"versions/KCL_Riverfront_dotR255a_GoldenHourCinematic.blend"
D = ROOT/"renders/r255a_cinematic_20261219"
MODE = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "final"
assert MODE in {"preview", "final", "coverage"} and Path(bpy.data.filepath).resolve() == SRC.resolve()
assert bpy.app.version[:3] == (4,3,2)
assert D.is_dir()
s = bpy.data.scenes["R253 | Afternoon After Rain - God Rays"]
river, embank = (s.objects[n] for n in ("CAM_R253_River_85mm_GodRays","CAM_R253_Embankment_50mm_GodRays"))
assert abs(river.data.lens-85)<.001 and abs(embank.data.lens-50)<.001
s.name = "R255a | Golden Hour After Rain - Cinematic"
for w in bpy.context.window_manager.windows: w.scene = s
assert bpy.context.scene == s
s.camera = river

class Field:
    def __init__(self, tree): self.tree=tree
    def n(self, typ, label=None):
        node=self.tree.nodes.new(typ)
        if label: node.label=label;node.name=label
        return node
    def wire(self, arg, dst):
        if isinstance(arg,bpy.types.NodeSocket): self.tree.links.new(arg,dst)
        else: dst.default_value=arg
    def math(self,op,a,b=None):
        n=self.n("ShaderNodeMath");n.operation=op
        self.wire(a,n.inputs[0])
        if b is not None: self.wire(b,n.inputs[1])
        return n.outputs[0]
    def vec(self,op,a,b):
        n=self.n("ShaderNodeVectorMath");n.operation=op
        self.wire(a,n.inputs[0]);self.wire(b,n.inputs[1])
        return n.outputs["Value" if op=="DOT_PRODUCT" else "Vector"]
    def sep(self,p):
        n=self.n("ShaderNodeSeparateXYZ");self.wire(p,n.inputs[0]);return tuple(n.outputs)
    def remap(self,value,a,b,c,d,label=None):
        n=self.n("ShaderNodeMapRange",label);n.interpolation_type="SMOOTHERSTEP";n.clamp=True
        for sock,val in zip(n.inputs[:5],(value,a,b,c,d)): self.wire(val,sock)
        return n.outputs[0]
    def noise(self,p,scale,detail,roughness,distortion=0,label=None):
        n=self.n("ShaderNodeTexNoise",label)
        self.wire(p,n.inputs["Vector"])
        for k,v in (("Scale",scale),("Detail",detail),("Roughness",roughness),("Distortion",distortion)):n.inputs[k].default_value=v
        return n.outputs["Fac"]
    def color(self,f,a,b,label):
        n=self.n("ShaderNodeMixRGB",label)
        for sock,v in zip(n.inputs,(f,a,b)):self.wire(v,sock)
        return n.outputs[0]
    def add(self,a,b): return self.math("ADD",a,b)
    def sub(self,a,b): return self.math("SUBTRACT",a,b)
    def mul(self,a,b): return self.math("MULTIPLY",a,b)
    def centered(self,x): return self.sub(x,.5)
    def layout(self):
        # Topological columns keep the procedural material legible in the node editor.
        cache={}
        def col(n):
            if n.name not in cache: cache[n.name]=1+max((col(i.links[0].from_node) for i in n.inputs if i.is_linked),default=-1)
            return cache[n.name]
        used={}
        for n in self.tree.nodes:
            c=col(n);r=used.get(c,0);n.location=(c*215,-r*230);used[c]=r+1

sky=s.world.copy();sky.name="R255a | cool upper vault, champagne at the western break"
s.world=sky;sky.use_nodes=True;sky.node_tree.nodes.clear()
f=Field(sky.node_tree);tc=f.n("ShaderNodeTexCoord","Direction at infinity").outputs["Generated"]
_,_,zz=f.sep(tc)
elev=math.radians(15.0);az=math.radians(201.0)
sunward=Vector((math.cos(az)*math.cos(elev),math.sin(az)*math.cos(elev),math.sin(elev)))
sundot=f.vec("DOT_PRODUCT",tc,sunward)
grad=f.remap(zz,.01,.215,0,1,"Pearl horizon to clear upper sky")
vault=f.color(grad,(.735,.757,.779,1),(.13,.245,.44,1),"Rain-cleared blue vault")
glow=f.remap(sundot,.76,.99,0,.83,"West-southwest aureole")
vault=f.color(glow,vault,(1.47,1.14,.77,1),"Aureole outside the cameras, visible to all rays")
# Faint distant streaking keeps the breaks from becoming a solid backplate.
wh=f.vec("MULTIPLY",tc,(3.8,4.6,21.0))
veil=f.remap(f.noise(wh,1.8,3,.56,.12),.43,.69,0,.12)
vault=f.color(veil,vault,(.77,.79,.82,1),"Thin high veil")
bg=f.n("ShaderNodeBackground","Atmospheric daylight");f.wire(vault,bg.inputs["Color"]);bg.inputs["Strength"].default_value=.98
wo=f.n("ShaderNodeOutputWorld");f.wire(bg.outputs[0],wo.inputs["Surface"]);f.layout()

sun=s.objects["KCL | SW | broad cloud opening"]
sun.rotation_euler=(-sunward).to_track_quat("-Z","Y").to_euler()
sun.data.color=(1,.738,.462);sun.data.energy=12.8;sun.data.angle=math.radians(.65)
sun["R255a elevation deg"]=15.0;sun["R255a azimuth from +X deg"]=201.0
gobo=s.objects["R253_Cloud_Gobo"]
# Move the shadow caster onto the actual ray to the waterfront, instead of leaving its
# old 24-degree projected pool off the subject. Camera and glossy rays never see the gobo.
focus=Vector((-8.0,-53.0,12.0));gobo.location=focus+sunward*490
gobo.rotation_euler=sunward.to_track_quat("Z","Y").to_euler()
gobo.visible_camera=False;gobo.visible_glossy=False;gobo.visible_shadow=True
gm=gobo.data.materials[0]
gm.node_tree.nodes.clear();g=Field(gm.node_tree)
guv=g.n("ShaderNodeTexCoord","Up-sun opening").outputs["Generated"]
gu=g.vec("MULTIPLY",guv,(2.8,1.2,1.0))
coarse=g.noise(gu,1.7,3.5,.61,.46,"Patchy WSW cloud shadow")
wave=g.n("ShaderNodeTexWave","Split shafts through the break");wave.wave_type="BANDS";wave.bands_direction="X"
g.wire(gu,wave.inputs["Vector"]);wave.inputs["Scale"].default_value=1.68;wave.inputs["Distortion"].default_value=5.7
wave.inputs["Detail"].default_value=3;wave.inputs["Detail Scale"].default_value=1.7
shadow=g.remap(g.add(coarse,g.mul(g.centered(wave.outputs["Fac"]),.37)),.35,.70,.012,.55)
transparent=g.n("ShaderNodeBsdfTransparent");opaque=g.n("ShaderNodeBsdfDiffuse");opaque.inputs["Color"].default_value=(.06,.065,.07,1)
mix=g.n("ShaderNodeMixShader","No black stage stripes")
g.wire(shadow,mix.inputs[0]);g.wire(transparent.outputs[0],mix.inputs[1]);g.wire(opaque.outputs[0],mix.inputs[2])
go=g.n("ShaderNodeOutputMaterial");g.wire(mix.outputs[0],go.inputs["Surface"]);g.layout()
gobo.visible_diffuse=False;gobo.visible_transmission=False
vol=s.objects["R253_Tyndall_Volume_Box"].data.materials[0]
scatter=next(n for n in vol.node_tree.nodes if n.type=="VOLUME_SCATTER")
scatter.inputs["Density"].default_value=.00060;scatter.inputs["Anisotropy"].default_value=.66
scatter.inputs["Color"].default_value=(.91,.94,.99,1)
# Clear the near portion of both lenses. Suspended droplets build deeper inland and in the
# higher illuminated layer; direct low-sun shadow rays still cut the haze into real shafts.
ff=Field(vol.node_tree);pos=ff.n("ShaderNodeNewGeometry","World height in mist").outputs["Position"]
_,_,height=ff.sep(pos);aerial=ff.remap(height,2.,48.,.00026,.00094)
# Two short, material-space pockets of residual mist run along the actual WSW rays.
# Local support prevents a horizontal beam from traversing the whole photograph.
hz=Vector((sunward.y,-sunward.x,0)).normalized()
vz=hz.cross(sunward).normalized()
def lit_pocket(centre,width,depth,length):
    rp=ff.vec("SUBTRACT",pos,centre)
    h=ff.math("DIVIDE",ff.vec("DOT_PRODUCT",rp,hz),width)
    v=ff.math("DIVIDE",ff.vec("DOT_PRODUCT",rp,vz),depth)
    r2=ff.add(ff.mul(h,h),ff.mul(v,v))
    along=ff.math("ABSOLUTE",ff.vec("DOT_PRODUCT",rp,sunward))
    return ff.mul(ff.remap(r2,.16,1.45,1,0),ff.remap(along,length*.42,length,1,0))
pocket=ff.add(ff.mul(lit_pocket((-34,-36,42),24,6.2,75),.00116),
              ff.mul(lit_pocket((-112,-47,36),17,4.4,68),.00078))
ff.wire(ff.add(ff.mul(aerial,.85),pocket),scatter.inputs["Density"]);ff.layout()
# More depth at the back of the river, very little veil at camera height.
col=bpy.data.collections.new("R255a | layered clearing storm front");s.collection.children.link(col)

def bank(camera,dist,shift,alt,dims,seed,far=False,kind="north"):
    q=camera.matrix_world.to_quaternion();forward=q@Vector((0,0,-1));forward.z=0;forward.normalize()
    right=Vector((forward.y,-forward.x,0))
    loc=camera.matrix_world.translation+dist*forward+shift*right;loc.z=alt
    width,depth,height=dims;X,Y,Z=(v/2 for v in dims)
    verts=[(-X,-Y,-Z),(X,-Y,-Z),(X,Y,-Z),(-X,Y,-Z),(-X,-Y,Z),(X,-Y,Z),(X,Y,Z),(-X,Y,Z)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    name="R255a | "+kind+(" distant wisps" if far else " clearing stratocumulus shelf")
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.location=loc
    ob.rotation_euler.z=math.atan2(right.y,right.x);ob.display_type="WIRE"
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.node_tree.nodes.clear()
    ob.data.materials.append(mat)
    f=Field(mat.node_tree);uv=f.n("ShaderNodeTexCoord","Bank coordinates").outputs["Generated"]
    x,y,z=f.sep(uv)
    fixed=f.vec("ADD",f.vec("MULTIPLY",uv,(width/233,depth/228,.49)),(seed*1.91,seed*.81,1.32))
    pore=f.vec("ADD",f.vec("MULTIPLY",uv,(width/82,depth/92,height/65)),(seed*.55,seed*1.43,.87))
    syn=f.noise(fixed,1.0,3.7,.59,.45,"Advected weather cells")
    relief=f.noise(pore,1.17,4.0,.56,.28,"Convective billows")
    crumbs=f.noise(pore,3.95,2.7,.59,.14,"Ragged fine-scale edge")
    heightmap=f.noise(f.vec("ADD",fixed,(2.8,8.1,1.0)),1.18,3,.54,.22,"Base altitude across the front")
    base=f.add(.16 if not far else .24, f.add(f.mul(f.centered(heightmap),.72),f.mul(f.centered(relief),.27)))
    crown=f.add(.77 if not far else .69, f.add(f.mul(f.centered(syn),.77),f.mul(f.centered(relief),.36)))
    rr=f.sub(z,base);ss=f.sub(crown,z)
    skin=f.mul(f.remap(rr,-.028,.115,0,1),f.remap(ss,-.041,.18,0,1))
    # Vary occupancy in x/y and in 3D; no radial clamp, packed ellipsoids, or constant ceiling.
    score=f.add(syn,f.add(f.mul(f.centered(relief),.61),f.mul(f.centered(crumbs),.30)))
    core=f.remap(score,(.478 if not far else .50) if kind=="north" else (.452 if not far else .464),(.596 if not far else .627) if kind=="north" else (.575 if not far else .591),0,1,"Cell cores with open interstices")
    # A real erosion channel through both depth layers lets sight lines and reflections reach
    # the same pearl sky. Its meandering edge is not a painted mask in screen space.
    # A physical wedge through the front. Both depth bands share the same world-space
    # radial break so the distant shelf cannot fill every gap in the near shelf.
    gp=f.n("ShaderNodeNewGeometry","World coordinates in bank").outputs["Position"]
    rp=f.vec("SUBTRACT",gp,camera.matrix_world.translation)
    radial=f.vec("DOT_PRODUCT",rp,forward);across=f.math("DIVIDE",f.vec("DOT_PRODUCT",rp,right),radial)
    elevs=f.math("DIVIDE",f.sep(rp)[2],radial)
    scallop_noise=f.noise(f.vec("MULTIPLY",rp,(.010,.009,.014)),1.,3.3,.6,.33,"Wind-toothed margins")
    gx=.051 if kind=="north" else .092
    wav=f.mul(f.centered(scallop_noise),.036 if kind=="north" else .059)
    edge=f.add(gx,f.add(f.mul(f.sub(elevs,.125),.80),wav))
    half=.063 if kind=="north" else .047
    fissure=f.remap(f.math("ABSOLUTE",f.sub(across,edge)),half,half*1.57,0,1,"Aligned break through the physical storm front")
    # Fade physical boundaries before the mesh ends; no hard faces can print.
    margin=f.mul(f.remap(x,0,.105,0,1),f.remap(x,.89,1,1,0))
    ends=f.mul(f.remap(y,0,.18,0,1),f.remap(y,.78,1,1,0))
    caps=f.mul(f.remap(z,0,.08,0,1),f.remap(z,.88,1,1,0))
    density=f.mul(f.mul(f.mul(f.mul(core,skin),fissure),f.mul(margin,f.mul(ends,caps))),(.034 if not far else .0095) if kind=="north" else (.033 if not far else .014))
    color=f.color(f.remap(z,.26,.79,0,1),(.285,.405,.59,1),(.992,.979,.925,1),"Cool wet underside / neutral droplets above")
    # Sample the next 55 m toward the real SUN. Only edges with thinner upstream cells
    # get the nearly neutral high albedo of lit droplets; this is not emission.
    delta=(sunward.dot(right)*55/233,sunward.dot(forward)*55/228,sunward.z*55/height*.49)
    ahead=f.noise(f.vec("ADD",fixed,delta),1.,3.7,.59,.45)
    flank=f.remap(f.sub(syn,ahead),.008,.14,0,1)
    skim=f.mul(flank,f.remap(score,.53,.68,1,0))
    lee=f.mul(f.remap(f.sub(ahead,syn),.012,.14,0,.36),f.remap(z,.24,.77,1,.12))
    color=f.color(lee,color,(.29,.42,.59,1),"Cool self-shadow in recessed folds")
    color=f.color(skim,color,(.995,.959,.855,1),"Pale light on exposed up-sun scallops")
    pv=f.n("ShaderNodeVolumePrincipled","Suspended water droplets")
    f.wire(density,pv.inputs["Density"]);f.wire(color,pv.inputs["Color"])
    pv.inputs["Anisotropy"].default_value=.54 if not far else .47
    # A small density-weighted single-scatter compensation for thin, exposed flanks.
    # It vanishes in clear air and in opaque cores; it adds no cards or screen-space grades.
    shoulder=f.remap(score,.507,.65,1,0)
    lit=f.mul(flank,shoulder)
    # The sculpted break itself also has an exposed flank. Use its physical, sun-facing
    # side only; make the subtle silver/champagne lining flutter with the small eddies.
    signed=f.mul(f.sub(across,edge),-1. if sunward.dot(right)>0 else 1.)
    band=f.mul(f.remap(signed,half*1.02,half*1.24,0,1),f.remap(signed,half*1.25,half*1.82,1,0))
    mottling=f.mul(f.remap(crumbs,.45,.62,.018,.95),f.remap(relief,.45,.58,.15,1))
    crown_edge=f.mul(flank,f.remap(ss,.016,.185,1,0))
    recovered=f.add(f.mul(lit,.88),f.add(f.mul(f.mul(band,mottling),.72),f.mul(crown_edge,.33)))
    pv.inputs["Emission Color"].default_value=(1.0,.748,.435,1)
    f.wire(f.mul(density,recovered),pv.inputs["Emission Strength"])
    target=f.n("ShaderNodeOutputMaterial");f.wire(pv.outputs["Volume"],target.inputs["Volume"]);f.layout()
    return ob

bank(river,1320,-20,158,(1260,485,224),2.7)
bank(river,1940,-16,212,(1840,494,205),8.3,True)
bank(embank,1305,0,231,(1840,535,378),6.6,kind="west")
bank(embank,1940,0,394,(2680,480,392),10.8,True,kind="west")

# Preserve the existing spatial water normals and wet paving; their reflected view sees the
# same cloud geometry and low warm sun as the camera, not a second reflection-only sky.
water=bpy.data.materials["KCL | Thames | tidal silt and chop"]
assert water.use_nodes and any(n.type=="OUTPUT_MATERIAL" for n in water.node_tree.nodes)
for key,far_value in (("Wet | Normal response 2",.302),("Wet | Normal response 3",.072)):
    water.node_tree.nodes[key].inputs["To Max"].default_value=far_value
wg=water.node_tree.nodes["Wet | Wind gloss"];wg.inputs["To Min"].default_value=.053;wg.inputs["To Max"].default_value=.149
river_air=bpy.data.materials["After rain • altitude graded aerial diffusion"].node_tree
haze=next(n for n in river_air.nodes if n.type=="MAP_RANGE" and abs(n.inputs["To Min"].default_value-.00058)<.00001)
haze.inputs["To Min"].default_value=.00034
glare=next(n for n in s.node_tree.nodes if n.type=="GLARE")
glare.glare_type="FOG_GLOW";glare.threshold=1.7;glare.mix=-.92;glare.size=7

prefs=bpy.context.preferences.addons["cycles"].preferences
chosen=[]
for backend in ("OPTIX","CUDA"):
    try: prefs.compute_device_type=backend
    except TypeError: continue
    prefs.refresh_devices()
    chosen=[d for d in prefs.devices if d.type==backend]
    if chosen: break
if not chosen: raise RuntimeError("No Cycles OptiX/CUDA GPU; refusing CPU fallback")
for d in prefs.devices: d.use=(d in chosen)
print("R255A_GPU",backend,[(d.name,d.type,d.use) for d in prefs.devices],flush=True)
s.render.engine="CYCLES";s.cycles.device="GPU";s.cycles.samples=64
s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=False;s.cycles.time_limit=0
s.cycles.volume_bounces=2;s.cycles.volume_step_rate=.93;s.cycles.volume_max_steps=384
s.cycles.max_bounces=max(7,s.cycles.max_bounces);s.cycles.seed=255
s.render.resolution_x=1600;s.render.resolution_y=900;s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB";s.render.image_settings.color_depth="8"
s.render.film_transparent=False;s.render.use_compositing=True;s.render.use_border=False
s.view_settings.view_transform="AgX";s.view_settings.look="AgX - Medium High Contrast";s.view_settings.exposure=.16
names=("01_River_85mm_GoldenCinematic.png","02_Embankment_50mm_GoldenCinematic.png")
s.camera=river;s.render.filepath=str(D/names[0])
bpy.context.preferences.filepaths.save_version=0
if MODE=="coverage":
    audit_script=D/"check_cloud_cover.py"
    exec(compile(audit_script.read_bytes(),str(audit_script),"exec"),{"__name__":"__main__"})
else:
    if MODE=="final":
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT),check_existing=False,relative_remap=True)
        assert Path(bpy.data.filepath).resolve()==OUT.resolve() and OUT.stat().st_size>0
        print("R255A_SAVED",OUT,OUT.stat().st_size,flush=True)
    else:
        s.cycles.samples=12;s.render.resolution_percentage=38
        names=("proof_river.png","proof_embankment.png")
    for cam,name in zip((river,embank),names):
        s.camera=cam;s.render.filepath=str(D/name)
        t=time.monotonic()
        bpy.ops.render.render(write_still=True,scene=s.name)
        assert (D/name).is_file() and (D/name).stat().st_size>0
        print("R255A_RENDERED",name,round(time.monotonic()-t,2),flush=True)
    print("R255A_PASS",MODE,flush=True)

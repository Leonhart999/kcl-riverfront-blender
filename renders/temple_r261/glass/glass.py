"""Non-destructive golden-light study. Use R261 as input. No geometry or camera edits."""
from pathlib import Path
import os, math, time, sys, bpy, ctypes
assert bpy.app.background
wd=Path(__file__).resolve().parent
source=Path(bpy.data.filepath)
assert source.name=='KCL_Riverfront_dotR261_Golden.blend'
if os.name=='nt':
    k32=ctypes.WinDLL('kernel32',use_last_error=True)
    k32.GetCurrentProcess.restype=ctypes.c_void_p
    pid=ctypes.c_void_p(k32.GetCurrentProcess())
    if not k32.SetPriorityClass(pid,0x40):raise ctypes.WinError(ctypes.get_last_error())
    print('PRIORITY',k32.GetPriorityClass(pid),flush=True)
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use=(d.type=='OPTIX' and '4090' in d.name)
    print('DEVICE',d.type,d.name,d.use)
assert any(d.use for d in prefs.devices)
assert s.cycles.device=='GPU' and s.cycles.samples==32 and not s.cycles.use_adaptive_sampling
assert s.render.use_compositing and s.render.resolution_percentage==100
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and s.render.image_settings.color_depth=='16'
from mathutils import Vector
from collections import Counter,defaultdict
D=bpy.data
s.render.threads_mode='FIXED';s.render.threads=4

def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
class Shader:
    def __init__(self,m):
        self.t=m.node_tree;self.m=m;self.i=0;self.x=0
        if m!=s.world:
            self.shader=bs(m)
            self.x=self.shader.location.x-2080
    def new(self,id,label=''):
        n=self.t.nodes.new('ShaderNode'+id)
        n.location=(self.x+(self.i//6)*208,-980-300*(self.i%6));self.i+=1
        if label:n.label=label
        return n
    def put(self,n,ix,b):
        a=n.inputs[ix]
        if isinstance(b,bpy.types.NodeSocket):self.t.links.new(b,a)
        else:
            if a.type=='RGBA' and len(b)==3:b=(*b,1)
            a.default_value=b
        return n
    def old(self,id):
        a=self.shader.inputs[id]
        if a.is_linked:return a.links[0].from_socket
        return tuple(a.default_value) if a.type=='RGBA' else a.default_value
    def set(self,ix,v):self.put(self.shader,ix,v)
    def math(self,op,a,b=0.):
        n=self.new('Math');n.operation=op;self.put(n,0,a);self.put(n,1,b)
        return n.outputs[0]
    def vec(self,op,a,b=None):
        n=self.new('VectorMath');n.operation=op;self.put(n,0,a)
        if b!=None:self.put(n,3 if op=='SCALE' else 1,b)
        return n.outputs[1 if op in ('DOT_PRODUCT','LENGTH') else 0]
    def mix(self,w,a,b,mode='MIX',label=''):
        n=self.new('MixRGB',label);n.blend_type=mode
        for i,j in enumerate([w,a,b]):self.put(n,i,j)
        return n.outputs[0]
    def span(self,val,a,b,c,d,label=''):
        n=self.new('MapRange',label);n.clamp=True
        for i,j in enumerate([val,a,b,c,d]):self.put(n,i,j)
        return n.outputs[0]
    def noise(self,p,k,d=3,label=''):
        n=self.new('TexNoise',label)
        self.put(n,0,p);self.put(n,'Scale',k);self.put(n,'Detail',d)
        return n.outputs[0]
    def mul(self,a,b):return self.math('MULTIPLY',a,b)
    def add(self,a,b):return self.math('ADD',a,b)
    def split(self,p):return self.put(self.new('SeparateXYZ'),0,p).outputs
    def combine(self,x,y,z):
        n=self.new('CombineXYZ')
        for i,t in enumerate([x,y,z]):self.put(n,i,t)
        return n.outputs[0]
    def bump(self,height,strength,dist,radius=0):
        a=self.shader.inputs['Normal']
        base=a.links[0].from_socket if a.is_linked else None
        if radius:
            n=self.new('Bevel','Soft arrises');n.samples=3;self.put(n,'Radius',radius)
            if base:self.put(n,'Normal',base)
            base=n.outputs[0]
        n=self.new('Bump','Surface relief')
        if base:self.put(n,'Normal',base)
        self.put(n,'Height',height);self.put(n,'Strength',strength);self.put(n,'Distance',dist)
        self.set('Normal',n.outputs[0])

# Glossy closure for the outer sheet of glass. Leave the interior and the lead pattern underneath.
settings={
    'rooms': (10.31,.035,.074,.023,(.79,.916,1.0)),
    'lancets': (10.5,.045,.087,.018,(.72,.886,1.0)),
    'rose': (3.1,.066,.101,.024,(.80,.926,1.0)),
    'roof': (6.6,.048,.097,.014,(.845,.954,1.0)),
}
def front_sheet(m,key):
    gain,lo,hi,scatter,tint=settings[key]
    t=Shader(m)
    t.x=max(n.location.x for n in t.t.nodes)+260
    out=next(n for n in t.t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    before=out.inputs['Surface'].links[0].from_socket
    geo=t.new('NewGeometry','Glass surface in world coordinates').outputs
    pos=geo['Position'];normal=geo['Normal']
    frame=t.vec('NORMALIZE',t.vec('CROSS_PRODUCT',(0.,0.,1.),normal))
    up=t.vec('CROSS_PRODUCT',normal,frame)
    old=t.shader.inputs['Normal']
    n=old.links[0].from_socket if old.is_linked else normal
    if key=='rooms':
        # The integer UV component is a stable room ID. Sash lights have tiny differences in tilt.
        uv=t.new('UVMap','Original chamber ID and window UV');uv.uv_map='R261 rooms'
        x,y,_=t.split(uv.outputs[0])
        cell=t.vec('FLOOR',t.combine(t.mul(x,2),t.mul(y,2),.0))
    elif key in ('lancets','rose'):
        # Phase is the same as the diamond lead came in the original shader.
        a=t.vec('DOT_PRODUCT',pos,frame);z=t.split(pos)[2]
        cell=t.vec('FLOOR',t.vec('SCALE',t.combine(t.add(a,z),t.math('SUBTRACT',a,z),0.),3.3 if key=='rose' else 2.33))
    else:
        cell=t.combine(geo['Random Per Island'],.52,.41)
    seed=t.new('TexWhiteNoise','Stable pane variation')
    t.put(seed,'Vector',cell)
    r,g,h=t.split(seed.outputs['Color'])
    off=t.vec('ADD',t.vec('SCALE',frame,t.span(r,0.,1.,-scatter,scatter)),t.vec('SCALE',up,t.span(g,0.,1.,-scatter,scatter)))
    bent=t.vec('NORMALIZE',t.vec('ADD',n,off))
    fres=t.new('Fresnel','Soda-lime glass | grazing reflection')
    t.put(fres,'IOR',1.52);t.put(fres,'Normal',bent)
    F=fres.outputs[0]
    # Monotonic remap for the two faces of a sheet and cinematic visibility, bounded by unity.
    strength=t.span(h,0.,1.,gain*.8,gain*1.21)
    numerator=t.mul(F,strength)
    weight=t.math('DIVIDE',numerator,t.add(numerator,t.math('SUBTRACT',1.,F)))
    rough=t.span(g,.1,.89,lo,hi,'Glass polish')
    if key in ('lancets','rose'):
        col=t.shader.inputs['Emission Color'].links[0].from_node
        if col.type=='MIX_RGB' and col.inputs[0].is_linked:
            lines=col.inputs[0].links[0].from_socket
            weight=t.mul(weight,t.span(lines,.10,.88,1.,.09,'Leave the lead strips dull'))
    if key=='roof':
        rough=t.add(rough,t.span(t.noise(pos,3.32,4),.49,.79,0.,.078,'Dust collecting on skylights'))
        t.set('Coat Weight',.13)
        t.set('Metallic',.04)
    t.set('Specular IOR Level',.045)
    glossy=t.new('BsdfAnisotropic','Ray-traced townscape and cloud reflection')
    t.put(glossy,'Color',tint);t.put(glossy,'Normal',bent);t.put(glossy,'Roughness',rough)
    # For near-vertical lites also blend a faint, view-dependent environment fill
    # into the camera response. This uses the same HDR as the world, and cannot
    # light the room or affect reflections on neighbouring masonry.
    outer=glossy.outputs[0]
    if key!='roof':
        incident=t.vec('SCALE',geo['Incoming'],-1.)
        reflected=t.vec('REFLECT',incident,bent)
        rel=t.split(reflected)[2]
        wt=t.span(rel,-.233,-.074,.14,1.,'Horizon falloff')
        azimuth=next(n for n in s.world.node_tree.nodes if n.label=='Sun azimuth alignment')
        rot=t.new('VectorRotate','Original world orientation');rot.rotation_type='Z_AXIS'
        t.put(rot,'Vector',reflected);t.put(rot,'Angle',azimuth.inputs['Angle'].default_value)
        env=t.new('TexEnvironment','Surround light | photographed sky')
        env.image=next(n.image for n in s.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
        t.put(env,0,rot.outputs[0])
        lobe=t.vec('MINIMUM',env.outputs[0],(1.36,1.56,1.85))
        edge=t.span(r,0.,1.,.58,1.2)
        camray=t.new('LightPath','Camera only').outputs[0]
        extra=t.new('Emission','Filtered environment in glazing')
        t.put(extra,0,t.vec('MULTIPLY',lobe,(.65,.87,1.)))
        t.put(extra,1,t.mul(t.mul(t.mul(wt,edge),camray),{'lancets':.171,'rooms':.142,'rose':.042}[key]))
        combined=t.new('AddShader','Reflected façades and soft sky')
        t.put(combined,0,outer);t.put(combined,1,extra.outputs[0])
        outer=combined.outputs[0]
    mix=t.new('MixShader','R261 | exterior glass over interior')
    t.put(mix,0,weight);t.put(mix,1,before);t.put(mix,2,outer);t.put(out,0,mix.outputs[0])
    for j,v in enumerate([glossy,mix,out]):
        v.location=(t.x+2420+j*250,50-100*j)
    m['R261_glass']=key
    print('GLASS',key,m.name,m.users,flush=True)
mats=[('R261 | Interior mapping | Temple chambers','rooms'),('R261 | Leaded lancets','lancets'),('R261 | Rose | hand blown cobalt & amber','rose'),('R259 | Roof glazing','roof'),('R259 | Roof glazing | sky','roof'),('R260 | Overcast | laminated glass','roof'),('R260 | Skylight | cool grey','roof')]
for name,key in mats:
    m=D.materials.get(name)
    if m and m.users:front_sheet(m,key)
    elif key!='roof':raise ValueError(name)
# Only the actual large arched backing of the principal window. The doorway and stone reveals stay unchanged.
hall=next(o for o in s.objects if o.name.startswith('RCJ16 | 02 '))
arch=next(f for f in hall.data.polygons if f.area>115 and f.area<121 and len(f.vertices)==41 and hall.data.materials[f.material_index].name.endswith('Cavity · charcoal'))
back=D.materials['R261 | Leaded lancets'].copy()
back.name='R261 | Upper tracery | recessed glass'
bs(back).inputs['Emission Strength'].default_value=.225
hall.data.materials.append(back);arch.material_index=len(hall.data.materials)-1
print('ARCH',arch.index,arch.area,flush=True)
s['R261 glazing']='Golden lighting | view-dependent glass | room, lancet, rose and roof'
s.render.filepath='//../renders/temple_r261/glass/sequence/R261_Glass_'
s.frame_set(535)
s.render.use_persistent_data=False
mode,*keys=sys.argv[sys.argv.index('--')+1:]
assert mode in ('proof','final')
if mode=='proof':
    s.cycles.samples=10
    s.render.resolution_percentage=66
else:
    out=source.with_name('KCL_Riverfront_dotR261_Golden_Glass.blend')
    assert not out.exists(),out
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
for key in keys:
    k=int(key)
    assert 150<=k<=261
    s.frame_set(k+301)
    path=wd/('proof2' if mode=='proof' else mode)/f'R261_Glass_{k/30:.1f}s.png'
    path.parent.mkdir(exist_ok=True,parents=True)
    s.render.filepath=str(path)
    print('START',k,s.frame_current,s.cycles.device,s.cycles.samples,flush=True)
    start=time.monotonic()
    bpy.ops.render.render(write_still=True)
    print('DONE',k,round(time.monotonic()-start,1),flush=True)


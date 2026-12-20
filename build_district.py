"""R256 | Assemble an independent aerial scene in a copy of R255a2, Blender 4.3."""
from pathlib import Path
from math import cos, sin, pi, radians
import sys, json, zipfile, random
import bpy, bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from district_base import include
OUT=ROOT/'renders/topdown_20261219'
CACHE=ROOT/'versions'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=bpy.context.scene
scene=bpy.data.scenes.new('R256 | London - both banks - north up')
bpy.context.window.scene=scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
folders={}

def collection(label):
    if label not in folders:
        col=bpy.data.collections.new('R256 | '+label);scene.collection.children.link(col);folders[label]=col
    return folders[label]

# 旧街区的修整仅应用于 R256 副本，不修改链接到 R255a2 场景的原对象。
slips='Strand.11 | 01 • Invisible closing slips'
outer_flags='R16 Clement | outer_flags'

def district_copy(o):
    if o.name not in (slips,outer_flags):return o
    local=o.copy();local.data=o.data.copy()
    local.name='R256 | '+o.name
    if o.name==slips:
        # 只收回压住 Aldwych 的北侧封边；在建筑轮廓内截止，保留下方衔接面。
        bm=bmesh.new();bm.from_mesh(local.data)
        cut=[]
        for face in bm.faces:
            if min(v.co.y for v in face.verts)<150 or max(v.co.y for v in face.verts)<211.9:continue
            if max(v.co.x for v in face.verts)<=-124:
                cut.append(face)
            else:
                for v in face.verts:
                    if v.co.y>211.9 and v.co.x<-103:
                        # N11 西墙自 (-123.85,178.7) 延伸至 (-104.48,210.97)。
                        x=v.co.x
                        v.co.y=max(171.,178.7+(x+123.85)*1.78-1.1) if x>=-123.85 else 173.
        bmesh.ops.delete(bm,geom=cut,context='FACES')
        bm.to_mesh(local.data);bm.free()
        print('Trimmed Aldwych apron on R256 copy:',len(cut),'faces removed',flush=True)
    else:
        # 将旧路缘背面延至 Strand 商铺门槛，不动临车道的边线。
        moved=set()
        for face in local.data.polygons:
            if not (298.9<face.center.x<346 and face.center.y<177):continue
            verts=[local.data.vertices[i] for i in face.vertices]
            for v in verts:
                x,y,z=v.co
                if x<300 or v.index in moved or not any(abs(a.co.x-x)<.001 and a.co.y>y+2 for a in verts):continue
                moved.add(v.index)
                if x<=305:back=166.15
                elif x<=322:back=166.15+(x-305)*.052
                else:back=167.03+(x-322)*.079
                v.co.y=back
                v.co.z=max(z+.025,13.62-(x-190)*2.15/155+.045)
    local.data.update()
    return local

for o in source.objects:
    if include(o):
        group=o.users_collection[0].name if o.users_collection else 'Base'
        collection('00 Original | '+group[:40]).objects.link(district_copy(o))

# R255 stores the bridge surface, lights and parapets in the same batches as distant proxies.
for o in source.objects:
    if not o.name.startswith('Context proxy / '):continue
    key=o.name.split(' / ')[1]
    if key not in ('asphalt','paint','paving','lamp','metal','stone','concrete','granite','iron','portland'):continue
    bm=bmesh.new();bm.from_mesh(o.data)
    discard=[]
    for face in bm.faces:
        x,y,z=o.matrix_world @ face.calc_center_median()
        if not (-422<y<11.8 and abs(x+165.5+.09334*(y-11.7))<13.4 and z>10.7):discard.append(face)
    bmesh.ops.delete(bm,geom=discard,context='FACES')
    if bm.faces:
        copy=o.copy();copy.data=o.data.copy();bm.to_mesh(copy.data);copy.name='R256 | Waterloo deck | '+key
        collection('00 Original | Waterloo Bridge deck').objects.link(copy)
    bm.free()

palette={
    'ochre':'e9a137','paving':'949089','quay':'746b61','deck':'91785e','kerb':'b8b0a3','york':'c8beac','lane':'65676b','asphalt':'46494f','cycle':'4d6878',
    'bus_lane':'6e3e38','yellow_line':'d8b343','cobble':'9b9387','plaza_pale':'cfc8bc','plaza_warm':'c4b8a4','soil':'453a30',
    'lamp_glow':'ffe7b8','sig_red':'d63026','sig_green':'2da854',
    'lawn':'658448','pool':'59afb4','iron':'252d36','steel':'8c96a0','bronze':'504a3e','ballast':'4b4648','sleeper':'806b5b','red':'a44231',
    'stone':'d6cfc2','chalk':'e5e0d4','sand':'cfc2aa','concrete':'bcb7ae','ivory':'f1e8da','brick':'8c5242','stock':'b49e80','umber':'6e564e',
    'trim':'cec6b8','glass':'5c7988','pane':'2f404d','azure':'527389','smoke':'384650','skylight':'88a2ae',
    'slate':'4f5761','lead':'707984','zinc':'939899','felt':'5b5d61','gravel':'a29a8f','grey':'737980','roof_pale':'b4afa6','terracotta':'8e5b47','verdigris':'669689',
    'stone_warm':'d8c8ae','stone_dark':'9b9182','granite_dark':'4b4948','render_cream':'e9dfcb',
    'brick_red':'9c4333','brick_dark':'64352c','terracotta_glazed':'b05a3c',
    'slate_dark':'383f47','copper':'8a543c','gold':'c9a34e','shopfront_dark':'262b30','timber_dark':'3d2b20',
    'glass_clear':'7e9aaa','window_warm':'d4b584',
    'trunk':'503e32','leaf0':'355228','leaf1':'4f6e30','leaf2':'6d8540','leaf3':'395e30','leaf4':'5b7a38','leaf5':'7d924a'}

def material(k):
    if k=='river':return bpy.data.materials['KCL | Thames | tidal silt and chop']
    m=bpy.data.materials.new('R256 | '+k);m.use_nodes=True
    nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    rgb=[(i/255)**2.2 for i in bytes.fromhex(palette[k])];m.diffuse_color=(*rgb,1)
    bs.inputs['Base Color'].default_value=(*rgb,1)
    if k in ('lamp_glow','sig_red','sig_green'):
        bs.inputs['Roughness'].default_value=.18
        if 'Emission Color' in bs.inputs:
            bs.inputs['Emission Color'].default_value=(*rgb,1)
            bs.inputs['Emission Strength'].default_value=3.0 if k=='lamp_glow' else 2.2
        return m
    glass=k in ('glass','pane','smoke','azure','skylight','pool','glass_clear','window_warm')
    metal=k in ('bronze','iron','lead','steel','zinc','skylight','verdigris','copper','gold')
    bs.inputs['Roughness'].default_value=.23 if glass else .42 if metal else .72
    bs.inputs['Metallic'].default_value=.48 if metal else .21 if glass else .02
    if k in ('asphalt','lane','bus_lane','cycle'):
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        n_macro=nt.nodes.new('ShaderNodeTexNoise')
        n_macro.inputs['Scale'].default_value=.14;n_macro.inputs['Detail'].default_value=5;n_macro.inputs['Roughness'].default_value=.62
        n_fine=nt.nodes.new('ShaderNodeTexNoise')
        n_fine.inputs['Scale'].default_value=6.5;n_fine.inputs['Detail'].default_value=6
        nt.links.new(geo.outputs['Position'],n_macro.inputs['Vector'])
        nt.links.new(geo.outputs['Position'],n_fine.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        for e,f,pos in zip(ramp.color_ramp.elements,(.72,1.28),(.22,.78)):
            e.position=pos;e.color=(*[min(1.0,i*f) for i in rgb],1)
        nt.links.new(n_macro.outputs['Fac'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
        mr=nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value=.25;mr.inputs['From Max'].default_value=.75
        mr.inputs['To Min'].default_value=.58;mr.inputs['To Max'].default_value=.86
        nt.links.new(n_macro.outputs['Fac'],mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'],bs.inputs['Roughness'])
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.07;bump.inputs['Distance'].default_value=.04
        nt.links.new(n_fine.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        return m
    if k in ('york','plaza_pale','plaza_warm','cobble','kerb'):
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        brick=nt.nodes.new('ShaderNodeTexBrick')
        if k=='cobble':
            brick.inputs['Scale'].default_value=1.8;brick.inputs['Brick Width'].default_value=.26;brick.inputs['Row Height'].default_value=.16;brick.inputs['Mortar Size'].default_value=.018
        elif k=='kerb':
            brick.inputs['Scale'].default_value=.9;brick.inputs['Brick Width'].default_value=.95;brick.inputs['Row Height'].default_value=.35;brick.inputs['Mortar Size'].default_value=.012
        else:
            brick.inputs['Scale'].default_value=.75;brick.inputs['Brick Width'].default_value=.90;brick.inputs['Row Height'].default_value=.62;brick.inputs['Mortar Size'].default_value=.012
        brick.inputs['Color1'].default_value=(*[min(1.0,i*1.06) for i in rgb],1)
        brick.inputs['Color2'].default_value=(*[i*.88 for i in rgb],1)
        brick.inputs['Mortar'].default_value=(*[i*.58 for i in rgb],1)
        nt.links.new(geo.outputs['Position'],brick.inputs['Vector'])
        nt.links.new(brick.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=.78 if k!='cobble' else .68
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.10 if k=='cobble' else .06;bump.inputs['Distance'].default_value=.03
        nt.links.new(brick.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        return m
    if not glass:
        geo=nt.nodes.new('ShaderNodeNewGeometry');geo.location=(-800,120)
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-550,100)
        noise.inputs['Scale'].default_value=.25 if k in ('lawn','paving','soil') else .8
        noise.inputs['Detail'].default_value=4
        nt.links.new(geo.outputs['Position'],noise.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-300,120)
        for e,f,pos in zip(ramp.color_ramp.elements,(.53,1.24),(.19,.81)):
            e.position=pos;e.color=(*[i*f for i in rgb],1)
        nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    return m
mats={k:material(k) for k in [*palette,'river']}

def mesh(label,v,f,ids,keys):
    data=bpy.data.meshes.new(label);data.from_pydata(v,[],f)
    for k in keys:data.materials.append(mats[k])
    data.polygons.foreach_set('material_index',ids)
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0006)
    bm.to_mesh(data);bm.free();data.validate();data.update()
    return data

# Small linked tree assets with lobed irregular crowns and radial timber scaffolds.
def plane_tree(seed):
    R=random.Random(199+seed);v=[];f=[];ids=[]
    def rings(rows,n,idx):
        start=len(v)
        for j,row in enumerate(rows):
            v.extend(row)
            if j:
                for k in range(n):
                    a=start+(j-1)*n+k;b=start+(j-1)*n+(k+1)%n
                    f.append([a,b,b+n,a+n]);ids.append(idx)
    def branch(a,b,r,t):
        rings([[(x+w*cos(k*pi/3),y+w*sin(k*pi/3),z) for k in range(6)] for (x,y,z),w in [(a,r),(b,t)]],6,0)
    branch((0,0,0),(.03,.05,.7),.075,.038)
    for j in range(12):
        theta=2*pi*j/7;d=R.uniform(.41,.69) if j<7 else R.uniform(.05,.42)
        x,y,z=d*cos(theta),d*sin(theta),R.uniform(.53,.7) if j<7 else R.uniform(.7,.81)
        branch((0,0,.24),(x,y,z),.041,.014)
        r=R.uniform(.38,.61);rows=[]
        for m in range(7):
            a=(m/6-.5)*pi;row=[]
            for k in range(9):
                t=k*2*pi/9;w=r*R.uniform(.71,1.22)
                row.append((x+w*cos(a)*cos(t),y+w*cos(a)*sin(t),z+.44*w*sin(a)))
            rows.append(row)
        rings(rows,9,R.choice([1,1,2,2,3]))
    data=mesh('London plane %02d'%seed,v,f,ids,['trunk',*['leaf'+str(seed%2*3+j) for j in range(3)]])
    for f in data.polygons:f.use_smooth=True
    return data

with zipfile.ZipFile(CACHE/'district256.zip') as pack:
    stats=json.loads(pack.read('stats.json'))
    print('Assembling',stats,flush=True)
    for key in pack.namelist():
        if not key.startswith('mesh/'):continue
        name,v,f,ids,materials=json.loads(pack.read(key));data=mesh(name,v,f,ids,materials)
        o=bpy.data.objects.new(name,data);label=name.split(' | ')[0]
        if label in ('10 London','11 Parts'):
            o['OSM ID']=name.split(' | ')[1].split(' ')[0]
            mid=sum((Vector(p) for p in o.bound_box),Vector((0,0,0)))/8
            for pt in data.vertices:pt.co-=mid
            o.location=mid
            label+=' | '+('South Bank' if mid.y<-335 else 'West End' if mid.x<-525 else 'Covent Garden' if mid.x<-185 else 'Strand and Temple')
        collection(label).objects.link(o)
    assets=[plane_tree(j) for j in range(9)]
    for j,(x,y,z,h,r,which,a) in enumerate(json.loads(pack.read('trees.json'))):
        o=bpy.data.objects.new('Plane %04d'%j,assets[which]);o.location=(x,y,z);o.rotation_euler.z=a;o.scale=(r,r,h)
        collection('07 London planes').objects.link(o)

    # Low-poly instanced London street furniture (lamps, traffic signals, bollards)
    def make_lamp_mesh():
        bm=bmesh.new()
        def add_cyl(r1,r2,z0,z1,cx=0,cy=0,n=8,mat_i=0):
            ret=bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=r1,radius2=r2,depth=z1-z0)
            bmesh.ops.translate(bm,verts=ret['verts'],vec=(cx,cy,(z0+z1)/2))
            for v in ret['verts']:
                for f in v.link_faces:f.material_index=mat_i
        add_cyl(.18,.13,0,.95,0,0,8,0)
        add_cyl(.10,.065,.95,6.4,0,0,8,0)
        # Bracket arm reaching +X over carriageway
        ret=bmesh.ops.create_cube(bm,size=1)
        bmesh.ops.scale(bm,verts=ret['verts'],vec=(1.15,.08,.08))
        bmesh.ops.translate(bm,verts=ret['verts'],vec=(.55,0,6.32))
        for v in ret['verts']:
            for f in v.link_faces:f.material_index=0
        # Lantern head + warm glass
        add_cyl(.22,.16,6.05,6.35,1.08,0,6,1)
        add_cyl(.26,.08,6.35,6.52,1.08,0,6,0)
        data=bpy.data.meshes.new('London street lamp');bm.to_mesh(data);bm.free()
        data.materials.append(mats['iron']);data.materials.append(mats['lamp_glow'])
        data.validate();data.update();return data

    def make_signal_mesh():
        bm=bmesh.new()
        ret=bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=8,radius1=.085,radius2=.075,depth=4.1)
        bmesh.ops.translate(bm,verts=ret['verts'],vec=(0,0,2.05))
        for v in ret['verts']:
            for f in v.link_faces:f.material_index=0
        ret=bmesh.ops.create_cube(bm,size=1)
        bmesh.ops.scale(bm,verts=ret['verts'],vec=(.34,.28,1.05))
        bmesh.ops.translate(bm,verts=ret['verts'],vec=(.14,0,3.65))
        for v in ret['verts']:
            for f in v.link_faces:f.material_index=0
        for lz,mi in ((3.95,1),(3.35,2)):
            ret=bmesh.ops.create_cube(bm,size=1)
            bmesh.ops.scale(bm,verts=ret['verts'],vec=(.06,.16,.16))
            bmesh.ops.translate(bm,verts=ret['verts'],vec=(.31,0,lz))
            for v in ret['verts']:
                for f in v.link_faces:f.material_index=mi
        data=bpy.data.meshes.new('London traffic signal');bm.to_mesh(data);bm.free()
        data.materials.append(mats['iron']);data.materials.append(mats['sig_red']);data.materials.append(mats['sig_green'])
        data.validate();data.update();return data

    def make_bollard_mesh():
        bm=bmesh.new()
        ret=bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=8,radius1=.11,radius2=.095,depth=.86)
        bmesh.ops.translate(bm,verts=ret['verts'],vec=(0,0,.43))
        ret2=bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=8,radius1=.115,radius2=.04,depth=.12)
        bmesh.ops.translate(bm,verts=ret2['verts'],vec=(0,0,.92))
        data=bpy.data.meshes.new('London bollard');bm.to_mesh(data);bm.free()
        data.materials.append(mats['iron'])
        data.validate();data.update();return data

    if 'furniture.json' in pack.namelist():
        furn=json.loads(pack.read('furniture.json'))
        lamp_m,sig_m,bol_m=make_lamp_mesh(),make_signal_mesh(),make_bollard_mesh()
        fcol=collection('07 Street furniture')
        for j,(x,y,z,a) in enumerate(furn.get('lamps',[])):
            o=bpy.data.objects.new('Lamp %04d'%j,lamp_m);o.location=(x,y,z);o.rotation_euler.z=a;fcol.objects.link(o)
        for j,(x,y,z,a) in enumerate(furn.get('signals',[])):
            o=bpy.data.objects.new('Signal %04d'%j,sig_m);o.location=(x,y,z);o.rotation_euler.z=a;fcol.objects.link(o)
        for j,(x,y,z) in enumerate(furn.get('bollards',[])):
            o=bpy.data.objects.new('Bollard %04d'%j,bol_m);o.location=(x,y,z);fcol.objects.link(o)

scene['Data']='© OpenStreetMap contributors, ODbL 1.0 | Geofabrik, 2026-12-18 | Environment Agency copyright and/or database right 2022. All rights reserved. OGL v3.'
scene['Scope']='North-up z17 tile window. District-scale approximation. Inferred roof details, facades, boats and vegetation. Not a survey.'
scene['Counts']=json.dumps(stats)
world=bpy.data.worlds.new('R256 | Clear London sky');scene.world=world;world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.68,.79,1,1);bg.inputs[1].default_value=.52
sun=bpy.data.lights.new('R256 | Southwest sun','SUN');sun.energy=3.45;sun.angle=radians(4.2);sun.color=(1,.908,.772)
light=bpy.data.objects.new('R256 | Afternoon',sun);light.rotation_euler=Vector((.62,.59,-1)).to_track_quat('-Z','Y').to_euler();collection('08 Aerial survey').objects.link(light)

def camera(label,at,offset,scale):
    cam=bpy.data.cameras.new(label);cam.type='ORTHO';cam.ortho_scale=scale;cam.clip_end=6000
    o=bpy.data.objects.new(label,cam);collection('08 Aerial survey').objects.link(o)
    o.location=Vector(at)+Vector(offset);o.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    return o

main=camera('R256 | 01 Satellite match',(-265.65787,-24.86983,0),(0,0,1550),1335.33)
main.rotation_euler=(0,0,radians(-23.73))
oblique=camera('R256 | 02 Thames to West End',(-282,27,6),(180,-980,1090),1100)
west=camera('R256 | 03 Charing Cross and Savoy',(-509,-41,5),(145,-800,590),605)
market=camera('R256 | 04 Covent Garden',(-374,318,15),(-120,-750,720),438)
st_strand=camera('R256 | 05 Street Strand and Aldwych',(-155,165,14),(-180,-210,165),185)
st_embank=camera('R256 | 06 Street Victoria Embankment',(-410,-90,4),(155,-195,135),195)
st_covent=camera('R256 | 07 Street Covent Garden Piazza',(-360,315,18),(-135,-175,145),165)
scene.camera=main
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.max_bounces=4;scene.cycles.use_denoising=True
prefs=bpy.context.preferences.addons['cycles'].preferences
for api in ('OPTIX','CUDA'):
    try:prefs.compute_device_type=api
    except TypeError:continue
    prefs.refresh_devices()
    if any(d.type==api for d in prefs.devices):
        for d in prefs.devices:d.use=d.type==api
        scene.cycles.device='GPU';break
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=.2
scene.render.resolution_x=3584;scene.render.resolution_y=2560;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.filepath='//../renders/topdown_20261219/08_London_NorthUp_3584x2560.png'
for window in bpy.context.window_manager.windows:
    window.scene=scene
    for area in window.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.clip_end=6500;space.camera=main;space.overlay.show_overlays=False
            space.shading.type='SOLID';space.shading.color_type='MATERIAL';space.region_3d.view_perspective='CAMERA';space.region_3d.view_camera_zoom=6
bpy.context.view_layer.update()
print('Scene',scene.name,len(scene.objects),flush=True)
if 'preview' not in args and 'check' not in args:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(CACHE/'KCL_Riverfront_dotR256_FullLondon.blend'),compress=True)
if 'check' in args or 'save-only' in args:
    shots=[]
elif 'preview' in args:
    scene.cycles.samples=4;scene.render.resolution_percentage=50
    shots=[(main,'R256_preview.png')]
else:
    shots=[
        (main,'08_London_NorthUp_3584x2560.png'),
        (oblique,'09_London_Oblique.png'),
        (west,'10_CharingCross_Savoy.png'),
        (market,'11_CoventGarden.png'),
        (st_strand,'13_Street_Strand_Aldwych.png'),
        (st_embank,'14_Street_Victoria_Embankment.png'),
        (st_covent,'15_Street_Covent_Garden.png'),
    ]
for cam,name in shots:
    if cam in (st_strand,st_embank,st_covent):
        scene.render.resolution_x=1920;scene.render.resolution_y=1200;scene.cycles.samples=16
    elif cam!=main:
        scene.render.resolution_x=2400;scene.render.resolution_y=1500;scene.cycles.samples=16
    scene.camera=cam;scene.render.filepath=str((CACHE if 'preview' in args else OUT)/name)
    bpy.ops.render.render(scene=scene.name,write_still=True)
    print('Rendered',name,flush=True)

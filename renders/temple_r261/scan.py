import bpy, math, json, sys, collections
from mathutils import Vector
from pathlib import Path
D=bpy.data;s=bpy.context.scene
p=Path(__file__).parent
s.frame_set(535)
def fmt(v):
 try:return [round(float(a),5) for a in v]
 except:return v if type(v) in (int,str,bool) else str(v)[:50]
def nodes(t):
 for a in t.nodes:
    print(a.name, a.label, a.operation if hasattr(a,'operation') else '', ' '.join(b.name+'='+str(b.links[0].from_node.name if b.links else fmt(b.default_value)) for b in a.inputs if b.enabled and (b.is_linked or hasattr(b,'default_value')) and (a.type!='BSDF_PRINCIPLED' or b.is_linked or b.name in ['Roughness','Metallic','Base Color'])))
print('CAM',s.camera.data.dof.focus_distance,s.camera.data.dof.aperture_fstop,s.camera.data.dof.focus_object,s.view_settings.look,s.view_settings.exposure)
print('WORLD');nodes(s.world.node_tree);print('COMP');nodes(s.node_tree)
for o in s.objects:
 if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render:print('SUN',o.name,fmt(o.matrix_world.to_quaternion()@Vector((0,0,1))),o.data.energy,o.data.angle,fmt(o.data.color),o.data.use_nodes)
 if o.name.startswith('Pack |') and not o.hide_render:print('PACK',o.name,fmt(o.location),fmt(o.dimensions),o.active_material.name if o.active_material else '-')
print('MAT')
for m in D.materials:
 if any(t in m.name.lower() for t in ['limestone','glazing','carved','lead flashing','stone courses','pane','stock','slate','tyndall','cloud','masonry','glass','brick','red sandstone','chalk','window','r259 |','r260 |','cavity']) and m.users:
    print('M',m.name,m.users,','.join(a.type for a in m.node_tree.nodes if a.type in ('BSDF_PRINCIPLED','EMISSION','BSDF_GLASS','BSDF_GLOSSY','OUTPUT_MATERIAL')) if m.use_nodes else 'none')
    if any(t in m.name for t in ['Portland limestone courses','limestone | carved work','Glazing · second','Tyndall Volume','Smoked slate','Lime coping','Cavity · charcoal','Tool-cut limestone','Grey buff brick','Window shadow']) and m.use_nodes:nodes(m.node_tree)
def xyz(x):return ','.join('%.1f'%j for j in x)
print('OBJECTS')
for o in s.objects:
 if not o.type=='MESH' or o.hide_render:continue
 if o.name.startswith(('RCJ16 |','Fleet16 |','R259','R260','10 London |')):
    a=[o.matrix_world@Vector(v) for v in o.bound_box]
    c=sum(a,Vector())/8
    if (210<c.x<440 and 50<c.y<340 and max(pt.z for pt in a)>19) or o.name.startswith(('R259','R260')):
        print('OBJ',o.name,xyz(c),xyz(o.dimensions),len(o.data.polygons))
sc=Path('../temple_r260/hit.py').read_text(encoding='utf-8-sig')
exec(sc[:sc.index('for k,samples')]+'for k,samples in [(261,[(720,270),(720,290),(712,204),(720,215),(700,301),(740,300),(673,304),(354,295),(526,347),(585,393),(639,392),(244,392),(473,458),(671,386),(128,387),(537,191),(53,385),(111,355)]),(150,[(201,371),(246,428),(237,299),(241,318),(187,304),(418,330),(855,325),(843,359),(697,297),(751,310),(817,285),(590,274),(477,304),(644,307),(768,248),(297,465),(622,502),(232,444),(751,343),(667,282),(672,213),(784,288)])]:\n'+sc[sc.index('    s.frame_set'):])


"""Light post-rain aerial perspective; opt in only once framing is established."""
import bpy
def add():
    from mathutils import Vector
    # No surface output; render mist only. Mark nonphysical so route BVH ignores it.
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,-144,42))
    o=bpy.context.object;o.name='Atmosphere | moist Thames air'
    o.scale=(480,520,50)
    o.display_type='WIRE'
    o['kcl_noncolliding']=True
    c=bpy.data.collections.new('09 • Air and lighting')
    bpy.context.scene.collection.children.link(c)
    for parent in list(o.users_collection):parent.objects.unlink(o)
    c.objects.link(o)
    m=bpy.data.materials.new('After rain • altitude graded aerial diffusion')
    m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    nodes=t.nodes;l=t.links
    out=nodes.new('ShaderNodeOutputMaterial')
    p=nodes.new('ShaderNodeVolumePrincipled')
    p.inputs['Color'].default_value=(.72,.80,.87,1)
    p.inputs['Anisotropy'].default_value=.20
    geo=nodes.new('ShaderNodeNewGeometry')
    sep=nodes.new('ShaderNodeSeparateXYZ')
    grad=nodes.new('ShaderNodeMapRange')
    grad.clamp=True
    grad.inputs['From Min'].default_value=.3
    grad.inputs['From Max'].default_value=66
    grad.inputs['To Min'].default_value=.00058
    grad.inputs['To Max'].default_value=.000035
    l.new(geo.outputs['Position'],sep.inputs['Vector'])
    l.new(sep.outputs['Z'],grad.inputs['Value'])
    l.new(grad.outputs['Result'],p.inputs['Density'])
    l.new(p.outputs['Volume'],out.inputs['Volume'])
    o.data.materials.append(m)
    return o

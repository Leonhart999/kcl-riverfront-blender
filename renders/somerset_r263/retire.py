# Retire the R262-only forms that encode the old court plan. They stay in the file, excluded from the view layer.
retired=D.collections.new('R263 | Retired R262 forms')
s.collection.children.link(retired)
for vl in s.view_layers:
 vl.layer_collection.children[retired.name].exclude=True
names=['R262 | 01 Somerset / East ridges & service valley','R262 | 01 Somerset / West ridges & service valley',
 'R262 | 01 Somerset / East smoke stacks & lanterns','R262 | 01 Somerset / West smoke stacks & lanterns',
 'R262 | 02 Strand / Courtauld roofs and returns','R262 | 03 River wing / Somerset lanterns and chimneys',
 'R262 | 05 Fountain Court / Grade repairs','R262 | 05 Fountain Court / Sunken areas and cross bridges',
 'R262 | 05 Fountain Court / North terrace, figures & seating']
obs=[active(n) for n in names]+[named('R262 | R138 | Physical stepped')]
for o in obs:
 assert len(o.users_scene)==1 and o.users_scene[0]==s,(o.name,[x.name for x in o.users_scene])
 b=vb(o)
 for c in list(o.users_collection):c.objects.unlink(o)
 retired.objects.link(o);o.hide_render=True;o.hide_viewport=True
 note('retire',o.name,bb=b,faces=len(o.data.polygons))
 stats['old elements retired']+=1

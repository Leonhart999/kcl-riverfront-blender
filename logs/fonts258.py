import bpy
for f in bpy.data.fonts:
 print('FONT',f.name,f.filepath,f.users,bool(f.packed_file))
for o in bpy.context.scene.objects:
 if o.type=='FONT' and not o.hide_render and 'times' in (o.data.font.filepath or '').lower(): print('FONTUSER',o.name,o.data.body[:55])

import bpy,os,ctypes
from pathlib import Path
wd=Path(__file__).resolve().parent
k=ctypes.WinDLL('kernel32')
k.SetPriorityClass(k.GetCurrentProcess(),0x40)
scene=wd.parents[1]/'versions/KCL_Riverfront_dotR261_Golden_Glass.blend'
with bpy.data.libraries.load(str(scene)) as (src,dst):
    print('FONTS',src.fonts,'curves',len(src.curves))
    dst.curves=src.curves
for c in dst.curves:
    if isinstance(c,bpy.types.TextCurve):
        print('TEXT',c.name,c.font.name,c.font.filepath,str(bool(c.font.packed_file)),c.body[:80],c.size)


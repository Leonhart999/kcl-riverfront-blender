"""Final Aldwych inside radius and fork. Applies once to the R258 base scene."""
import bpy
def finish_splay():
    if bpy.data.objects.get('R258 | Aldwych inside radius'):return
    col=bpy.data.collections['R258 | Strand and river streets']
    # y, kerb profile in plan. The inside kerb follows the bend, then opens into Strand.
    profile=[(173.7,182.07),(175,181.5),(177,180.63),(179,179.7),(181,178.72),(183,177.65),(185,176.52),(187,175.31),(189,174.06),(191,172.77),(193,171.43),(195,170.04),(197,168.58),(199,167.05),(201,165.48),(203,163.85),(205,162.12),(207,160.35),(209,158.5),(211,156.65),(212,155.75)]
    # Top of the retained footway at the north cut is at z 13.68.
    def mesh(name,material,rows):
        v=[];f=[]
        for i,row in enumerate(rows):
            j=len(v);v.extend(row)
            if i:
                n=len(row)
                for k in range(n-1):
                    t=j+k
                    f.extend([(t-n,t+1-n,t+1),(t-n,t+1,t)])
        m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
        m.materials.append(bpy.data.materials['R258 | '+material])
        ob=bpy.data.objects.new('R258 | '+name,m);col.objects.link(ob)
    stone=[];kerb=[];seal=[];fill=[]
    for y,x in profile:
        west=162.62 if y<=201 else min(162.62,x-.45)
        z=13.697-max(0,y-204)*.001
        end=x-.22
        stone.append([(west,y,z+.01),(end,y,z+.01)])
        kerb.append([(end,y,z+.017),(x,y,z+.017)])
        seal.append([(x,y,z+.008),(x+.18,y,z+.008)])
        # Connect to the higher, older paving at the outer corner.
        if y>=199:
            right={199:192,201:192,203:190,205:182,207:176,209:173,211:170,212:169}[y]
            z={199:13.6705,201:13.6765,203:13.689}.get(y,z)
            t=max(0,(y-205)/7)
            fill.append([(x+.18,y,z+.003),(max(162.96,x+1.3),y,z+.002),(max(163.4,x+1.9),y,z+.002-.39*t),(right,y,z+.002-.47*t)])
    mesh('Aldwych nose return','Basalt channel',[[row[-1],(row[-1][0],row[-1][1],row[-1][2]-.53)] for row in fill])
    mesh('Aldwych inside radius','Honed Yorkstone',stone)
    mesh('Aldwych bevel','Flamed granite',kerb)
    mesh('Aldwych gully','Basalt channel',seal)
    mesh('Aldwych fork','Rain-finished bitumen',fill)
    # Continue the broken centre guide around the curve.
    for i,((y,x),(yy,xx)) in enumerate(zip(profile[15:17:3],profile[16:18:3])):
        mesh('Aldwych dash '+str(i),'Weathered white road paint',[[(x+6.8,y,13.70),(x+6.95,y,13.70)],[(xx+6.8,yy,13.708),(xx+6.95,yy,13.708)]])
    bpy.context.view_layer.update()
    print('R258 Aldwych radius applied',flush=True)
finish_splay()

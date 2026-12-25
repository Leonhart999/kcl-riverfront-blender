# Shared shells: local moves, maps and cuts only. Nothing is scaled as a whole.
# East wing: the court half of the stock-brick shell is compressed so the court elevation lands on X0+32.22.
o08=active('08 | East Wing · stock brick, court elevation')
warp(o08,0,K08,'east wing court face -28.43 -> -18.78; outer half from -10.2 unchanged')
cutn(o08,[(-40,0,100.6,125,0,50)],'east wing ends at the north-east passage, y 100.6')
o09=active('09 | East Wing · Somerset courtyard return')
shift(o09,(FE+28.53,0,0),'court elevation brick plane -28.53 -> -18.88')
cutn(o09,[(-40,0,100.6,125,0,50)],'east wing ends at the north-east passage, y 100.6')
cutn(active('10 | East Wing · south return'),[(-40,-18.7,15,25,0,50)],'part west of the new east wing lay in the court')
# South wing: the court face moves from 24.84 to 20.4. The chambers behind keep their river half.
o18=active('18 | Somerset House · Fountain Court south return')
shift(o18,(0,DY18,0),'court face 24.84 -> 20.40')
cutn(o18,[(-61.21,-40.79,10,30,0,50)],'centre replaced by the projecting portico at y 22.2')
warp(active('14 | Chambers · West run of eight sash bays'),1,K14W,'court half compressed, face kept 0.81 behind 18')
warp(active('14 | Chambers · East run of eight sash bays'),1,K14E,'court half compressed, face kept with 18')
warp(active('13 | Chambers · five-bay central pavilion'),1,K13,'court face 23.55 -> 22.05, inside the new portico front')
# Semicircle, plinth and the north entrance onto the axis.
for p in ['R262 | R138 | True lowered','R262 | R138 | Continuous curved','R262 | R138 | Actual solid','R262 | R138 | George III']:
 shift(named(p),(DXS,0,0),'semicircle centre -52.33 -> -51.10')
for p in ['R262 | R133 | N11 original','R262 | R133 | Original ends','R262 | R138 | Paired','R262 | R138 | Three native','R12 | Somerset · jointed carriage']:
 shift(named(p),(DXN,0,0),'north entrance centre -53.60 -> -51.10')
# Strand block: the ashlar centre moves onto X0, the brick ends stay at the party walls.
strand=[]
for o in list(s.objects):
 if o.type!='MESH' or not o.name.startswith('N11 |') or o.hide_render:continue
 b=vb(o)
 if b and b[2]>=128 and b[0]>-110 and b[1]<0 and b[3]<150:strand.append(o)
for o in strand:warp(o,0,KN11,'Strand block remapped: centre -53.6 -> -51.1, ends fixed')
log('STRAND pieces',[o.name for o in strand])
# Ground layers: open the moved east wing strip and the old south building strip.
for o in [named('R106 | Existing concrete'),named('R223 | Yorkstone backing')]:
 cutn(o,[(-27.4,-18.6,20,112,8.27,12.6),(-84.72,-18.6,20.0,23.82,8.27,12.6)],'court and moats where the east and south wings stood')
fld=named('R262 | R142 | The real granite')
cutn(fld,[(-90,CW,20,95,11,13),(-33.89,-20,20,95,11,13),(-90,-20,20,30.6,11,13),(-90,-20,88.95,95,11,13)],'field trimmed to the rectangular core')

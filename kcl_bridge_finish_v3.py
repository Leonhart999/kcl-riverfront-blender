"""Bridge deck dress-up. Historic England 1275000 and surveyed OSM axis;
deck fixtures, surfacing and exact dimensions are interpretive geometry.
https://historicengland.org.uk/listing/the-list/list-entry/1275000
"""
import math
def cx(y): return -165.5-.09334*(y-11.7)
def deck(y): return 12.19+2.9*math.sin(math.pi*(y+422)/440)
def bridge_surface(B):
    def strip(kind,left,right,y0,y1,dz):
        xy=[(cx(y0)+left,y0),(cx(y0)+right,y0),(cx(y1)+right,y1),(cx(y1)+left,y1)]
        B.poly(kind,[(x,y,deck(y)+dz) for x,y in xy],[(0,1,2,3)])
    for iy in range(-421,10):
        y=float(iy); yp=y+1
        strip('asphalt',-8.70,8.70,y,yp,.016)
        for side in (-1,1):
            a,b=sorted((side*8.72,side*11.94))
            strip('paving',a,b,y,yp,.019)
            a,b=sorted((side*8.67,side*8.78))
            strip('granite',a,b,y,yp,.048)
            if iy%9 in (0,1,2):
                for shift in (-4.18,4.18):strip('paint',shift-.035,shift+.035,y,yp,.027)
            # Lighter continuous parapet cap guides the eye to the landing.
            if side<0 or not (-12<y<-3):
                a,b=sorted((side*12.00,side*12.42))
                strip('portland',a,b,y,yp,.834)
            if iy%13==0:
                a,b=sorted((side*8.9,side*9.15))
                for k in range(7):
                    t=y+k*.038;strip('iron',a,b,t,t+.019,.026)
    # Generic modern road bridge fixtures, inset from the swept walk path.
    for y in (-400,-365,-330,-294,-257,-220,-184,-148,-112,-76,-40,-20):
        for s in (-1,1):
            if s>0 and y in (-40,-76):continue # clear two modelled near-field sightline occlusions
            yy=-15 if y==-20 and s>0 else y
            x=cx(yy)+s*11.61;z=deck(yy)+.02
            y0=yy
            B.rod('iron',(x,y0,z),(x,y0,z+.45),.16,10,.119)
            B.rod('metal',(x,y0,z+.37),(x,y0,z+5.47),.083,10,.043)
            p0=(x,y0,z+5.47)
            for n in range(1,8):
                t=n/7;p=(x-s*1.05*t,y0,z+5.47+.38*math.sin(t*math.pi/2))
                B.rod('metal',p0,p,.051-.014*t,8);p0=p
            B.box('metal',p0[0]-.16*s,p0[1],p0[2],.61,.23,.143,.09)
            B.box('lamp',p0[0]-.21*s,p0[1],p0[2]-.077,.39,.14,.039,.09)
    # Thin granite thresholds and slots follow the existing wedge, not the route centre.
    for dy in (-.21,.19):
        B.rod('granite',(-143,-7.1+dy,12.363),(-152.0,-7.1+dy,12.755),.012,6)

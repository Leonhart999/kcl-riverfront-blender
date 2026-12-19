"""Recognizable OSM-positioned context masses, not survey-accurate building models."""
import math
def build(B):
    # National Theatre: layered board-marked concrete terraces, two offset fly towers,
    # tectonically separated from the long eastern neighbour. Grade II* listing 1272324.
    for x,y,z,w,d,h in [(-33,-382,6,121,30,3.9),(-48,-383,11.5,90,29,3.7),(-11,-384,17.4,64,24,3.8),(-61,-389,19.7,34,28,9.8),(-2,-386,23.20,40,29,15)]:
        B.box('concrete',x,y,z,w,d,h)
        front=y+d/2
        B.box('stone',x,front-.08,z+h*.38,w+.6,.45,.18)
        caps=.5 if h>5 else 1.3
        B.box('concrete',x,y,z+h*.50,w+caps,d+caps,.36)
        if h<5:
            for xx in range(int(x-w/2)+1,int(x+w/2)-1,3):
                B.box('glass',xx,front+.025,z+.36,2.61,.10,1.65)
                B.box('metal',xx+1.28,front+.09,z+.36,.075,.09,1.75)
        for i in range(int(h*3)):
            B.box('granite',x,front+.08,z-h/2+.17+i*.28,w-.12,.024,.018)
    for x,y,z,w,d,h in [(69,-384,9.4,59,25,8.0),(69,-384,15.2,56,23,3.0),(69,-385,20.0,54,21,5),(76,-389,24.4,39,18,3.7)]:
        B.box('concrete',x,y,z,w,d,h)
        fr=y+d/2
        for j in range(int(w//2)):
            xx=x-w/2+j*2+.9
            B.box('glass',xx,fr+.07,z+.13,1.74,.14,h*.49)
        B.box('stone',x,fr,z+h/2+.1,w+.8,.66,.3)
    # Thames Path strip under a listed building, enough to read at opposite-bank distance.
    B.box('paving',-12,-354,4.30,241,10.2,.24)
    for x in range(-120,110,12):
        B.rod('iron',(x,-350,4.4),(x,-350,5.39),.036,8)
        B.rod('iron',(x,-350,5.34),(x+12,-350,5.34),.024,8)

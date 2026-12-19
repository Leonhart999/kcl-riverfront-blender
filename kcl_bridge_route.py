"""Second walk from Somerset House River Terrace to Waterloo Bridge.

The official site confirms a public terrace connection and a step-free route:
https://www.somersethouse.org.uk/visit-us/getting-here
https://www.somersethouse.org.uk/visit-us/accessibility
https://media.somersethouse.org.uk/documents/SH_Site_Map_A4_26_01_08_1_1.pdf

Geometry and clearances are site-scale inferences, not measurements of the
actual doorway, ramp or street. This route does NOT descend to Embankment.

In kcl_civil_details.py:
  - For terrace(B)'s j loop, skip j < -151 to avoid an iron bar across bridge.
  - In the bridge(B) parapet loop, skip dx > 0 and -11.2 < y < -3.7.
  - Add add_link(B) to bridge(B), called once.
Add CAMS.extend(kcl_bridge_route.build_secondary()) after building main rig.
Check second route with kcl_cameras.audit_route(CAMS[6],spacing=.10,detailed=True).
"""
import bpy
import json
import math
import kcl_cameras as kc


def add_link(B):
    B.box('paving',-151.64,-2.44,12.164,1.30,4.90,.36)
    # Slender terrace-side stone transition. Tops are triangulated to meet
    # the slight bridge grade; the west end is ~0.38 m higher across 9.15 m.
    w = [(-143,-9.05,12.351),(-143,-4.85,12.351),
         (-152.15,-4.85,12.683),(-152.15,-9.05,12.771)]
    v = w + [(x,y,12.30) for x,y,z in w]
    B.poly("paving",v,[(0,1,2),(0,2,3),(7,6,5,4),
                       (0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
    # Thin drainage strips and rail returns; leave full centre travel clear.
    for side, i, j in ((-1,0,3),(1,1,2)):
        a,b = w[i],w[j]
        def loc(t,z=0):
            return (a[0]+t*(b[0]-a[0]), a[1]-.04*side,
                    a[2]+t*(b[2]-a[2])+z)
        B.rod('bronze',loc(.004,.006),loc(.998,.006),.012,8)
        for t in (.12,.31,.50,.69,.88):
            B.rod('iron',loc(t),loc(t,.91),.022,8)
            B.rod('iron',loc(t),loc(t,.105),.057,8)
        for h in (.89,.46):
            B.rod('iron',loc(.105,h),loc(.895,h),.028,10)
    # Two threshold bollards, screened from traffic; no invented heraldry.
    for x,y,z in ((-150.0,-9.52,12.35),(-150.65,-4.40,12.35)):
        B.rod("stone",(x,y,z),(x,y,z+.67),.153,12,.13)
        B.rod("portland",(x,y,z+.67),(x,y,z+.74),.15,12,.09)


def bridge_route():
    r=[(-73,-6.95,12.35,-70.5,-.85,.042),(-85,-7,12.35,-94,1.2,.083),
       (-104,-7.20,12.35,-112,2.9,.092),(-121,-7.2,12.35,-98,1.8,.073),
       (-136,-7.05,12.35,-90,1.4,.060),(-143,-6.95,12.35,-88,.9,.050),
       (-148,-6.95,12.573,-79,0,.043),(-151.35,-7.12,12.725,-62,-1,.036),
       (-152.80,-8.05,12.755,-40,-1.3,.029),(-153.08,-9.85,12.793,-17,-.6,.028)]
    for y,yaw,tilt,shift in [(-13,5,.28,.03),(-19,24,-.3,.033),(-35,50,-1.3,.036),
                            (-56,80,-2.4,.056),(-72,104,-1.1,.075),(-91,126,.1,.062),(-112,139,1.1,.058)]:
        x=-165.5-.09334*(y-11.7)+10.4
        z=12.19+2.9*math.sin(math.pi*(y+422)/440)
        r.append((x,y,z,yaw,tilt,shift))
    return r


def build_secondary(speed=None, eye=1.635, match_primary=True, still=True, scene=None):
    """CAM_07 continues precisely where the first walk stops (pose and lens).

    Both walks use one timeline and finish together by default. Switch cameras
    via the Outliner or scene settings, not auto-cut timeline markers.
    """
    scene = scene or bpy.context.scene
    if bpy.data.objects.get("CAM_07_ToWaterloo"):
        raise ValueError("Secondary route already present")
    main = bpy.data.objects.get(kc.NAMES[-1])
    controls = bridge_route()
    if main:
        final = json.loads(main["walk_anchors"])[-1]
        if math.dist(final[:3],controls[0][:3]) < 4.0:
            controls[0] = final
        else:
            raise ValueError('Secondary path expects first walk to end on W terrace')
    rail = kc.Path(controls)
    fps = scene.render.fps/scene.render.fps_base
    ramp = .95
    start = 1
    if match_primary and main is not None and speed is None:
        end = int(main['walk_last'])
        seconds = (end-start)/fps
        speed = rail.length / (seconds-ramp)
    else:
        speed = float(speed or 1.35)
        end = start+round((rail.length/speed+ramp)*fps)
        seconds = (end-start)/fps
    collection = bpy.data.collections.new("KCL | 91 • River Terrace to Waterloo Bridge")
    scene.collection.children.link(collection)
    x,y,z,yaw,pitch,shift = controls[0]
    lens = main.data.lens if main else 24.
    camera = kc._new_camera(collection,"CAM_07_ToWaterloo",
                       (x,y,z+eye,yaw,pitch,shift,lens))
    frames = list(range(start,end,3))+[end]
    vals = []
    for f in frames:
        d = kc._travel_distance((f-start)/fps,seconds,rail.length,ramp)
        x,y,z,yaw,pitch,shift = rail.at(d)
        vals.append((x,y,z+eye,*kc._euler(yaw,pitch),shift))
    for i in range(6):
        kc._curve_keys(camera,"location" if i<3 else "rotation_euler",i%3,
                       frames,[r[i] for r in vals])
    kc._curve_keys(camera.data,"shift_y",0,frames,[r[6] for r in vals])
    props = {"walk_anchors": json.dumps(controls),"walk_length_m":rail.length,
        "walk_seconds":seconds,"walk_speed_mps":speed,"walk_eye_m":eye,
        "walk_first":start,"walk_last":end,"walk_rate":fps,"walk_key_stride":3,
        "walk_notes":"Continuation of CAM_06_Walk; select CAM_07 at frame 1. Access geometry inferred."}
    for k,v in props.items():camera[k]=v
    cams=[camera]
    if still:
        x,y,z,_,_,_=controls[-1]
        cams.append(kc._new_camera(collection,"CAM_08_BridgeReturn",
                      (x,y,z+eye,133.5,.8,.048,32.0)))
    if end>scene.frame_end:scene.frame_end=end
    return cams

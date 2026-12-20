"""Extract a padded window from a Geofabrik London OSM PBF (Python -I)."""
from pathlib import Path
import sys, math, json

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'versions/geo256_lib'))
import osmium as osm

C, S = math.cos(math.radians(23.73)), math.sin(math.radians(23.73))

def xy(loc):
    e = (loc.lon + .1163) * 69448
    n = (loc.lat - 51.5115) * 111250
    return round(21.47 + C*e + S*n, 3), round(80.15 - S*e + C*n, 3)

def inside(p):
    return -.131 < p.lon < -.108 and 51.504 < p.lat < 51.5152

keys = ['building', 'building:part', 'highway', 'railway', 'landuse', 'natural', 'leisure', 'water', 'waterway', 'man_made', 'historic', 'area:highway','public_transport', 'amenity','place','bridge','barrier']
needed = set(keys + 'name height building:levels building:min_level min_height roof:height roof:shape roof:material roof:levels building:material layer surface tunnel location width lanes area covered indoor type level garden:type'.split())

def extract(src, dst):
    data = []
    fp = osm.FileProcessor(str(src)).with_locations().with_areas().with_filter(osm.filter.KeyFilter(*keys))
    for o in fp:
        if o.is_relation(): continue
        if o.is_node():
            if not inside(o.location) or not any(k in o.tags for k in ('natural','historic','man_made')): continue
            geom,kind = xy(o.location),'n'
        elif o.is_area():
            rings = list(o.outer_rings())
            if not any(inside(r[0].location) or any(inside(p.location) for p in r) for r in rings): continue
            geom = [[[xy(p.location) for p in ring] for ring in [r,*o.inner_rings(r)]] for r in rings]
            kind='w' if o.from_way() else 'r'
        else:
            if not any(k in o.tags for k in ('highway','railway','waterway','man_made','barrier','natural')):continue
            if not any(p.location.valid() and inside(p.location) for p in o.nodes):continue
            geom,kind = [xy(p.location) for p in o.nodes if p.location.valid()],'l'
        data.append([kind, o.orig_id() if o.is_area() else o.id,{k:v for k,v in o.tags if k in needed},geom])
    print(fp.header.get('osmosis_replication_timestamp'), len(data))
    dst.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')

if __name__=='__main__':
    extract(Path(sys.argv[1]), Path(sys.argv[2]))

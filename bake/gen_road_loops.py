#!/usr/bin/env python3
"""Writes road_loops.inc: each 2+2 road and side street as an out-and-back loop keeping right.
gen_road_loops.py ASSETS, after bake_cut.py."""
import json,math,sys
from pathlib import Path
here=Path(__file__).resolve().parent
G=json.loads((here/'island_geom.json').read_text())
def resample(p,step):
    o=[tuple(p[0])]
    for b in p[1:]:
        while math.dist(o[-1],b)>step:
            d=math.dist(o[-1],b);s=o[-1];o.append((s[0]+(b[0]-s[0])*step/d,s[1]+(b[1]-s[1])*step/d))
    return o
def outside(p):
    best=[];cur=[]
    for q in resample(p,4.)+[(0.,0.)]:
        if -56<q[0]<197 and -182<q[1]<186:
            if len(cur)>len(best):best=cur
            cur=[]
        else:cur.append(q)
    return best
def lane(p,off):
    o=[]
    for i,q in enumerate(p):
        a,b=p[max(0,i-1)],p[min(len(p)-1,i+1)];l=math.dist(a,b) or 1
        o.append((q[0]-(b[1]-a[1])/l*off,q[1]+(b[0]-a[0])/l*off))
    return o
def loop(p,off):return lane(p,off)+lane(p[::-1],off)
roads=[loop(p,1.7) for p in map(outside,G['roads']) if len(p)>8]
roads+=[loop(resample(p,4.),1.7) for p in json.loads((Path(sys.argv[1])/'med_paths.json').read_text())]
sides=[loop(resample(p,4.),1.4) for p in json.loads((Path(sys.argv[1])/'street_paths.json').read_text())]
def emit(name,ls):
    return 'static const std::vector<std::vector<std::array<float,2>>> %s{\n'%name+''.join('{'+','.join('{%.2ff,%.2ff}'%q for q in l)+'},\n' for l in ls)+'};\n'
(here/'road_loops.inc').write_text(emit('two',roads)+emit('side',sides))
print(len(roads),'2+2 loops',len(sides),'side loops')

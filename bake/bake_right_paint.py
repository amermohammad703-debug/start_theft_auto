#!/usr/bin/env python3
"""Right-hand copies of two Lantern meshes: each cream give-way line moves across to the other half. Originals untouched."""
from pathlib import Path
import sys
from rebuild_geometry import read, write
root=Path(sys.argv[1])/'world'
for name,road,z0,z1 in [('lantern_lane',(52.1,61.95),57.9,61.5),('lantern_return',(5.15,16.65),12.65,16.0)]:
    batches=read(root/f'{name}.rwg'); shift=sum(road)-2*((z0+z1)*.5); n=0
    for a in batches.values():
        for i in range(0,len(a),12):
            if a[i+11]==10 and tuple(round(x,2) for x in a[i+5:i+8])==(.79,.76,.65) and z0<a[i+2]<z1:
                a[i+2]+=shift;n+=1
    assert n==180,(name,n)
    (root/'right').mkdir(exist_ok=True); write(root/'right'/f'{name}.rwg',batches)
    print('PASS',name,'give-way moved',round(shift,2),'m')

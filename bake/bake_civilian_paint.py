#!/usr/bin/env python3
"""Recolor our own sedan geometry for the street civilian. No base files are changed."""
from pathlib import Path
import sys
from rebuild_geometry import Mesh, read, write
root=Path(sys.argv[1]); n=0
for existing,suffix in [('sedan_frame','frame'),('sedan_left','left'),('sedan_right','right')]:
    batches=read(root/f'{existing}.rwg')
    for a in batches.values():
        for i in range(0,len(a),12):
            if a[i+11]!=4.: continue
            # Use warmer trim on the original roof panels and muted navy on the coachwork.
            y,z=a[i+1],a[i+2]
            base=(.76,.74,.66) if y>1.295 and -.99<z<.91 else (.285,.410,.525)
            value=a[i+5]/.587
            for j,v in enumerate(base): a[i+5+j]=min(.97,v*value)
            n+=1
    if suffix=='frame':
        m=Mesh(batches)
        m.box((-.365,1.185,-.17),(.205,.24,.18),(.42,.29,.20),8)
        m.box((-.365,1.008,-.20),(.346,.235,.193),(.21,.24,.26),8)
    write(root/f'civilian_{suffix}.rwg',batches)
assert n>100
print(f'PASS blue and cream finish on {n} paint vertices; original sedan assets untouched.')

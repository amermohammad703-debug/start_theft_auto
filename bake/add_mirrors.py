#!/usr/bin/env python3
"""Adds door mirrors to the sedan-family frames (sedan, civilian, grid). Safe to run twice: added vertices carry u=9."""
import struct,sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from bake_cars import Car,TRIM,CHROME
root=Path(sys.argv[1])
for name in ('sedan_rolling_frame','civilian_frame','grid_frame'):
    p=root/(name+'.rwg');d=p.read_bytes();magic,a,b,n=struct.unpack('<IIII',d[:16]);assert a==1 and b==0 and len(d)==16+48*n
    v=[struct.unpack('<12f',d[16+48*i:64+48*i]) for i in range(n)]
    v=[q for q in v if q[3]!=9]
    paint=collections.Counter(q[5:8] for q in v if q[11]==4).most_common(1)[0][0]
    c=Car()
    for sg in (-1,1):
        c.tube([(sg*.90,.99,.86),(sg*1.08,1.05,.83)],.024,TRIM,7.,6)
        c.blob((sg*1.13,1.085,.82),.082,.066,.095,paint,4.)
        c.box(sg*1.13-.058,1.045,.722,sg*1.13+.058,1.128,.732,CHROME)
    v+=[q[:3]+(9.,)+q[4:] for q in c.v]
    p.write_bytes(struct.pack('<IIII',magic,a,b,len(v))+b''.join(struct.pack('<12f',*q) for q in v));print(name,n//3,'->',len(v)//3)

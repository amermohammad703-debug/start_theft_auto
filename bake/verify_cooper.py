#!/usr/bin/env python3
"""Check runtime road, collision and art against the authored Cooper Row footprint."""
import sys
from pathlib import Path
from PIL import Image
from bake_world import split_polygon,read
assets,proof=map(Path,sys.argv[1:3]); world=assets/'world'
lanes=((30.30,64.0,41.10,81.4),(66.80,64.0,77.60,81.4),(30.30,81.4,77.60,92.50))
records=[line.split() for line in (world/'layout.txt').read_text().splitlines()]
roads=[list(map(float,r[1:])) for r in records if r[0]=='drive']
assert roads[-3:]==[[30,61.95,41.4,81.4],[66.5,61.95,77.9,81.4],[30,81.4,77.9,92.8]]
for r in records:
    if r[0]!='block':continue
    a,_,b,c,_,d=map(float,r[1:]);assert not any(a<x1 and c>x0 and b<z1 and d>z0 for x0,z0,x1,z1 in lanes),r
mouths=((30.30,61.85,41.10,65.18),(66.8,61.85,77.60,64.58))
for record in records:
    if record[0]!='mesh':continue
    file=world/record[1]
    for data in read(file).values():
        for i in range(0,len(data),36):
            p=[data[i+j:i+j+3] for j in (0,12,24)]
            if max(v[1] for v in p)<.05:continue
            for a,b,c,d in lanes+mouths:
                limit=.05 if (a,b,c,d) in mouths else .22
                if max(v[1] for v in p)<limit:continue
                if not (min(v[0] for v in p)<c and max(v[0] for v in p)>a and min(v[2] for v in p)<d and max(v[2] for v in p)>b):continue
                clip=p
                for axis,val,lower in [(0,a,False),(0,c,True),(2,b,False),(2,d,True)]: clip=split_polygon(clip,val,lower,axis)
                assert not clip or max(v[1] for v in clip)<limit,(file,p,clip)
print('PASS exact three new road regions; no solid box or raised triangle in their inset drive lanes')
def frame(n):return Image.open(proof/f'cooper-{n}.ppm').convert('RGB')
chart=frame('map'); fill=(135,153,145); pink=(240,140,247)
for x,y in [(279,151),(351,151),(324,116)]:assert chart.getpixel((x,y))==fill,(x,y,chart.getpixel((x,y)))
assert chart.getpixel((317,151))!=fill
assert sum(c==pink for c in chart.crop((311,115,337,136)).getdata())>85
assert sum(c==pink for c in frame('destination').crop((25,378,156,511)).getdata())>35
assert sum(c==pink for c in frame('cleared').crop((25,378,156,511)).getdata())==0
assert sum(b>r+13 and r>g+18 and b>g+36 for r,g,b in frame('destination').crop((443,133,509,249)).getdata())>750
assert not any(b>r+13 and r>g+18 and b>g+36 for r,g,b in frame('cleared').crop((400,130,575,250)).getdata())
print('PASS both chart connections, closed block interior, correct new map pin and world/minimap removal on arrival')

#!/usr/bin/env python3
"""Compare the same fixed elevated camera and on-foot replay with and without the walkway recipe."""
from pathlib import Path
import sys
old,new=map(Path,sys.argv[1:3]); name='harbor-walkway-overhead.ppm'; width,height=960,540

def read(root):
    p,size,scale,data=(root/name).read_bytes().split(b'\n',3)
    assert (p,size,scale,len(data))==(b'P6',b'960 540',b'255',width*height*3)
    return data

before,after=read(old),read(new)
changed=0; by_patch=[0,0]; patch_px=[0,0]
for y in range(height):
    for x in range(width):
        i=(y*width+x)*3
        if before[i:i+3]!=after[i:i+3]:
            changed+=1
            assert 300<=x<729 and 200<=y<344,(x,y)
        if 300<=x<740 and 200<=y<233: k=0
        elif 308<=x<391 and 235<=y<305: k=1
        else: continue
        patch_px[k]+=1
        by_patch[k]+=any(abs(before[i+c]-after[i+c])>12 for c in (0,1,2))
assert 4200<changed<6200,changed
assert by_patch[0]>2500 and by_patch[1]>1200,by_patch
print(f'PASS matched before/after yard overhead: {changed} differences confined to the yard walkway and sign; south frontage and west connector both visible; ground, buildings, vehicle and service lane outside the work area unchanged.')

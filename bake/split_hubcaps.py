#!/usr/bin/env python3
"""Split the bright hubcap from the project-owned rolling wheel; do not change the original."""
from array import array
from math import cos, sin, tau
from pathlib import Path
import sys
from rebuild_geometry import read, write

source, out = map(Path,sys.argv[1:]); out.mkdir(parents=True,exist_ok=True)
for i,label in enumerate(('fl','fr','rl','rr')):
    bare,cap=array('f'),array('f')
    source_vertices=read(source/f'sedan_rolling_{label}.rwg')[0]
    side=-1 if i%2==0 else 1
    cx=1.0408*side; cy=.39312; cz=1.34190 if i<2 else -1.35513
    for p in range(0,len(source_vertices),36):
        tri=source_vertices[p:p+36]
        rgb=tuple(round(v,3) for v in tri[5:8]); loose=(tri[11]==7 and rgb in ((.277,.284,.290),(.529,.553,.553)))
        if not loose:bare.extend(tri);continue
        for a in (0,12,24):
            tri[a]=(tri[a]-cx)*side;tri[a+1]-=cy;tri[a+2]-=cz;tri[a+8]*=side
        if side<0:tri=tri[0:12]+tri[24:36]+tri[12:24]
        cap.extend(tri)
    assert len(source_vertices)==(592*36) and len(bare)==(392*36) and len(cap)==(200*36)
    print(label,write(out/f'sedan_bare_{label}.rwg',{0:bare}),'bare triangles (original rubber and dark disc)')
    if i!=0:continue
    # Thin backing and rounded edge on the solid detached part, silver face retained as authored.
    def v(x,t,n,c):return [x,.278*cos(t),.278*sin(t),0,0,*c,*n,7]
    for k in range(24):
        a,b=tau*k/24,tau*(k+1)/24;c=(.13,.141,.152);edge=(0,cos((a+b)/2),sin((a+b)/2))
        back=(-1,0,0);flat=[-.024,0,0,0,0,*c,*back,7]
        da,db=v(-.024,a,back,c),v(-.024,b,back,c)
        cap.extend(flat+db+da)
        x,y=v(.006,a,edge,c),v(.006,b,edge,c); da,db=v(-.024,a,edge,c),v(-.024,b,edge,c)
        cap.extend(da+db+x+x+db+y)
    print('cap',write(out/'sedan_loose_hubcap.rwg',{0:cap}),'triangles (original face plus backing)')

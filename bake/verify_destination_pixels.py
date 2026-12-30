#!/usr/bin/env python3
"""Verify projected destinations and exact cleanup in the captured desktop frames."""
from math import cos, hypot, sin
from pathlib import Path
import sys

root,log=map(Path,sys.argv[1:3]); W,H=960,540
expanded="--cooper" in sys.argv[3:]
scale,origin_y=(1.93,291) if expanded else (2.23,258)
INK=bytes((240,140,247)); BEACON=bytes((255,247,209)); CX,CY=90,445

def read(stem):
    p,d,s,img=(root/stem).read_bytes().split(b'\n',3)
    assert (p,d,s,len(img))==(b'P6',b'960 540',b'255',W*H*3)
    return img

def colors(img,ink,bounds):
    x0,y0,x1,y1=bounds
    return [(x+.5,y+.5) for y in range(y0,y1) for x in range(x0,x1)
            if img[(y*W+x)*3:(y*W+x)*3+3]==ink]

clean=read('destination-clean-radar.ppm')
assert clean==read('destination-cleared-radar.ppm')
map_clean=read('destination-clean-map.ppm')
assert map_clean==read('destination-cleared-map.ppm')
arrow_box=(76,426,102,456)
arrow=colors(clean,BEACON,arrow_box);assert len(arrow)==54
north=colors(clean,bytes((240,242,224)),(80,494,98,510));assert len(north)>=18
print('PASS clearing removes the pin without leaving any changed pixels in the matched overview or minimap.')

seen=set();far_target=None
for line in log.read_text().splitlines():
    if not line.startswith('DEST '):continue
    _,kind,name,x,z,head,mode,*target=line.split()
    if not target:continue
    img=read(name);x,z,a=map(float,(x,z,head));tx,tz=map(float,target)
    seen.add(name)
    if kind=='map':
        xp,yp=212+tx*scale,origin_y-tz*scale;far_target=(tx,tz)
        pts=colors(img,INK,(round(xp)-10,round(yp)-10,round(xp)+11,round(yp)+11))
        assert len(pts)>90,(name,len(pts)); assert len(colors(img,INK,(660,435,681,455)))>=30
        assert abs(sum(px for px,py in pts)/len(pts)-xp)<1
        assert abs(sum(py for px,py in pts)/len(pts)-yp)<1
        # Neither fixed route is recolored when the destination changes.
        for a0,b0,a1,b1 in (((235,355,250,416),(384,295,401,345)) if expanded else ((240,350,255,410),(410,285,430,342))):
            for row in range(b0,b1):
                assert img[(row*W+a0)*3:(row*W+a1)*3]==map_clean[(row*W+a0)*3:(row*W+a1)*3]
        print(f'PASS chart pin sits at the clicked ({xp:.0f}, {yp:.0f}); the legend, teal A and amber B remain separate.')
        continue
    dx,dz=(tx-x)*1.68,(tz-z)*1.68
    xx,yy=dx*cos(a)-dz*sin(a),-dx*sin(a)-dz*cos(a)
    length=hypot(xx,yy)
    pts=colors(img,INK,(22,377,159,515));assert len(pts)>36,(name,len(pts))
    assert all(hypot(px-CX,py-CY)<49 for px,py in pts)
    control=read('minimap-freight-north.ppm') if mode=='car' else clean
    for y in range(H):
        a0,a1=(0,W) if y<377 or y>=515 else (159,W)
        assert img[(y*W+a0)*3:(y*W+a1)*3]==control[(y*W+a0)*3:(y*W+a1)*3],name
    if length>38:
        vx,vy=xx/length,yy/length;lon=[(px-CX)*vx+(py-CY)*vy for px,py in pts]
        lat=[abs((px-CX)*vy-(py-CY)*vx) for px,py in pts]
        assert min(lon)>31 and max(lon)>45 and max(lat)<6,(name,min(lon),max(lon),max(lat))
        assert far_target==(tx,tz)
    elif length<14:
        assert colors(img,BEACON,arrow_box)==arrow
        assert max(hypot(px-CX-xx,py-CY-yy) for px,py in pts)<15.3
        assert min(hypot(px-CX-xx,py-CY-yy) for px,py in pts)>13.4
    else:
        assert abs(sum(px for px,py in pts)/len(pts)-CX-xx)<.8
        assert abs(sum(py for px,py in pts)/len(pts)-CY-yy)<.8
        if mode=='car':assert far_target==(tx,tz)
    print(f'PASS {name}: correctly projects the destination in {mode} mode, preserving the live street pixels.')

assert seen=={f'destination-{k}.ppm' for k in ('map','away','near','here','freight-near')},seen

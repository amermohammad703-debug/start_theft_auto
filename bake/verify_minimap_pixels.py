#!/usr/bin/env python3
"""Check raw SDL/OpenGL replay frames at the stock desktop resolution."""
from math import cos, hypot, sin
from pathlib import Path
import sys

dirpath, log = map(Path, sys.argv[1:3])
W, H = 960, 540
CX, CY, ZOOM = 90, 445, 1.68
TEAL, AMBER, WHITE, ARROW = (94,224,196),(252,191,97),(240,242,224),(255,247,209)

def image(stem):
    tag, dims, scale, body = (dirpath / (stem + '.ppm')).read_bytes().split(b'\n',3)
    assert (tag,dims,scale,len(body)) == (b'P6',b'960 540',b'255',W*H*3)
    return body

def pixel(data,x,y):
    i=(y*W+x)*3
    return tuple(data[i:i+3])

normal, radar = image('minimap-unobstructed'), image('minimap-walking')
changed=0
for y in range(H):
    if y < 377 or y >= 532:
        assert radar[W*y*3:W*(y+1)*3] == normal[W*y*3:W*(y+1)*3]
        continue
    for x in range(W):
        if pixel(normal,x,y)==pixel(radar,x,y):continue
        changed+=1
        assert (hypot(x+.5-90,y+.5-445)<=66.05 or hypot(x+.5-91.4,y+.5-447.4)<=67.05
                or 65<=x<115 and 515<=y<532),(x,y)
assert 12500 < changed < 16000
assert image('minimap-overview') == image('city-map-walking')
print('PASS no changed street pixels beyond the circular HUD and M label; the overview is pixel-identical with or without the minimap requested.')

samples={}
for line in log.read_text().splitlines():
    if not line.startswith('MINIMAP '):continue
    _, name, x, z, h, mode=line.split()
    x,z,h=map(float,(x,z,h)); n=name.removesuffix('.ppm');pic=image(n)
    samples[n]=(x,z,h,mode,pic)
    nx,ny=CX-56*sin(h),CY-56*cos(h)
    north=[(xi,yi) for xi in range(round(nx)-6,round(nx)+7) for yi in range(round(ny)-6,round(ny)+7) if pixel(pic,xi,yi)==WHITE]
    assert 18<=len(north)<=28,(name,len(north))
    assert abs(sum(xi+.5 for xi,yi in north)/len(north)-nx)<1.4
    assert abs(sum(yi+.5 for xi,yi in north)/len(north)-ny)<1.4
    marker=[(xi,yi) for xi in range(CX-11,CX+12) for yi in range(CY-13,CY+12) if pixel(pic,xi,yi)==ARROW]
    assert len(marker)==54 and min(yi for _,yi in marker)<=CY-7 and max(yi for _,yi in marker)<CY+6
    for yi in range(377,515):
        for xi in range(22,159):
            if (xi-CX)**2+(yi-CY)**2>68**2:continue
            painted=pixel(pic,xi,yi)
            if painted in ((135,153,145),AMBER):
                assert hypot(xi+.5-CX,yi+.5-CY)<=61.51,(name,xi,yi)
    print(f'PASS {name}: centered up arrow; north calculated from heading {h:g}; street fill and dashes clipped to circle ({mode}).')

assert set(samples)=={f'minimap-{k}' for k in ('walking','walk-moving','harbor','freight-east','freight-north','foundry')}
assert [v[3] for v in samples.values()].count('foot')==2
p,q=(samples[n] for n in ('minimap-walking','minimap-walk-moving'))
def teal_band(sample):
    pic=sample[-1]
    ys=[y+.5 for y in range(438,467) if sum(pixel(pic,x,y)==TEAL for x in range(35,75))>=35]
    assert 2<=len(ys)<=5
    return sum(ys)/len(ys)
assert abs(teal_band(q)-teal_band(p)-(p[1]-q[1])*ZOOM)<.85
harbor=samples['minimap-harbor'][-1]
assert all(pixel(harbor,x,428)==TEAL or pixel(harbor,x,429)==TEAL for x in range(60,83))
count=sum(any(pixel(harbor,x,y)==AMBER for y in (427,428,429)) for x in range(90,145))
assert 22<count<43,count
print('PASS local streets scroll by the measured 6.1 m walking movement; Dock Link shows solid teal and dashed amber together.')

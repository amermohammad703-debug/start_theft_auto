#!/usr/bin/env python3
"""Check the actual slid dumpster contacts and compare matched impact frame pixels."""
import re
from pathlib import Path
from struct import unpack_from
from sys import argv
from PIL import Image, ImageChops

src, frames, log = map(Path, argv[1:4])
text = log.read_text(); header = (src/'src/alley_clutter.hpp').read_text()
placed = [(k,float(x),float(z),float(f),int(t)) for k,x,z,f,t in re.findall(r'\{Kind::(dumpster|crate|cardboard),(-?[\d.]+)f,(-?[\d.]+)f,([\d.]+)f,([01]),\{',header)]
moves = {int(i):(float(x),float(z)) for i,x,z in re.findall(r'^IMPACT GROUND (\d+) ([-\d.]+) ([-\d.]+)$',text,re.M)}
assert len(placed)==6 and set(moves)=={0,2} and 'PASS stock spawn drive:' in text
points=[]
for i,(dx,dz) in moves.items():
    kind,x,z,floor,turn=placed[i]
    assert kind=='dumpster' and .20 < (dx*dx+dz*dz)**.5 < 1.75
    for u in (-.65,.65):
        for v in (-.29,.29):
            for ox in (-.025,0,.025):
                for oz in (-.031,0,.031):
                    a,b=u+ox,v+oz
                    points.append((i,x+dx+(b if turn else a),z+dz+(-a if turn else b),floor,[]))
for name in ('market_open','north_market','south_loading','harbor_walkway','dock_link'):
    data=(src/f'assets/world/{name}.rwg').read_bytes(); magic,n=unpack_from('<II',data);assert magic==0x32574752
    off=8
    for _ in range(n):
        _,size=unpack_from('<II',data,off);off+=8
        for k in range(0,size,3):
            (x,y,z),(a,b,c),(d,e,f)=[unpack_from('<3f',data,off+(k+i)*48) for i in range(3)]
            if min(y,b,e)>.19 or max(y,b,e)<-.09:continue
            den=(c-f)*(x-d)+(d-a)*(z-f)
            if abs(den)<1e-7:continue
            vals=min(x,a,d)-1e-5,max(x,a,d)+1e-5,min(z,c,f)-1e-5,max(z,c,f)+1e-5
            for _,u,v,_,hits in points:
                if not(vals[0]<=u<=vals[1] and vals[2]<=v<=vals[3]):continue
                m=((c-f)*(u-d)+(d-a)*(v-f))/den; n=((f-z)*(u-d)+(x-d)*(v-f))/den
                if min(m,n,1-m-n)>-1e-5:hits.append(y*m+b*n+e*(1-m-n))
        off+=size*48
    assert off==len(data)
for i in moves:
    heights=[max(hits,default=-100)-(floor-.004) for group,_,_,floor,hits in points if group==i]
    assert len(heights)==36 and min(heights)>=-.011 and max(heights)<=.023,(i,heights)
    print(f'PASS moved dumpster {i}: all {len(heights)} caster contacts seated on baked paving.')

def delta(a,b,p=frames):
    with Image.open(p/f'impact-{a}.ppm') as p1,Image.open(p/f'impact-{b}.ppm') as p2:
        assert p1.size==p2.size==(960,540)
        im=ImageChops.difference(p1.convert('RGB'),p2.convert('RGB'))
    box=im.getbbox()
    if not box:return None,0
    raw=im.crop(box).tobytes()
    return box,sum(bool(r|g|b) for r,g,b in zip(raw[::3],raw[1::3],raw[2::3]))

def verify(a,b,limits,threshold,p=frames):
    box,num=delta(a,b,p); x,y,u,v=limits
    assert box and x<=box[0]<box[2]<=u and y<=box[1]<box[3]<=v and num>=threshold,(a,box,num)
    print(f'PASS {a} vs {b}: {num} changed pixels confined to {box}.')

for site,roi,n in [('market-steel',(425,175,590,275),3000),('yard-steel',(375,170,585,330),6200)]:
    verify(site+'-moved',site+'-rest',roi,n)
for site,limits,n in [('market-card',(450,184,672,370),1200),('yard-wood',(445,208,712,420),2600),('dock-card',(515,170,632,355),1400),('dock-wood',(475,175,585,348),1250)]:
    verify(site+'-scatter',site+'-empty',limits,n)
    assert delta(site+'-intact',site+'-empty')[1]>(700 if site=='dock-card' else 1200),site
for site in ('map','remote'):
    assert delta(site+'-on',site+'-off')==(None,0),site
    print(f'PASS {site}: no debris pixels or other changes.')
if len(argv)==5:verify('bench-on','bench-off',(540,205,641,275),330,Path(argv[4]))

#!/usr/bin/env python3
"""Split front door panels/panes and the steering rim from the immutable seated sedan."""
from array import array
from pathlib import Path
import sys
from math import cos,sin,pi
from rebuild_geometry import Mesh, read, write

def split(poly,axis,gate,sign):
    yes,no=[],[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        i=sign*(a[axis]-gate);j=sign*(b[axis]-gate)
        (yes if i>=0 else no).append(a)
        if (i>=0)!=(j>=0):
            t=i/(i-j);v=[x+(y-x)*t for x,y in zip(a,b)];yes.append(v);no.append(v)
    return yes,no

def append(buffer,polygon):
    for j in range(1,len(polygon)-1):
        for v in (polygon[0],polygon[j],polygon[j+1]): buffer.extend(v)

src,folder=map(Path,sys.argv[1:]);data=read(src)[0]
parts={n:array('f') for n in ('sedan_frame','sedan_left','sedan_right','sedan_rim')}
for i in range(0,len(data),36):
    tri=[list(data[j:j+12]) for j in range(i,i+36,12)];x,y,z=zip(*(v[:3] for v in tri));k=tri[0][11]
    fixed=parts['sedan_frame']
    if k==5:
        part='sedan_left' if max(x)<-.61 and min(z)>-.25 else 'sedan_right' if min(x)>.61 and min(z)>-.25 else 'sedan_frame'
        append(parts[part],tri);continue
    if k==7 and max(abs(a-b) for a,b in zip(tri[0][5:8],(.047,.051,.059)))<.003 and min(x)>-.506 and max(x)<-.230 and min(y)>.938 and max(y)<1.178 and min(z)>.190 and max(z)<=.336:
        append(parts['sedan_rim'],tri);continue
    sg=-1 if max(x)<-.61 else 1 if min(x)>.61 else 0
    if not sg or min(y)>1.353 or max(y)<.390 or min(z)>.79 or max(z)<-.223:
        append(fixed,tri);continue
    # Behind the A-pillar and ahead of the B-pillar, above the rocker sill. The front
    # cut tapers from the hinge up with the glass frame, not through the fixed A-pillar.
    poly=tri; remainders=[]
    for axis,val,sgn in ((0,sg*.73,sg),(1,.414,1),(1,1.350,-1),(2,-.223,1),(2,.783,-1)):
        if len(poly)<3: break
        poly,r=split(poly,axis,val,sgn);remainders.append(r)
    if len(poly)<3: append(fixed,tri);continue
    for p in remainders:append(fixed,p)
    append(parts['sedan_left' if sg<0 else 'sedan_right'],poly)
for sg,label in [(-1,'sedan_left'),(1,'sedan_right')]:
    # Cap the panel bottom, ends and cabin-side thickness without making a solid window.
    m=Mesh({0:parts[label]});dark=(.125,.120,.104);edge=(.30,.268,.204)
    for z in (-.223,.783):
        m.quad([(sg*.76,.414,z),(sg*.965,.414,z),(sg*.900,1.006,z),(sg*.787,1.003,z)],edge,7,(0,0,-1 if z<0 else 1))
    m.quad([(sg*.76,.414,-.223),(sg*.76,.414,.783),(sg*.965,.414,.783),(sg*.965,.414,-.223)],edge,7,(0,-1,0))
    m.quad([(sg*.765,.414,-.223),(sg*.765,.414,.783),(sg*.794,1.003,.783),(sg*.794,1.003,-.223)],dark,7,(-sg,0,0))
    # Fine trim along the movable upper glass and rear window post.
    glass=[tuple(parts[label][j:j+3]) for j in range(0,len(parts[label]),12) if parts[label][j+11]==5]
    assert len(glass)==6,len(glass)
    corners=sorted(set(glass),key=lambda p:(p[1],p[2]));lower=corners[:2];upper=corners[2:]
    for a,b in [(upper[0],upper[1]),(min(lower,key=lambda p:p[2]),min(upper,key=lambda p:p[2])),(max(lower,key=lambda p:p[2]),max(upper,key=lambda p:p[2]))]:
        center=(sg*.77,1.177,.165)
        def t(p,k):return (p[0]+sg*.005, p[1]+(center[1]-p[1])*k,p[2]+(center[2]-p[2])*k)
        m.quad([t(a,-.019),t(b,-.019),t(b,.046),t(a,.046)],dark,7,(sg,0,0))
assert len(parts['sedan_rim'])//36==54
parts['sedan_rim']=array('f')
wheel=Mesh({0:parts['sedan_rim']});cx,cy,cz=-.372,1.006,.284
c=cos(.14);s=sin(.14)
def rim(x,y,z):return (cx+x,cy+c*y-s*z,cz+s*y+c*z)
for i in range(24):
    a,b=(i*2*pi/24,(i+1)*2*pi/24)
    def node(m,j):
        k=j*pi/4;return rim((.138+.012*cos(k))*cos(m),(.130+.012*cos(k))*sin(m),.012*sin(k))
    for j in range(8):wheel.quad([node(a,j),node(b,j),node(b,j+1),node(a,j+1)],(.104,.103,.096),7)
for a in [0,2*pi/3,4*pi/3]:
    def sp(u,v):return rim(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a),.005)
    wheel.quad([sp(.024,-.012),sp(.132,-.012),sp(.132,.012),sp(.024,.012)],(.108,.110,.109),7)
wheel.box((cx,cy,cz),(.060,.052,.031),(.145,.143,.128),7)
for label,p in parts.items(): print(label,write(folder/(label+'.rwg'),{0:p}),sum(p[i]==5 for i in range(11,len(p),12)))

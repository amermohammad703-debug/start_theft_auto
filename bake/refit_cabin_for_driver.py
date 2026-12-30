#!/usr/bin/env python3
"""Lower seats to a drivable height; keep the original visible trim, body and glass."""
from array import array
from pathlib import Path
import sys
from rebuild_geometry import read, write, norm, Mesh

src, dst = map(Path, sys.argv[1:])
batches=read(src)
d=batches[0]
counts={'front':0,'rear':0,'wheel':0,'console':0}
for i in range(0,len(d),36):
    tri=[d[j:j+12] for j in range(i,i+36,12)]
    if tri[0][11]!=7: continue
    lo=[min(v[j] for v in tri) for j in range(3)];hi=[max(v[j] for v in tri) for j in range(3)]
    c=tri[0][5:8]
    def matches(color):return max(abs(a-b) for a,b in zip(c,color))<.003
    seat=any(matches(co) for co in [(.137,.118,.082),(.09,.078,.059),(.259,.220,.165)])
    if seat and lo[1]>.99 and hi[1]<1.40 and lo[2]>-.300 and hi[2]<.24:
        mode='front'
    elif seat and lo[1]>.99 and hi[1]<1.34 and lo[2]>-1.13 and hi[2]<-.61:
        mode='rear'
    elif matches((.047,.051,.059)) and lo[0]>-.506 and hi[0]<-.230 and lo[1]>1.05 and hi[1]<1.29 and lo[2]>.28 and hi[2]<=.426:
        mode='wheel'
    elif matches((.071,.078,.075)) and max(abs(lo[0]),abs(hi[0]))<.064 and lo[1]>.98 and lo[2]>-.28 and hi[2]<.25:
        mode='console'
    else: continue
    counts[mode]+=1
    for j,v in zip(range(i,i+36,12),tri):
        if mode=='front':
            v[1]=.367+(v[1]-1.00)*1.98
            v[2]-=.09 if hi[2]<-.145 else .055
            v[8:11]=array('f',norm((v[8],v[9]/1.98,v[10])))
        elif mode=='rear':
            v[1]=.495+(v[1]-1.00)*1.98
            v[8:11]=array('f',norm((v[8],v[9]/1.98,v[10])))
        elif mode=='wheel':v[1]-=.112;v[2]-=.090
        elif mode=='console':v[1]-=.46
        d[j:j+12]=v
assert counts=={'front':120,'rear':60,'wheel':54,'console':12},counts
# The original coachwork has an unbroken upper deck under the entire cabin.
# Cut the painted cap out only inside the glazing line; retain the exterior sill.
def split(poly,axis,gate,sign):
    inside,outside=[],[]
    if not poly:return inside,outside
    for a,b in zip(poly, poly[1:]+poly[:1]):
        i=sign*(a[axis]-gate);j=sign*(b[axis]-gate)
        (inside if i>=0. else outside).append(a)
        if (i>=0.)!=(j>=0.):
            t=i/(i-j); v=[a[k]+(b[k]-a[k])*t for k in range(12)]
            inside.append(v);outside.append(v)
    return inside,outside

out=array('f');cut=0
for i in range(0,len(d),36):
    tri=[list(d[j:j+12]) for j in range(i,i+36,12)]
    X,Y,Z=zip(*(v[:3] for v in tri))
    if tri[0][11]!=4 or min(Y)<.95 or max(Y)>1.10 or min(v[9] for v in tri)<.92 or min(X)>.80 or max(X)<-.80 or min(Z)>.69 or max(Z)<-1.07:
        out.extend(d[i:i+36]);continue
    left=tri; kept=[]
    for axis,gate,sign in [(0,-.80,1),(0,.80,-1),(2,-1.07,1),(2,.69,-1)]:
        left,rem=split(left,axis,gate,sign)
        if len(rem)>=3:kept.append(rem)
    if len(left)<3:
        out.extend(d[i:i+36]);continue
    cut+=1
    for poly in kept:
        for j in range(1,len(poly)-1):
            for v in (poly[0],poly[j],poly[j+1]):out.extend(v)
assert 65<cut<135,cut
m=Mesh({})
light=(.11,.108,.098); dark=(.061,.063,.061)
# Actual cabin floor with side liners, parcel shelf, and cowl beneath the retained outer sill.
m.quad([(-.81,.205,-1.09),(-.81,.205,.72),(.81,.205,.72),(.81,.205,-1.09)],dark,7,(0,1,0))
for s in (-1.,1.):
    m.quad([(s*.79,.205,.70),(s*.79,.205,-1.08),(s*.81,.990,-1.075),(s*.81,.978,.70)],light,7,(-s,0,0))
    m.quad([(s*.795,.95,-1.075),(s*.795,.938,.70),(s*.82,.982,.70),(s*.82,.994,-1.075)],dark,7,(0,1,0))
m.quad([(-.81,.91,-1.08),(-.81,.84,-.92),(.81,.84,-.92),(.81,.91,-1.08)],light,7,(0,1,0))
m.quad([(-.80,.21,-1.08),(.80,.21,-1.08),(.80,.91,-1.08),(-.80,.91,-1.08)],dark,7,(0,0,1))
m.quad([(-.80,.21,.69),(-.80,1.00,.69),(.80,1.00,.69),(.80,.21,.69)],dark,7,(0,0,-1))
# Bridges the exposed dash to the untouched bonnet edge but leaves the feet below.
m.quad([(-.792,1.063,.47),(-.80,1.005,.70),(.80,1.005,.70),(.792,1.063,.47)],light,7,(0,1,0))
out.extend(m.dst);batches[0]=out
print('Cabin fitted',counts,'clipped upper-deck faces',cut,write(dst,batches),'triangles')

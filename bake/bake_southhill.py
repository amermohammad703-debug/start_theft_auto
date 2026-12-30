#!/usr/bin/env python3
"""South Hill: angled alleys climbing inland from the southern Corniche. Original layout.
Writes southhill.rwg, southhill.txt and south_paths.inc."""
import math,random,struct,sys
from pathlib import Path
root=Path(sys.argv[1])/'world'
rng=random.Random(1931)
out={};rows=[]
def tri(a,b,c,col,n,kind,uv=((0,0),(0,0),(0,0))):
    out.setdefault(0,[]).extend([[*p,*t,*col,*n,kind] for p,t in zip((a,b,c),uv)])
def quad(a,b,c,d,col,n,kind,uv=((0,0),(0,0),(0,0),(0,0))):
    tri(a,b,c,col,n,kind,(uv[0],uv[1],uv[2]));tri(a,c,d,col,n,kind,(uv[0],uv[2],uv[3]))
# (points, half width)
PATHS=[([(-23.0,-122.0),(-12.0,-122.0),(-4.0,-130.0),(2.2,-130.0)],2.0),
       ([(-12.0,-122.0),(-13.0,-111.0),(-5.0,-104.0),(2.2,-104.0)],1.4),
       ([(-4.0,-130.0),(-11.0,-143.0),(-8.0,-158.0),(2.5,-170.0)],1.5),
       ([(2.2,-104.0),(2.2,-130.0),(2.5,-150.0),(2.5,-170.0)],1.6),
       ([(-13.0,-111.0),(-15.4,-102.0)],1.2),
       ([(-11.0,-143.0),(-15.4,-155.0),(-13.0,-175.0)],1.25)]
PLAZA=(-4.0,-130.0,4.2)
LOT=(-17.7,-177.7,5.8,-100.3)
# The ground climbs east from the shop backs to a level crest.
BASE,TOP=.088,4.5
def H(x):return BASE+(TOP-BASE)*min(1,max(0,(x+17.9)/17.9))
SEGS=[(a,b,w) for pts,w in PATHS for a,b in zip(pts,pts[1:])]
def seg_dist(p,a,b):
    ax,az=a;dx,dz=b[0]-ax,b[1]-az
    t=max(0,min(1,((p[0]-ax)*dx+(p[1]-az)*dz)/(dx*dx+dz*dz)))
    return math.hypot(p[0]-ax-dx*t,p[1]-az-dz*t)
def rect(cx,cz,w,d,ang):
    c,s=math.cos(ang),math.sin(ang)
    return [(cx+c*u-s*v,cz+s*u+c*v) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
def samples(r,step=.3):
    for k in range(4):
        a,b=r[k],r[(k+1)%4];m=max(1,int(math.dist(a,b)/step))
        for i in range(m):yield (a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m)
    for u in (.25,.5,.75):
        for v in (.25,.5,.75):
            yield tuple(r[0][i]+(r[1][i]-r[0][i])*u+(r[3][i]-r[0][i])*v for i in (0,1))
def overlap(a,b,gap):
    for r in (a,b):
        for k in range(4):
            ex,ez=r[(k+1)%4][0]-r[k][0],r[(k+1)%4][1]-r[k][1];l=math.hypot(ex,ez);nx,nz=-ez/l,ex/l
            pa=[x*nx+z*nz for x,z in a];pb=[x*nx+z*nz for x,z in b]
            if max(pa)+gap<=min(pb) or max(pb)+gap<=min(pa):return False
    return True
def legal(r):
    if any(not(LOT[0]<=x<=LOT[2] and LOT[1]<=z<=LOT[3]) for x,z in r):return False
    for p in samples(r):
        if math.hypot(p[0]-PLAZA[0],p[1]-PLAZA[1])<PLAZA[2]:return False
        if any(seg_dist(p,a,b)<w for a,b,w in SEGS):return False
    return True
houses=[]
for size in (1.0,.78,.58,.45):
    for _ in range(5000):
        cx,cz=rng.uniform(LOT[0],LOT[2]),rng.uniform(LOT[1],LOT[3])
        a,b,w=min(SEGS,key=lambda s:seg_dist((cx,cz),s[0],s[1]))
        ang=math.atan2(b[1]-a[1],b[0]-a[0])+rng.uniform(-.09,.09)
        r=rect(cx,cz,rng.uniform(3.4,6.0)*size,rng.uniform(3.0,4.8)*size,ang)
        if legal(r) and not any(overlap(r,h,.06) for h,_ in houses):houses.append((r,(a,b)))
# Ground.
DIRT=(.43,.36,.27)
def slope(x0,z0,x1,z1,col,lift=0.):
    ya,yb=H(x0)+lift,H(x1)+lift;l=math.hypot(x1-x0,yb-ya)
    quad((x0,ya,z0),(x0,ya,z1),(x1,yb,z1),(x1,yb,z0),col,((ya-yb)/l,(x1-x0)/l,0),2.)
z=-178.
while z<-100-1e-6:
    x=-17.9
    while x<6-1e-6:
        x1=min(x+2.3,6.);z1=min(z+2.3,-100.)
        if x<0<x1:x1=0.
        k=rng.uniform(.9,1.08);slope(x,z,x1,z1,tuple(c*k for c in DIRT));x=x1
    z+=2.3
# Paved way in from the Corniche.
slope(-23.5,-128.6,-17.9,-115.6,(.55,.52,.45),0.)
for a,b,w in SEGS:
    dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);sx,sz=-dz/l*.17,dx/l*.17;n=int(l)+1
    lift=.017+rng.random()*.004
    for i in range(n):
        p=(a[0]+dx*i/n,a[1]+dz*i/n);q=(a[0]+dx*(i+1)/n,a[1]+dz*(i+1)/n)
        quad((p[0]-sx,H(p[0]-sx)+lift,p[1]-sz),(p[0]+sx,H(p[0]+sx)+lift,p[1]+sz),(q[0]+sx,H(q[0]+sx)+lift,q[1]+sz),(q[0]-sx,H(q[0]-sx)+lift,q[1]-sz),(.30,.26,.21),(0,1,0),2.)
def block(r,y1,step=.4):
    lo,hi=min(p[1] for p in r),max(p[1] for p in r);n=max(1,int(math.ceil((hi-lo)/step)))
    for i in range(n):
        z0,z1=lo+(hi-lo)*i/n,lo+(hi-lo)*(i+1)/n;xs=[x for x,z in r if z0<=z<=z1]
        for k in range(4):
            (ax,az),(bx,bz)=r[k],r[(k+1)%4]
            for zz in (z0,z1):
                if abs(bz-az)>1e-6 and 0<=(zz-az)/(bz-az)<=1:xs.append(ax+(bx-ax)*(zz-az)/(bz-az))
        if xs and max(xs)-min(xs)>.05:rows.append('block %.3f 0 %.3f %.3f %.2f %.3f'%(min(xs),z0,max(xs),y1,z1))
def box(x0,y0,z0,x1,y1,z1,col,kind=2.):
    c=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    for ids,n in (((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))):
        quad(*(c[i] for i in ids),col,n,kind)
def face(a,b,n,u0,u1,y0,y1,off,col,kind=2.,floor=None):
    # A rectangle on the wall from a to b, pushed out by off. Without a floor level it follows the slope.
    l=math.dist(a,b);dx,dz=(b[0]-a[0])/l,(b[1]-a[1])/l
    xz=lambda u:(a[0]+dx*u+n[0]*off,a[1]+dz*u+n[1]*off)
    def p(u,y):
        x,z=xz(u);return (x,y+(H(x) if floor is None else floor),z)
    quad(p(u0,y0),p(u1,y0),p(u1,y1),p(u0,y1),col,(n[0],0,n[1]),kind,((u0/29,y0/18.6),(u1/29,y0/18.6),(u1/29,y1/18.6),(u0/29,y1/18.6)))
def wall(a,b,n,y1,off,col,kind):
    # From the sloping ground up to a level line.
    l=math.dist(a,b);dx,dz=(b[0]-a[0])/l,(b[1]-a[1])/l;m=int(l/1.5)+1
    def at(u,y):return (a[0]+dx*u+n[0]*off,y,a[1]+dz*u+n[1]*off)
    for i in range(m):
        u0,u1=l*i/m,l*(i+1)/m
        g0,g1=H(a[0]+dx*u0)-.05,H(a[0]+dx*u1)-.05
        quad(at(u0,g0),at(u1,g1),at(u1,y1),at(u0,y1),col,(n[0],0,n[1]),kind,((u0/29,g0/18.6),(u1/29,g1/18.6),(u1/29,y1/18.6),(u0/29,y1/18.6)))
WALLS=[(.66,.56,.42),(.58,.45,.35),(.55,.58,.52),(.70,.64,.52),(.50,.39,.31),(.45,.52,.58),(.68,.50,.36),(.61,.60,.55)]
DOORS=[(.18,.28,.33),(.30,.18,.11),(.16,.30,.22),(.40,.16,.12)]
for i,(r,(sa,sb)) in enumerate(houses):
    h=rng.choice((2.7,3.0,3.1,3.4,5.2,5.6));col=WALLS[rng.randrange(len(WALLS))]
    cx=sum(p[0] for p in r)/4;cz=sum(p[1] for p in r)/4
    walls=[]
    base=max(H(x) for x,z in r)
    for k in range(4):
        a,b=r[k],r[(k+1)%4];l=math.dist(a,b);nx,nz=(b[1]-a[1])/l,-(b[0]-a[0])/l
        if (((a[0]+b[0])/2-cx)*nx+((a[1]+b[1])/2-cz)*nz)<0:nx,nz=-nx,-nz
        shade=rng.uniform(.93,1.05);wall(a,b,(nx,nz),base+h,0,tuple(c*shade for c in col),9.)
        face(a,b,(nx,nz),0,l,0,.55,.012,tuple(c*.62 for c in col),9.)     # damp, dirty footing
        face(a,b,(nx,nz),0,l,h,h+.28,.03,tuple(c*.80 for c in col),floor=base)        # parapet
        mid=((a[0]+b[0])/2+nx*1.2,(a[1]+b[1])/2+nz*1.2)
        walls.append((min(seg_dist(mid,s,t)-w for s,t,w in SEGS),k,a,b,l,(nx,nz)))
    quad(*[(x,base+h,z) for x,z in r],(.36,.33,.29),(0,1,0),2.)
    walls.sort()
    for rank,(_,k,a,b,l,nrm) in enumerate(walls[:2]):
        if l<1.5:continue
        floors=2 if h>4.5 else 1
        if rank==0:
            u=rng.uniform(.3,max(.31,l-1.3))
            sill=H(a[0]+(b[0]-a[0])*(u+.5)/l)
            face(a,b,nrm,u-.07,u+1.02,0,2.17,.02,(.72,.68,.58),floor=sill);face(a,b,nrm,u,u+.95,0,2.1,.03,rng.choice(DOORS),floor=sill)
            spots=[v for v in (u-1.35,u+1.45) if .2<v<l-1.1]
        else:spots=[v for v in (l*.18,l*.62) if v<l-1.1]
        for f in range(floors):
            for v in (spots if f==0 else [l*.16,l*.60]):
                if v+.95>l-.1:continue
                y=1.05+f*2.45
                face(a,b,nrm,v-.06,v+.96,y-.06,y+1.01,.02,(.74,.70,.60),floor=base);face(a,b,nrm,v,v+.9,y,y+.95,.03,(.11,.14,.17),floor=base)
                face(a,b,nrm,v+.43,v+.47,y,y+.95,.04,(.55,.50,.40),floor=base)
                if rng.random()<.5:face(a,b,nrm,v-.36,v-.06,y,y+.95,.045,(.22,.36,.33),floor=base)
        if rank==0 and rng.random()<.45 and l>2.4:
            dx,dz=(b[0]-a[0])/l,(b[1]-a[1])/l;tint=rng.choice(((.45,.33,.25),(.34,.38,.42),(.55,.22,.16)))
            p=lambda t,o,y:(a[0]+dx*t+nrm[0]*o,y+base,a[1]+dz*t+nrm[1]*o)
            for o0,o1 in ((0,.55),):
                quad(p(.2,o0,2.62),p(l-.2,o0,2.62),p(l-.2,o1,2.36),p(.2,o1,2.36),tint,(0,1,0),2.)
                quad(p(.2,o1,2.355),p(l-.2,o1,2.355),p(l-.2,o0,2.615),p(.2,o0,2.615),tuple(c*.6 for c in tint),(0,-1,0),2.)
    if rng.random()<.55:
        tank=rng.choice(((.62,.64,.62),(.12,.13,.14),(.55,.30,.18)))
        box(cx-.45,base+h,cz-.45,cx+.45,base+h+.3,cz+.45,(.25,.23,.20));box(cx-.5,base+h+.3,cz-.5,cx+.5,base+h+1.25,cz+.5,tank)
    block(r,base+h)
# Washing lines strung across the alleys.
CLOTH=((.75,.73,.68),(.58,.16,.13),(.17,.33,.52),(.70,.55,.18),(.24,.45,.30),(.46,.28,.45))
for a,b,w in SEGS:
    dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);ux,uz=dx/l,dz/l
    s=2.2
    while s<l-1.2:
        px,pz=a[0]+ux*s,a[1]+uz*s
        if px>-16.5:
            span=w+.35;at=lambda t,y:(px-uz*t,y,pz+ux*t)
            y=H(px)+3.85+rng.uniform(-.1,.3)
            quad(at(-span,y),at(span,y),at(span,y+.02),at(-span,y+.02),(.12,.11,.10),(ux,0,uz),2.)
            t=-span+.35
            while t<span-.6:
                cw=rng.uniform(.25,.45);ch=rng.uniform(.28,.55);col=rng.choice(CLOTH)
                quad(at(t,y-ch),at(t+cw,y-ch),at(t+cw,y),at(t,y),col,(-ux,0,-uz),2.)
                back=lambda t,y:(at(t,y)[0]+ux*.02,y,at(t,y)[2]+uz*.02)
                quad(back(t,y),back(t+cw,y),back(t+cw,y-ch),back(t,y-ch),col,(ux,0,uz),2.)
                t+=cw+rng.uniform(.18,.55)
        s+=rng.uniform(6.0,8.5)
# The way up is a stepped street: pale stone treads across the slope read as a climb, not a bank of earth.
def tread(a,b,w):
    dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);ux,uz=dx/l,dz/l;sx,sz=-uz*w*.86,ux*w*.86
    d=0.
    while d<l-.2:
        for d0,d1,col,lift in ((d,d+.52,(.50,.45,.36),.030),(d+.52,min(l,d+.72),(.34,.30,.24),.032)):
            p=(a[0]+ux*d0,a[1]+uz*d0);q=(a[0]+ux*d1,a[1]+uz*d1)
            v=[(x,H(x)+lift,z) for x,z in ((p[0]-sx,p[1]-sz),(p[0]+sx,p[1]+sz),(q[0]+sx,q[1]+sz),(q[0]-sx,q[1]-sz))]
            quad(*v,col,(0,1,0),2.)
        d+=.72
tread((-17.9,-122.),(-12.,-122.),2.0);tread((-12.,-122.),(-4.,-130.),2.0)
# Stone walls close the quarter.
STONE=(.50,.42,.32)
for p,q,n in (((-17.9,-100.),(6.,-100.),(0,-1)),((-17.9,-178.),(6.,-178.),(0,1))):
    for u,v in (((p[0],p[1]),(0.,p[1])),((0.,p[1]),(q[0],q[1]))):
        m=int((v[0]-u[0])/2)+1
        for i in range(m):
            x0,x1=u[0]+(v[0]-u[0])*i/m,u[0]+(v[0]-u[0])*(i+1)/m
            quad((x0,H(x0)-.1,p[1]),(x1,H(x1)-.1,p[1]),(x1,H(x1)+1.6,p[1]),(x0,H(x0)+1.6,p[1]),STONE,(n[0],0,n[1]),9.)
    rows.append('block -17.9 0 %g 6 %g %g'%(p[1]-.15,TOP+1.6,p[1]+.15))
box(6.,-.1,-178.15,6.3,TOP+.9,-99.85,STONE,9.)
# A second row of houses above the crest, so the climb ends in a skyline and not a blank wall.
z=-178.
while z<-118:
    z1=min(z+rng.uniform(3.4,6.2),-100.);h=rng.choice((2.9,3.3,4.6,5.4,6.1));col=WALLS[rng.randrange(len(WALLS))]
    a,b=(6.8,z),(6.8,z1-.12);l=math.dist(a,b)
    box(6.8,TOP-.1,z,11.,TOP+h,z1-.12,col,9.);face(a,b,(-1,0),0,l,h,h+.26,.03,tuple(c*.78 for c in col),floor=TOP)
    for f in range(2 if h>4.5 else 1):
        for u in (l*.14,l*.60):
            y=1.15+f*2.4
            face(a,b,(-1,0),u-.06,u+.96,y-.06,y+1.01,.02,(.74,.70,.60),floor=TOP);face(a,b,(-1,0),u,u+.9,y,y+.95,.03,(.11,.14,.17),floor=TOP)
    z=z1
rows.append('block 6 0 -178.15 6.3 %g -99.85'%(TOP+2))
rows.append('block 3.9 0 -116.1 6 %g -104.9'%(TOP+2))
d=bytearray(struct.pack('<II',struct.unpack_from('<I',(root/'seafront.rwg').read_bytes())[0],len(out)))
for t,v in out.items():
    d+=struct.pack('<II',t,len(v))
    for q in v:d+=struct.pack('<12f',*q)
(root/'southhill.rwg').write_bytes(d)
head=['district -23.5 -178 6.3 -100 South Hill','mesh southhill.rwg','walk -23.5 -128.6 -17.9 -115.6','walk -17.9 -178 6 -100',
      'flat -23.5 -128.6 -17.9 -115.6 0.088','ramp_x -17.9 -178 0 -100 0.088 %g'%TOP,'flat 0 -178 6 -100 %g'%TOP,
      'sidewalk_loop 1.0 -127 3.5 -107 0.9 0.8 1 3','sidewalk_loop 1.0 -127 3.5 -107 0.9 0.8 1 24']
(root/'southhill.txt').write_text('\n'.join(head+rows)+'\n')
Path(sys.argv[2]).write_text(''.join('{%.2ff,%.2ff,%.2ff,%.2ff,%.2ff},\n'%(a[0],a[1],b[0],b[1],w*2) for a,b,w in SEGS))
print('houses',len(houses),'vertices',sum(map(len,out.values())),'blocks',sum(r.startswith('block') for r in rows))

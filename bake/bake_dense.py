#!/usr/bin/env python3
"""The first city filled in: whatever ground the other bakes left bare gets forked, wandering alleys and
houses packed along them. Original layout. bake_dense.py ASSETS writes world/dense.rwg and dense.txt, and
dense_paths.inc beside itself for the city map. Run after bake_east.py and bake_port.py. Safe to run again."""
import math,random,struct,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
here=Path(__file__).resolve().parent
src=(here/'bake_islands.py').read_text();east=(here/'bake_east.py').read_text()
A=Path(sys.argv[1]);root=A/'world'
def part(text,a,b):exec(text[text.index(a):text.index(b)],globals())
part(src,'def load(p):','# ---- the Corniche no longer')
part(src,'rng=random.Random(2029)',"# ---- the islands' coasts")
part(src,'def inside(poly,x,z):','def ground(poly,y,col):')
rng.seed(77)
Y=.012
def H(z):return Y
part(east,'CITY=[','# Ground under whatever')
part(east,'LOT=[','def spline(p,step=3.6):')
part(east,'def spline(p,step=3.6):','HALF=4.2')
part(east,'def ribbon(pts,o0,o1','for n,r in enumerate(ROADS):')
part(east,'def seg_dist(p,a,b):','def road_d(p)')
part(east,'def rect(','PLAZAS=')

# ---- what is already there, on a one metre grid
X0,Z0,NX,NZ=-48,-212,258,384
def px(x,z):return (x-X0,z-Z0)
mask=Image.new('1',(NX,NZ),0);d=ImageDraw.Draw(mask)
names=['market_open_sea.rwg']
for name in ('layout','seafront','alleys','hills','southhill','terrace_ridge','port'):
    for line in (root/(name+'.txt')).read_text().split('\n'):
        p=line.split()
        if not p:continue
        if p[0]=='mesh' and p[1]!='market_open.rwg' and (root/p[1]).exists():names.append(p[1])
for line in (root/'east.txt').read_text().split('\n'):
    p=line.split()
    if p and p[0]=='road_link':
        a,b,c,e,w=map(float,p[1:]);d.line([px(a,b),px(c,e)],fill=1,width=int(2*w+3))
for f in sorted(set(names)):
    for v in load(root/f)[1].values():
        for i in range(0,len(v),3):
            t=v[i:i+3]
            if max(q[1] for q in t)<.5:continue
            d.polygon([px(q[0],q[2]) for q in t],fill=1,outline=1)
walks=[];roads=[]
for name in ('layout','seafront','alleys','hills','southhill','terrace_ridge','east','port'):
    for line in (root/(name+'.txt')).read_text().split('\n'):
        p=line.split()
        if not p:continue
        if p[0] in ('walk','drive','flat','ramps','ramp_x','district','block'):
            if p[0]=='block':a,c,e,g=float(p[1]),float(p[3]),float(p[4]),float(p[6])
            else:a,c,e,g=map(float,p[1:5])
            if p[0]=='walk':walks.append((a,c,e,g))
            if p[0]=='flat' and float(p[5])<.2:continue
            if p[0]!='district':d.rectangle([px(a,c),px(e,g)],fill=1)
d.polygon([px(*p) for p in LOT],fill=1)
grown=mask.convert('L').filter(ImageFilter.MaxFilter(3)).load()
def free(x,z):
    i,j=int(x-X0),int(z-Z0)
    if not(0<=i<NX and 0<=j<NZ) or grown[i,j] or x<-42 or z<-185 or (101<x<119 and z<-10):return False
    return all(inside(CITY,x+a,z+b) for a,b in ((-3,0),(3,0),(0,-3),(0,3)))
F={(i,j) for i in range(NX) for j in range(NZ) if free(X0+i+.5,Z0+j+.5)}
def isfree(x,z):return (int(math.floor(x-X0)),int(math.floor(z-Z0))) in F
if '--mask' in sys.argv:
    im=Image.new('RGB',(NX,NZ),(0,0,0));q=im.load()
    for i in range(NX):
        for j in range(NZ):q[NX-1-i,NZ-1-j]=(0,200,0) if (i,j) in F else (90,90,90) if grown[i,j] else (30,30,90)
    im.resize((NX*3,NZ*3),Image.NEAREST).save('/tmp/isl/mask.png')

# ---- places an alley can start from: anywhere already walkable beside bare ground
starts=[]
for a,c,e,g in walks:
    for x,z,dx,dz in [(x,c,0,-1) for x in range(int(a)+2,int(e),7)]+[(x,g,0,1) for x in range(int(a)+2,int(e),7)]+[(a,z,-1,0) for z in range(int(c)+2,int(g),7)]+[(e,z,1,0) for z in range(int(c)+2,int(g),7)]:
        for k in range(1,6):
            if isfree(x+dx*k,z+dz*k):starts.append(((x,z),(x+dx*k,z+dz*k),math.atan2(dz,dx)));break
rng.shuffle(starts)
lanes=[];links=[]
def segs():return [(a,b) for p,w in lanes for a,b in zip(p,p[1:])]
def room(a,b,w,skip):
    l=math.dist(a,b);n=max(2,int(l))
    nx,nz=-(b[1]-a[1])/l,(b[0]-a[0])/l
    for i in range(n+1):
        x,z=a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n
        for o in (-w-.3,0,w+.3):
            if not isfree(x+nx*o,z+nz*o):return False
    for s,t in segs():
        if (s,t) in skip:continue
        if seg_dist(b,s,t)<12.5:return False
    return True
def grow(at,ang,w,depth):
    path=[at];goal=ang
    for step in range(rng.randrange(5,15)):
        for turn in (0,.45,-.45,.9,-.9,1.35,-1.35):
            h=goal+turn+rng.uniform(-.35,.35);a=path[-1];b=(a[0]+4.5*math.cos(h),a[1]+4.5*math.sin(h))
            own=list(zip(path,path[1:]))[-3:]
            # ignore the lane we are branching from while still close to it
            near={(s,t) for s,t in segs() if len(path)<4 and seg_dist(at,s,t)<1.}
            if room(a,b,w,near) and all(seg_dist(b,s,t)>10 for s,t in list(zip(path,path[1:]))[:-3]):
                path.append(b);goal=goal*.6+h*.4;break
        else:break
    if len(path)<3:return False
    lanes.append((path,w))
    for k in range(2,len(path),2):
        h=math.atan2(path[k][1]-path[k-1][1],path[k][0]-path[k-1][0])
        side=rng.choice((-1,1))
        if depth<5:grow(path[k],h+side*rng.uniform(1.2,1.9),max(1.15,w-.2),depth+1)
    return True
for p0,p1,ang in starts:
    if any(math.dist(p1,q)<16 for p,w in lanes for q in p):continue
    if grow(p1,ang,1.6,0):links.append((p0,p1))
# pockets no alley reached from an edge get a short way of their own if they touch one
for _ in range(4000):
    if not lanes:break
    p,w=rng.choice(lanes);k=rng.randrange(1,len(p))
    h=math.atan2(p[k][1]-p[k-1][1],p[k][0]-p[k-1][0])+rng.choice((-1,1))*rng.uniform(1.2,1.9)
    grow(p[k],h,1.2,4)
ALLEYS=lanes;SEGS=[(a,b,w) for p,w in lanes for a,b in zip(p,p[1:])]+[(a,b,1.6) for a,b in links]

# ---- the ground: bare earth over all of it, the lanes worn pale
def rects(cells):
    left=set(cells);out_=[]
    while left:
        j,i=min((j,i) for i,j in left);w=1
        while (i+w,j) in left:w+=1
        h=1
        while all((i+k,j+h) in left for k in range(w)):h+=1
        for a in range(w):
            for b in range(h):left.discard((i+a,j+b))
        out_.append((X0+i,Z0+j,X0+i+w,Z0+j+h))
    return out_
# Coarse two metre cells keep the walk list short.
C={(i//2,j//2) for i,j in F if all(((i//2)*2+a,(j//2)*2+b) in F for a in (0,1) for b in (0,1))}
def coarse(cells):
    left=set(cells);out_=[]
    for j,i in sorted((j,i) for i,j in cells):
        if (i,j) not in left:continue
        w=1
        while (i+w,j) in left:w+=1
        h=1
        while all((i+k,j+h) in left for k in range(w)):h+=1
        for a in range(w):
            for b in range(h):left.discard((i+a,j+b))
        out_.append((X0+2*i,Z0+2*j,X0+2*(i+w),Z0+2*(j+h)))
    return out_
ground_=coarse(C)
for x0,z0,x1,z1 in ground_:
    nx,nz=max(1,int((x1-x0)/7)),max(1,int((z1-z0)/7))
    for a in range(nx):
        for b in range(nz):
            k=rng.uniform(.95,1.05)
            flat(x0+(x1-x0)*a/nx,z0+(z1-z0)*b/nz,x0+(x1-x0)*(a+1)/nx,z0+(z1-z0)*(b+1)/nz,.004,tuple(c*k for c in (.42,.37,.28)))
for i,(p,w) in enumerate(lanes):
    q=spline(p,2.4);ribbon(q,-w,w,.016+i%5*.002,(.36,.31,.24) if w<1.5 else (.30,.29,.27))
    if w>=1.5:
        for s in (-1,1):ribbon(q,s*(w-.2),s*w,.028+i%3*.001,FLAG)
for a,b in links:ribbon([a,b],-1.6,1.6,.027,(.34,.30,.24))

# ---- houses
def near(x,z):return min(SEGS,key=lambda s:seg_dist((x,z),s[0],s[1])-s[2])
grid={}
for s in SEGS:
    a,b,w=s;l=math.dist(a,b)
    for k in range(int(l//4)+2):
        t=min(1,k*4/l);x,z=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
        grid.setdefault((int(x//12),int(z//12)),set()).add(s)
def local(x,z):return set().union(*[grid.get((int(x//12)+a,int(z//12)+b),set()) for a in (-1,0,1) for b in (-1,0,1)])
houses=[];at={}
def legal(r):
    cx,cz=sum(p[0] for p in r)/4,sum(p[1] for p in r)/4;L=local(cx,cz)
    for p in samples(r):
        if not isfree(*p) or any(seg_dist(p,a,b)<w+.15 for a,b,w in L):return False
    return True
CELLS=sorted(F)
for size,tries in ((1.25,1.1),(1.0,1.1),(.78,1.0),(.62,.8)):
    for _ in range(int(len(F)*tries/14)):
        i,j=CELLS[rng.randrange(len(CELLS))];x,z=X0+i+rng.random(),Z0+j+rng.random()
        L=local(x,z)
        a,b,w=min(L or SEGS,key=lambda s:seg_dist((x,z),s[0],s[1])-s[2])
        ang=math.atan2(b[1]-a[1],b[0]-a[0])+rng.uniform(-.08,.08)
        # ground no alley reached still gets homes, turned any which way
        if seg_dist((x,z),a,b)-w>9:ang+=rng.uniform(-.5,.5)
        r=rect(x,z,rng.uniform(4.0,6.6)*size,rng.uniform(3.6,5.2)*size,ang)
        k=(int(x//10),int(z//10))
        if legal(r) and not any(overlap(r,h,1.1) for a_ in (-1,0,1) for b_ in (-1,0,1) for h in at.get((k[0]+a_,k[1]+b_),())):
            houses.append(r);at.setdefault(k,[]).append(r)
def boxes(r,step=1.):
    xs=[p[0] for p in r];zs=[p[1] for p in r];lo,hi=min(zs),max(zs);n=max(1,int(math.ceil((hi-lo)/step)))
    ex,ez=r[1][0]-r[0][0],r[1][1]-r[0][1]
    if abs(ez)<.09*abs(ex) or abs(ex)<.09*abs(ez):return [(min(xs)+.08,lo+.08,max(xs)-.08,hi-.08)]
    o=[]
    for i in range(n):
        z0,z1=lo+(hi-lo)*i/n,lo+(hi-lo)*(i+1)/n;mid=(z0+z1)/2;x_=[]
        for k in range(4):
            (ax,az),(bx,bz)=r[k],r[(k+1)%4]
            if abs(bz-az)>1e-6 and 0<=(mid-az)/(bz-az)<=1:x_.append(ax+(bx-ax)*(mid-az)/(bz-az))
        if x_ and max(x_)-min(x_)>.3:o.append((min(x_),z0,max(x_),z1))
    return o
def stepped_block(r,y0,y1):
    for a,b,c,e in boxes(r):block(a,y0,b,c,y1,e)
# no home may seal ground off: flood in from the walkable streets and take out any house that closes a way
def flood(solid):
    im=Image.new('1',(NX*2,NZ*2),0);dd=ImageDraw.Draw(im)
    for h in solid:
        for a,b,c,e in boxes(h):dd.rectangle([(a-X0)*2,(b-Z0)*2,(c-X0)*2-1,(e-Z0)*2-1],fill=1)
    g=im.convert('L').filter(ImageFilter.MaxFilter(3)).load()
    open_={(2*i+a,2*j+b) for i,j in F for a in (0,1) for b in (0,1) if not g[2*i+a,2*j+b]}
    todo=[(i,j) for i,j in open_ if any(a<=X0+i/2<=c and e_<=Z0+j/2<=f for a,e_,c,f in near_walk)]
    seen=set(todo)
    while todo:
        i,j=todo.pop()
        for q in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
            if q in open_ and q not in seen:seen.add(q);todo.append(q)
    return seen,open_
# the streets themselves, but not the cells the alleys pass through
near_walk=[(a-2.6,c-2.6,e+2.6,g+2.6) for a,c,e,g in walks]
bare,_=flood([]);print('bare reach',len(bare),len(_))
removed=0
for _ in range(60):
    seen,open_=flood(houses)
    lost=(bare&open_)-seen
    if len(lost)<60:break
    bad=[]
    for h in houses:
        cx,cz=sum(p[0] for p in h)/4,sum(p[1] for p in h)/4
        ring={(int((x+(x-cx)*.0+a-X0)*2),int((z+b-Z0)*2)) for x,z in samples(h) for a,b in ((-1.3,0),(1.3,0),(0,-1.3),(0,1.3))}
        if ring&lost and ring&seen:bad.append(h)
    if not bad:break
    drop=rng.sample(bad,max(1,len(bad)//3))
    houses=[h for h in houses if h not in drop];removed+=len(drop)
at={}
for h in houses:at.setdefault((int(sum(p[0] for p in h)/4//10),int(sum(p[1] for p in h)/4//10)),[]).append(h)
print('removed to keep ways open',removed)
LINES=SEGS
part(east,'def wallface','for r in houses:')
_loop=east[east.index('for r in houses:\n    h='):east.index('def bush(')]
exec(_loop,globals())
def clear(x,z,r):
    if not isfree(x,z) or any(seg_dist((x,z),a,b)<w+r for a,b,w in local(x,z)):return False
    k=(int(x//10),int(z//10))
    return not any(inside(h,x+a,z+b) for i in (-1,0,1) for j in (-1,0,1) for h in at.get((k[0]+i,k[1]+j),()) for a in (-r,0,r) for b in (-r,0,r))
part(east,'def bush(x,z,r,col):','def clear(x,z,r):')
trees=0
for _ in range(9000):
    i,j=CELLS[rng.randrange(len(CELLS))];x,z=X0+i+.5,Z0+j+.5
    if trees<18 and clear(x,z,1.3):
        palm(x,z,1.15+rng.random()*.55,rng.random()*6);block(x-.25,-.1,z-.25,x+.25,4.5,z+.25);trees+=1
    elif clear(x,z,.8) and rng.random()<.12:bush(x,z,rng.uniform(.3,.7),SCRUB)
lit=[]
for p,w in lanes:
    if w<1.5 or len(lit)>=14:continue
    for a,b in zip(p[2::4],p[3::4]):
        l=math.dist(a,b);nx,nz=-(b[1]-a[1])/l,(b[0]-a[0])/l
        x,z=a[0]+nx*(w-.15),a[1]+nz*(w-.15)
        if len(lit)<14 and all(math.dist((x,z),q)>30 for q in lit):
            lamp(x,z,-1 if nx>0 else 1,Y);block(x-.1,-.1,z-.1,x+.1,4.,z+.1);lit.append((x,z))
for x0,z0,x1,z1 in ground_:
    rows+=['walk %g %g %g %g'%(x0,z0,x1,z1),'flat %g %g %g %g %g'%(x0,z0,x1,z1,Y)]
for a,b in links:
    rows.append('walk %.2f %.2f %.2f %.2f'%(min(a[0],b[0])-1.6,min(a[1],b[1])-1.6,max(a[0],b[0])+1.6,max(a[1],b[1])+1.6))
rows=['mesh dense.rwg',*rows,*lamps]
save(root/'dense.rwg',load(root/'seafront.rwg')[0],out)
(root/'dense.txt').write_text('\n'.join(rows)+'\n')
(here/'dense_paths.inc').write_text(''.join('{%.1ff,%.1ff,%.1ff,%.1ff,%.1ff},\n'%(a[0],a[1],b[0],b[1],w*2) for a,b,w in SEGS))
print('free m2',len(F),'lanes',len(lanes),'links',len(links),'houses',len(houses),'palms',trees,'triangles',sum(map(len,out.values()))//3,'walk rects',len(ground_),'blocks',sum(r.startswith('block') for r in rows),'lamps',len(lamps))

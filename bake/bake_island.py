#!/usr/bin/env python3
"""Island one on Amer's own drawing (approved Dec 29): blue line = coast, red line = 3+3 highway, 2+2 roads
across it. island_geom.json holds the traced lines in world metres. Stage 1 lays the new land, the highway and
roads outside today's city, and a plain stone edge. Not yet: the cuts through East Hills and the docks, the
shore dressing (awaiting his OK), hills, houses. bake_island.py ASSETS, after bake_south.py."""
import json,math,random,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here/'bake_islands.py').read_text();east=(here/'bake_east.py').read_text()
A=Path(sys.argv[1]);root=A/'world'
def part(text,a,b):exec(text[text.index(a):text.index(b)],globals())
part(src,'def load(p):','# ---- the Corniche no longer')
part(src,'rng=random.Random(2029)',"# ---- the islands' coasts")
def H(z):return .012
part(east,'def ribbon(pts,o0,o1','for n,r in enumerate(ROADS):')
G=json.loads((here/'island_geom.json').read_text())
coast=[tuple(p) for p in G['coast']]
CITY_BOX=(-56.,-182.,197.,186.)
def in_city(x,z,m=0.):return CITY_BOX[0]-m<x<CITY_BOX[2]+m and CITY_BOX[1]-m<z<CITY_BOX[3]+m
def spans(z):
    xs=sorted(a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]) for a,b in zip(coast,coast[1:]) if (a[1]>z)!=(b[1]>z))
    return list(zip(xs[::2],xs[1::2]))
def merged(cells,c):
    # cells: set of (i,j); rows of runs, equal runs in neighbouring rows joined into one rectangle
    runs={}
    for j in sorted({j for _,j in cells}):
        xs=sorted(i for i,k in cells if k==j);a=xs[0]
        for p,q in zip(xs,xs[1:]+[None]):
            if q!=p+1:runs.setdefault((a,p+1),[]).append(j);a=q
    for (a,b),js in runs.items():
        s=js[0]
        for p,q in zip(js,js[1:]+[None]):
            if q!=p+1:yield a*c,s*c,b*c,(p+1)*c;s=q
# ---- the ground, and where feet may go on it (the harbour water inside today's box is left alone)
C=4.;land=set()
for j in range(-145,108):
    for x0,x1 in spans((j+.5)*C):
        for i in range(math.ceil(x0/C-.5),math.floor(x1/C-.5)+1):land.add((i,j))
# ground is drawn everywhere outside the city box; under the city's own ground where that already exists
new={(i,j) for i,j in land if not in_city((i+.5)*C,(j+.5)*C)}
def tint(c):return tuple(v*rng.uniform(.94,1.06) for v in c)
for x0,z0,x1,z1 in merged(new,C):
    n=max(1,int((x1-x0)/16+.99));m=max(1,int((z1-z0)/16+.99))
    for a in range(n):
        for b in range(m):
            flat(x0+(x1-x0)*a/n,z0+(z1-z0)*b/m,x0+(x1-x0)*(a+1)/n,z0+(z1-z0)*(b+1)/m,-.07,tint((.43,.39,.29)))
# where today's box holds no city, the same ground lies just under the city's own (never over the docks' water)
for x0,z0,x1,z1 in merged({(i,j) for i,j in land-new if not (55<(i+.5)*C<165 and (j+.5)*C>148)},C):
    n=max(1,int((x1-x0)/16+.99));m=max(1,int((z1-z0)/16+.99))
    for a_ in range(n):
        for b_ in range(m):
            flat(x0+(x1-x0)*a_/n,z0+(z1-z0)*b_/m,x0+(x1-x0)*(a_+1)/n,z0+(z1-z0)*(b_+1)/m,-.12,tint((.43,.39,.29)))
# ---- a plain stone edge all round; beach, rocks, cliffs and quay wait for his OK
for a,b in zip(coast,coast[1:]):
    if in_city((a[0]+b[0])/2,(a[1]+b[1])/2):continue
    l=math.dist(a,b)
    if l<.01:continue
    nx,nz=(b[1]-a[1])/l,-(b[0]-a[0])/l
    quad((a[0],-1.,a[1]),(b[0],-1.,b[1]),(b[0],-.03,b[1]),(a[0],-.03,a[1]),tint(STONE),(nx,0,nz),2.)
# ---- the shore as he approved it: sand in three places, a quay round the inlet, cliffs, rocks elsewhere
SAND=(.80,.70,.49);ROCK=(.36,.33,.28);CONCRETE=(.66,.65,.60);CLIFF=(.42,.31,.23)
K_=G['kind'];n=len(coast)-1
idx=list(range(0,n,3))+[n]
def inside_(x,z):return any(a<x<b for a,b in spans(z))
pts=[coast[i] for i in idx];kinds=[K_[i%n] for i in idx]
def inward(i):
    a,b=pts[(i-2)%(len(pts)-1)],pts[(i+2)%(len(pts)-1)];l=math.dist(a,b) or 1
    nx,nz=-(b[1]-a[1])/l,(b[0]-a[0])/l
    p=pts[i]
    return (nx,nz) if inside_(p[0]+nx*2,p[1]+nz*2) else (-nx,-nz)
N=[inward(i) for i in range(len(pts))]
def at(i,d,y):return (pts[i][0]+N[i][0]*d,y,pts[i][1]+N[i][1]*d)
# cliff height rises from nothing at each end of a run
def run_end(i,step):
    k=0
    while k<6 and kinds[(i+step*(k+1))%(len(pts)-1)]=='cliff':k+=1
    return k
H_=[(1.+min(run_end(i,1),run_end(i,-1))*.8+rng.uniform(-.5,1.4)) if kinds[i]=='cliff' else 0 for i in range(len(pts))]
def stone(px,pz,r,col):
    top_=(px+rng.uniform(-.3,.3),-.4+r*.8,pz+rng.uniform(-.3,.3))
    ring=[(px+r*math.cos(j*math.tau/5),-.6,pz+r*math.sin(j*math.tau/5)) for j in range(5)]
    t=tuple(c*rng.uniform(.8,1.15) for c in col)
    for j in range(5):tri(ring[j],ring[(j+1)%5],top_,t,normal(ring[j],ring[(j+1)%5],top_),2.)
def both(a,b,c,d,col):   # seen from either side whatever way the coast runs
    face4(a,b,c,d,col)
    if normal(a,b,c)[1]<0:face4(d,c,b,a,col)
gone=0.;counts={}
for i in range(len(pts)-1):
    j=i+1;k=kinds[i];a,b=pts[i],pts[j]
    if in_city((a[0]+b[0])/2,(a[1]+b[1])/2):continue
    counts[k]=counts.get(k,0)+1;l=math.dist(a,b);gone+=l
    if k=='sand':
        both(at(i,0,-.05),at(j,0,-.05),at(j,19,-.055),at(i,19,-.055),tint(SAND))
        both(at(i,-5,-.62),at(j,-5,-.62),at(j,0,-.05),at(i,0,-.05),tint(SAND))
    elif k=='quay':
        both(at(i,0,-.03),at(j,0,-.03),at(j,9,-.045),at(i,9,-.045),tint(CONCRETE))
        both(at(i,0,-1.),at(j,0,-1.),at(j,0,-.03),at(i,0,-.03),tint(STONE))
        if int(gone//9)!=int((gone-l)//9):
            x,_,z=at(i,1.3,0);box(x-.22,-.05,z-.22,x+.22,.62,z+.22,(.16,.17,.18),4.);block(x-.25,0,z-.25,x+.25,.7,z+.25)
    elif k=='cliff':
        c0,c1=at(i,1.6,H_[i]),at(j,1.6,H_[j])
        both(at(i,-1,-1.),at(j,-1,-1.),c1,c0,tint(CLIFF))
        both(c0,c1,at(j,8,-.05),at(i,8,-.05),tint(tuple(v*1.15 for v in CLIFF)))
        for t in (.25,.75):
            x=a[0]+(b[0]-a[0])*t+(N[i][0]+N[j][0])*1.5;z=a[1]+(b[1]-a[1])*t+(N[i][1]+N[j][1])*1.5
            block(x-2.2,0,z-2.2,x+2.2,max(1.2,(H_[i]+H_[j])/2),z+2.2)
        stone(*at(i,-1.8,0)[::2],rng.uniform(.8,1.9),ROCK)
    else:
        d=0.
        while d<l:
            t=d/l;o=rng.uniform(-2.4,.8)
            stone(a[0]+(b[0]-a[0])*t+N[i][0]*o,a[1]+(b[1]-a[1])*t+N[i][1]*o,rng.uniform(.6,1.7),ROCK)
            d+=rng.uniform(1.8,3.2)
print('shore segments',counts)
# ---- roads
YEL=(.92,.74,.20);WHITE=(.86,.86,.82);PAVE=(.60,.57,.50)
def fine(p):
    o=[tuple(p[0])]
    for a,b in zip(p,p[1:]):
        d=math.dist(a,b)
        if d<.01:continue
        if math.dist(o[-1],b)<2.5 and b!=p[-1]:continue
        k=max(1,int(math.dist(o[-1],b)/3));s=o[-1]
        o+=[(s[0]+(b[0]-s[0])*t/k,s[1]+(b[1]-s[1])*t/k) for t in range(1,k+1)]
    return o
def pieces(p):
    cur=[]
    for q in fine(p):
        if in_city(*q):
            if len(cur)>1:yield cur
            cur=[]
        else:cur.append(q)
    if len(cur)>1:yield cur
drive=set();D=3.
def drivable(p,half):
    for a,b in zip(p,p[1:]):
        for t in (0,.5):
            x,z=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
            for i in range(int((x-half)//D),int((x+half)//D)+1):
                for j in range(int((z-half)//D),int((z+half)//D)+1):
                    if math.dist(((i+.5)*D,(j+.5)*D),(x,z))<=half and not in_city((i+.5)*D,(j+.5)*D):drive.add((i,j))
for r in G['roads']:
    for p in pieces(r):
        ribbon(p,-6.6,6.6,.012,ASPHALT,1.,1)
        for o in (-.2,.2):ribbon(p,o-.07,o+.07,.02,YEL)
        for o in (-3.2,3.2):ribbon(p,o-.07,o+.07,.02,WHITE,dash=True)
        drivable(p,6.4)
highway=0
for p in pieces(G['ring']):
    ribbon(p,-13,13,.016,PAVE)
    ribbon(p,-10,10,.026,ASPHALT,1.,1)
    for o in (-.2,.2):ribbon(p,o-.07,o+.07,.034,YEL)
    for o in (-9.5,9.5):ribbon(p,o-.06,o+.06,.034,WHITE)
    for o in (-6.6,-3.35,3.35,6.6):ribbon(p,o-.07,o+.07,.034,WHITE,dash=True)
    drivable(p,11.);highway+=sum(math.dist(a,b) for a,b in zip(p,p[1:]))
head=['mesh island.rwg']
zs=[j*C for _,j in land];xs=[i*C for i,_ in land]
head.append('district %g %g %g %g Outer Island'%(min(xs),min(zs),max(xs)+C,max(zs)+C))
for x0,z0,x1,z1 in merged(new,C):head+=['walk %g %g %g %g'%(x0,z0,x1,z1),'flat %g %g %g %g 0.012'%(x0,z0,x1,z1)]
for x0,z0,x1,z1 in merged(drive,D):head.append('drive %g %g %g %g'%(x0,z0,x1,z1))
# a district listed first is overridden by every named one that follows
save(root/'island.rwg',load(root/'seafront.rwg')[0],out)
(root/'island.txt').write_text('\n'.join(head+rows)+'\n')
print('island triangles',sum(map(len,out.values()))//3,'ground cells',len(new),'records',len(head),'highway outside city m %.0f'%highway)

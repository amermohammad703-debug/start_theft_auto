#!/usr/bin/env python3
"""The first city grows: East Hills, a climbing district with one winding road that loops and branches,
poor alleys between, and the sea round the whole island. Original layout.
bake_east.py ASSETS writes world/east.rwg and east.txt, leaving the older meshes as they are,
and writes east_paths.inc beside itself for the city map. Safe to run again."""
import math,random,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here/'bake_islands.py').read_text()
A=Path(sys.argv[1]);root=A/'world'
def part(a,b):exec(src[src.index(a):src.index(b)],globals())
part('def load(p):','# ---- the Corniche no longer')
part('rng=random.Random(2029)',"# ---- the islands' coasts")
part('def inside(poly,x,z):','ground(ISLAND1,-.09')

# One island: the old west beach, a stone coast everywhere else.
CITY=[(-56,-215),(60,-218),(105,-218),(150,-218),(200,-215),(206,-118),(197,-56),(204,4),(197,70),(178,128),(128,163),(40,168),(-30,162),(-46,110)]
# Ground under whatever the older bakes left bare, then the coast and the open sea.
ground(CITY,-.09,(.37,.35,.28))  # the island's own shore is bake_island.py's
def lines(lo,hi,extra,step=18.):return sorted(set([lo,hi,*extra,*[lo+step*i for i in range(int((hi-lo)/step)+1)]]))
xs=lines(-330,520,(-68,-46));zs=lines(-720,600,(-210,90))
for i in range(len(xs)-1):
    for j in range(len(zs)-1):
        x0,x1,z0,z1=xs[i],xs[i+1],zs[j],zs[j+1]
        if -68<(x0+x1)/2<-46 and -210<(z0+z1)/2<90:continue          # the beach
        if x1<=-68 and -210<=z0 and z1<=90:continue                  # the Corniche's own water
        if all(inside(CITY,x,z) for x,z in ((x0+.1,z0+.1),(x1-.1,z0+.1),(x0+.1,z1-.1),(x1-.1,z1-.1))):continue
        flat(x0,z0,x1,z1,-.415,WATER,30.)

# ---- East Hills: the ground climbs southward in two steps.
STEPS=[(-10.,.012),(-80.,6.),(-122.,6.),(-152.,9.)]
def H(z):
    if z>=STEPS[0][0]:return STEPS[0][1]
    for (a,u),(b,v) in zip(STEPS,STEPS[1:]):
        if z>=b:return u+(v-u)*(a-z)/(a-b)
    return STEPS[-1][1]
LOT=[(122,-4),(194,-4),(196,-60),(197,-120),(188,-174),(150,-184),(122,-176)]
def spline(p,step=3.6):
    q=[p[0],*p,p[-1]];o=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3];n=max(1,int(math.dist(b,c)/step))
        for k in range(n):
            t=k/n
            o.append(tuple(.5*(2*b[j]+(-a[j]+c[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(-a[j]+3*b[j]-3*c[j]+d[j])*t**3) for j in (0,1)))
    o.append(p[-1]);return o
HALF=4.2
ROADS=[spline([(166,-19),(151,-33),(136,-50),(130,-72),(135,-92),(150,-101)]),
       spline([(150,-101),(170,-108),(182,-126),(174,-150),(154,-160),(137,-150),(131,-128),(136,-108),(150,-101)]),
       spline([(151,-33),(170,-43),(182,-62),(183,-88),(170,-108)])]
ENTRY=spline([(163,11),(164.3,4),(164.4,-6),(166,-19)],3.)  # threads the gap between the Foundry East backs
WIDTHS=[HALF]*len(ROADS)+[3.3];ROADS.append(ENTRY)
RS=[(a,b) for r in ROADS for a,b in zip(r,r[1:])]
ALLEYS=[([(136,-50),(148,-60),(160,-58),(166,-70),(162,-84)],1.3),([(160,-58),(170,-52)],1.2),
        ([(130,-72),(124,-84),(125,-104)],1.2),([(150,-101),(152,-88),(162,-84),(172,-88),(183,-88)],1.3),
        ([(150,-101),(154,-118),(146,-130),(156,-142),(154,-160)],1.3),([(154,-118),(168,-126),(182,-126)],1.2),
        ([(166,-19),(176,-16),(186,-30),(182,-62)],1.4),([(151,-33),(138,-24),(126,-30),(124,-48),(136,-50)],1.25),
        ([(174,-150),(188,-162)],1.3),([(137,-150),(126,-166)],1.2)]
SEGS=[(a,b,w) for p,w in ALLEYS for a,b in zip(p,p[1:])]
def seg_dist(p,a,b):
    ax,az=a;dx,dz=b[0]-ax,b[1]-az
    t=max(0,min(1,((p[0]-ax)*dx+(p[1]-az)*dz)/(dx*dx+dz*dz)))
    return math.hypot(p[0]-ax-dx*t,p[1]-az-dz*t)
def road_d(p):return min(seg_dist(p,a,b) for a,b in RS)

# Terrain.
x=116.
while x<200:
    z=-190.
    while z<4:
        x1,z1=x+3.,z+3.
        if inside(LOT,(x+x1)/2,(z+z1)/2):
            col=(.42,.36,.26);k=rng.uniform(.975,1.025)
            face4((x,H(z)-.02,z),(x,H(z1)-.02,z1),(x1,H(z1)-.02,z1),(x1,H(z)-.02,z),tuple(c*k for c in col))
        z+=3.
    x+=3.
# Banks close the gaps between the climbing ground and the island's low plate.
for i in range(len(LOT)):
    a,b=LOT[i],LOT[(i+1)%len(LOT)];m=int(math.dist(a,b)/3)+1
    for k in range(m):
        p=[(a[0]+(b[0]-a[0])*t/m,a[1]+(b[1]-a[1])*t/m) for t in (k,k+1)]
        if H(min(p[0][1],p[1][1]))<.2:continue
        col=tuple(c*rng.uniform(.9,1.08) for c in STONE)
        quad((p[0][0],-.12,p[0][1]),(p[1][0],-.12,p[1][1]),(p[1][0],H(p[1][1])+.02,p[1][1]),(p[0][0],H(p[0][1])+.02,p[0][1]),col,(1,0,0),9.)
def ribbon(pts,o0,o1,lift,col,kind=2.,tex=0,dash=False):
    # A strip between two offsets from a centre line, draped over the hill.
    def off(i,o):
        a,b=pts[max(0,i-1)],pts[min(len(pts)-1,i+1)];l=math.dist(a,b) or 1
        x,z=pts[i][0]-(b[1]-a[1])/l*o,pts[i][1]+(b[0]-a[0])/l*o
        return (x,H(z)+lift,z)
    for i in range(len(pts)-1):
        if dash and i%2:continue
        face4(off(i,o0),off(i,o1),off(i+1,o1),off(i+1,o0),col,kind,tex)
for n,r in enumerate(ROADS):
    HW=WIDTHS[n]
    ribbon(r,-HW,HW,.028+n*.003,ASPHALT,1.,1)
    for s in (-1,1):
        ribbon(r,s*HW,s*(HW+(1.2 if HW==HALF else .25)),.022+n*.002,FLAG)
    ribbon(r,-.07,.07,.045,(.86,.80,.55),dash=True)
for i,(p,w) in enumerate(ALLEYS):
    ribbon(spline(p,2.2),-(w-.15),w-.15,.012+i%4*.002,(.34,.30,.23))

# Houses: turned to the nearest way, packed round roads and alleys.
def rect(cx,cz,w,d,ang):
    c,s=math.cos(ang),math.sin(ang)
    return [(cx+c*u-s*v,cz+s*u+c*v) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
def samples(r,step=.6):
    for k in range(4):
        a,b=r[k],r[(k+1)%4];m=max(1,int(math.dist(a,b)/step))
        for i in range(m):yield (a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m)
    yield (sum(p[0] for p in r)/4,sum(p[1] for p in r)/4)
def overlap(a,b,gap):
    for r in (a,b):
        for k in range(4):
            ex,ez=r[(k+1)%4][0]-r[k][0],r[(k+1)%4][1]-r[k][1];l=math.hypot(ex,ez);nx,nz=-ez/l,ex/l
            pa=[x*nx+z*nz for x,z in a];pb=[x*nx+z*nz for x,z in b]
            if max(pa)+gap<=min(pb) or max(pb)+gap<=min(pa):return False
    return True
PLAZAS=[(166,-22,6.),(144,-70,6.5),(164,-136,7.),(138,-170,6.)]
def legal(r):
    if any(not inside(LOT,x,z) or z>-6 for x,z in r):return False
    for p in samples(r):
        if any(math.hypot(p[0]-a,p[1]-b)<c for a,b,c in PLAZAS):return False
        if road_d(p)<HALF+1.35 or any(seg_dist(p,a,b)<w for a,b,w in SEGS):return False
    return True
houses=[]
LINES=SEGS+[(a,b,HALF+1.35) for a,b in RS]
for size,tries in ((1.0,2600),(.8,2000),(.62,1600)):
    for _ in range(tries):
        x,z=rng.uniform(122,196),rng.uniform(-183,-6)
        a,b,w=min(LINES,key=lambda s:seg_dist((x,z),s[0],s[1])-s[2])
        if seg_dist((x,z),a,b)-w>9:continue
        ang=math.atan2(b[1]-a[1],b[0]-a[0])+rng.uniform(-.09,.09)
        r=rect(x,z,rng.uniform(3.8,6.4)*size,rng.uniform(3.4,5.0)*size,ang)
        if legal(r) and not any(math.dist(r[0],h[0])<12 and overlap(r,h,.1) for h in houses):houses.append(r)
def wallface(a,b,n,u0,u1,y0,y1,off,col,kind=2.):
    l=math.dist(a,b);dx,dz=(b[0]-a[0])/l,(b[1]-a[1])/l
    p=lambda u,y:(a[0]+dx*u+n[0]*off,y,a[1]+dz*u+n[1]*off)
    quad(p(u0,y0),p(u1,y0),p(u1,y1),p(u0,y1),col,(n[0],0,n[1]),kind,((u0/29,y0/18.6),(u1/29,y0/18.6),(u1/29,y1/18.6),(u0/29,y1/18.6)))
def stepped_block(r,y0,y1,step=.8):
    lo,hi=min(p[1] for p in r),max(p[1] for p in r);n=max(1,int(math.ceil((hi-lo)/step)))
    for i in range(n):
        z0,z1=lo+(hi-lo)*i/n,lo+(hi-lo)*(i+1)/n;xs_=[x for x,z in r if z0<=z<=z1]
        for k in range(4):
            (ax,az),(bx,bz)=r[k],r[(k+1)%4]
            for zz in (z0,z1):
                if abs(bz-az)>1e-6 and 0<=(zz-az)/(bz-az)<=1:xs_.append(ax+(bx-ax)*(zz-az)/(bz-az))
        if xs_ and max(xs_)-min(xs_)>.05:block(min(xs_),y0,z0,max(xs_),y1,z1)
WALLS=[(.66,.56,.42),(.58,.45,.35),(.55,.58,.52),(.70,.64,.52),(.50,.39,.31),(.45,.52,.58),(.68,.50,.36),(.61,.60,.55)]
DOORS=[(.18,.28,.33),(.30,.18,.11),(.16,.30,.22),(.40,.16,.12)]
for r in houses:
    h=rng.choice((2.7,3.0,3.1,3.4,5.2,5.6));col=WALLS[rng.randrange(len(WALLS))]
    low=min(H(z) for x,z in r)-.2;base=max(H(z) for x,z in r);top_=base+h
    hx=sum(p[0] for p in r)/4;hz=sum(p[1] for p in r)/4;walls=[]
    for k in range(4):
        a,b=r[k],r[(k+1)%4];l=math.dist(a,b);nx,nz=(b[1]-a[1])/l,-(b[0]-a[0])/l
        if ((a[0]+b[0])/2-hx)*nx+((a[1]+b[1])/2-hz)*nz<0:nx,nz=-nx,-nz
        shade=rng.uniform(.93,1.05)
        wallface(a,b,(nx,nz),0,l,low,top_,0,tuple(c*shade for c in col),9.)
        wallface(a,b,(nx,nz),0,l,low,base+.5,.012,tuple(c*.62 for c in col),9.)
        wallface(a,b,(nx,nz),0,l,top_,top_+.28,.03,tuple(c*.80 for c in col))
        mid=((a[0]+b[0])/2+nx*1.2,(a[1]+b[1])/2+nz*1.2)
        walls.append((min(seg_dist(mid,s,t)-w for s,t,w in LINES),k,a,b,l,(nx,nz)))
    quad(*[(x,top_,z) for x,z in r],(.36,.33,.29),(0,1,0),2.)
    walls.sort()
    for rank,(_,k,a,b,l,nrm) in enumerate(walls[:2]):
        if l<1.5:continue
        if rank==0:
            u=rng.uniform(.3,max(.31,l-1.3))
            wallface(a,b,nrm,u-.07,u+1.02,base,base+2.17,.02,(.72,.68,.58));wallface(a,b,nrm,u,u+.95,base,base+2.1,.03,rng.choice(DOORS))
            spots=[v for v in (u-1.35,u+1.45) if .2<v<l-1.1]
        else:spots=[v for v in (l*.18,l*.62) if v<l-1.1]
        for f in range(2 if h>4.5 else 1):
            for v in (spots if f==0 else [l*.16,l*.60]):
                if v+.95>l-.1:continue
                y=base+1.05+f*2.45
                wallface(a,b,nrm,v-.06,v+.96,y-.06,y+1.01,.02,(.74,.70,.60));wallface(a,b,nrm,v,v+.9,y,y+.95,.03,(.11,.14,.17))
    if rng.random()<.5:
        tank=rng.choice(((.62,.64,.62),(.12,.13,.14),(.55,.30,.18)))
        box(hx-.45,top_,hz-.45,hx+.45,top_+.3,hz+.45,(.25,.23,.20));box(hx-.5,top_+.3,hz-.5,hx+.5,top_+1.25,hz+.5,tank)
    stepped_block(r,low,top_)
def bush(x,z,r,col):
    y=H(z)-.04
    top_=(x,y+r*.9,z);ring=[(x+r*math.cos(j*math.tau/6),y,z+r*math.sin(j*math.tau/6)) for j in range(6)]
    mid=[(x+r*.8*math.cos(j*math.tau/6+.5),y+r*.55,z+r*.8*math.sin(j*math.tau/6+.5)) for j in range(6)]
    for j in range(6):
        for p in ((ring[j],ring[(j+1)%6],mid[j]),(mid[j],ring[(j+1)%6],mid[(j+1)%6]),(mid[j],mid[(j+1)%6],top_)):
            tri(*p,tuple(c*rng.uniform(.8,1.2) for c in col),normal(*p),2.)
def palm(px,pz,s,rot):
    y0=H(pz)-.02
    lean=.13 if int(pz)%2 else -.10
    def center(y):return (lean*y*y*.12,y,.034*y*y*.12)
    def T(a,b,c,col):
        p=[(px+q[0]*s,y0+q[1]*s,pz+q[2]*s) for q in (a,b,c)];n=normal(*p)
        tri(*p,col,n,2.);tri(p[0],p[2],p[1],col,n,2.)
    def ring(j,y,r):
        a=rot+j*math.tau/6;c=center(y);return (c[0]+r*math.cos(a),c[1],c[2]+r*math.sin(a))
    for k in range(7):
        y=k*.441;t=(k+1)*.441;r=.12+.044*math.exp(-y*2.5)
        for j in range(6):
            v=.37+.021*(j%3)+.021*(k%3);bark=(v,v*.83,v*.63)
            a,b=ring(j,y,r*.91),ring(j+1,y,r*.91);c,d=ring(j,t,r),ring(j+1,t,r)
            T(b,a,c,bark);T(b,c,d,bark)
    hub=center(3.05)
    for j in range(10):
        high=j>=7;a=rot+j*2.3999632;R=(1.15 if high else 1.55)+.12*(j%4);d=(math.cos(a),math.sin(a));side=(-d[1],d[0])
        def pt(t,w):
            rise=(.90 if high else .41)*math.sin(t*2.54)-(.04 if high else .72)*t*t
            return (hub[0]+d[0]*R*t+side[0]*w,hub[1]+rise-abs(w)*.3,hub[2]+d[1]*R*t+side[1]*w)
        g=(.192+.011*(j%5),.367+.013*(j%5),.128+.006*(j%3))
        for k in range(5):
            t,u=k/5,(k+1)/5;wa=.30*math.sin(min(1,t+.1)*math.pi)**.8;wb=.30*math.sin(min(1,u+.1)*math.pi)**.8 if k<4 else 0
            for sg in (-1,1):
                T(pt(t,0),pt(min(1,t+.06),sg*wa),pt(u,0),g);T(pt(min(1,t+.06),sg*wa),pt(min(1,u+.05),sg*wb),pt(u,0),tuple(q*.87 for q in g))
def clear(x,z,r):
    if road_d((x,z))<HALF+1.2+r or any(seg_dist((x,z),a,b)<w+r for a,b,w in SEGS):return False
    return not any(inside(h,x+dx,z+dz) for h in houses if math.dist(h[0],(x,z))<9 for dx in (-r,0,r) for dz in (-r,0,r))
for _ in range(1800):
    x,z=rng.uniform(122,196),rng.uniform(-184,-6)
    if inside(LOT,x,z) and clear(x,z,.9) and not any(math.hypot(x-a,z-b)<c-1.5 for a,b,c in PLAZAS):bush(x,z,rng.uniform(.35,.95),SCRUB)
n=0
for _ in range(900):
    x,z=rng.uniform(123,195),rng.uniform(-182,-7)
    if n<30 and inside(LOT,x,z) and clear(x,z,1.4) and not any(math.hypot(x-a,z-b)<c for a,b,c in PLAZAS):
        palm(x,z,1.2+rng.random()*.5,rng.random()*6);block(x-.25,H(z)-.1,z-.25,x+.25,H(z)+4.5,z+.25);n+=1
# Island land outside the district must not stand bare either: palms and scrub wherever nothing is built.
taken=set()
def mark(path):
    for t,v in load(path)[1].items():
        for i in range(0,len(v),3):
            f=v[i:i+3]
            if max(q[1] for q in f)<-.05:continue
            x0,x1=min(q[0] for q in f),max(q[0] for q in f);z0,z1=min(q[2] for q in f),max(q[2] for q in f)
            for i_ in range(int(x0//4),int(x1//4)+1):
                for j_ in range(int(z0//4),int(z1//4)+1):taken.add((i_,j_))
for name in ('layout','seafront','alleys','hills','southhill','terrace_ridge'):
    for line in (root/(name+'.txt')).read_text().split('\n'):
        p=line.split()
        if p and p[0]=='mesh' and (root/p[1]).exists():mark(root/p[1])
mark(root/'market_open_sea.rwg')
def low_bush(x,z,r):
    # a rounded clump, not a spike
    r*=.62
    top_=(x,r*1.0,z);ring=[(x+r*math.cos(j*math.tau/6),-.1,z+r*math.sin(j*math.tau/6)) for j in range(6)]
    mid=[(x+r*.85*math.cos(j*math.tau/6+.5),r*.7,z+r*.85*math.sin(j*math.tau/6+.5)) for j in range(6)]
    for j in range(6):
        for p in ((ring[j],ring[(j+1)%6],mid[j]),(mid[j],ring[(j+1)%6],mid[(j+1)%6]),(mid[j],mid[(j+1)%6],top_)):
            tri(*p,tuple(c*rng.uniform(.8,1.2) for c in SCRUB),normal(*p),2.)
# Scrub stays off the alleys bake_dense.py lays afterwards.
_lanes=[[float(v.rstrip('f')) for v in l.strip('{},').split(',')] for l in (here/'dense_paths.inc').read_text().split()] if (here/'dense_paths.inc').exists() else []
def on_lane(x,z):return z<-185 or (101<x<119 and z<-10) or any(seg_dist((x,z),(s[0],s[1]),(s[2],s[3]))<s[4]/2+1.4 for s in _lanes)
gx=-44.
while gx<204:
    gz=-204.
    while gz<166:
        x,z=gx+rng.uniform(-2,2),gz+rng.uniform(-2,2)
        if (int(x//4),int(z//4)) not in taken and inside(CITY,x,z) and inside(CITY,x+3,z) and inside(CITY,x-3,z) and not inside(LOT,x,z) and not (x>80 and z>92) and not (100<x<132 and 52<z<106):   # the docks are bake_port.py's
            for _ in range(2):
                bx,bz,br=x+rng.uniform(-2,2),z+rng.uniform(-2,2),rng.uniform(.4,1.0)
                if not on_lane(bx,bz):low_bush(bx,bz,br)
        gz+=5.5
    gx+=5.5
for r,w in zip(ROADS,WIDTHS):
    for a,b in zip(r,r[1:]):rows.append('road_link %.2f %.2f %.2f %.2f %g'%(*a,*b,w))
for i,r in enumerate(ROADS[:-1]):
    s=10.+i*4;acc=0;k=0
    for a,b in zip(r,r[1:]):
        acc+=math.dist(a,b)
        if acc>=s:
            l=math.dist(a,b);sx=-(b[1]-a[1])/l;sz=(b[0]-a[0])/l;side=1 if sx>0 else -1
            px,pz=b[0]-sx*side*(HALF+.8),b[1]-sz*side*(HALF+.8)
            lamp(px,pz,1 if sx*side>0 else -1,H(pz));block(px-.1,H(pz)-.1,pz-.1,px+.1,H(pz)+4.,pz+.1);s+=34.
for (x,z,c) in PLAZAS:
    for j,d in ((0,1),(1,-1)):
        s=c*.5;rows.append('sidewalk_loop %g %g %g %g 0.9 %g %d %g'%(x-s,z-s,x+s,z+s,.8+.1*j,d,1+j*(4*s)))
# Cars left at the kerb where the road runs straight and level, one side of it only.
PAINTS=('slate','sage','ochre','original');parked=[]
for (a,b),w in [(sg,HALF) for r in ROADS[:-1] for sg in zip(r,r[1:])]:
    dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);mx_,mz_=(a[0]+b[0])/2,(a[1]+b[1])/2
    if len(parked)>=4 or not -119<mz_<-83 or min(abs(dx),abs(dz))>.22*l:continue
    along='z' if abs(dz)>abs(dx) else 'x';px,pz=mx_+dz/l*(w-1.25),mz_-dx/l*(w-1.25)
    if any(math.dist((px,pz),q)<13 for q in parked):continue
    parked.append((px,pz))
    if along=='z':rows.append('parked_sedan %s %.2f %.2f %d -1.064985 -0.007559985 -2.3995 1.064985 1.445645 2.374635'%(PAINTS[len(parked)%4],px,pz,180 if dz>0 else 0))
    else:rows.append('parked_sedan %s %.2f %.2f 90 -2.39 -0.008 -1.065 2.39 1.446 1.065'%(PAINTS[len(parked)%4],px,pz))
print('parked',len(parked))
rows+=['district 122 -186 197 3 East Hills','walk 122 -182 194 3.5','walk 134 -186 176 -182']
rows+=['flat 122 -186 197 -10 %g'%STEPS[-1][1],'flat 122 -10 197 3 0.012']
for (a,u),(b,v) in zip(STEPS,STEPS[1:]):rows.append('ramps 122 %g 197 %g %g %g'%(b,a,v,u))
rows=['mesh east.rwg',*rows,*lamps]
save(root/'east.rwg',load(root/'seafront.rwg')[0],out)
(root/'east.txt').write_text('\n'.join(rows)+'\n')
(here/'east_paths.inc').write_text(''.join('{%g.f,%g.f,%g.f,%g.f,%.1ff},\n'%(a[0],a[1],b[0],b[1],w*2) for a,b,w in SEGS))
print('houses',len(houses),'triangles',sum(map(len,out.values()))//3,'blocks',sum(r.startswith('block') for r in rows),'lamps',len(lamps),'road segments',len(RS))

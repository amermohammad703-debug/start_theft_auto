#!/usr/bin/env python3
"""The map as three islands in open sea, joined by giant bridges. Original layout.
Run after the seafront bakes: bake_islands.py ASSETS. Writes world/islands.rwg, islands.txt and islands.inc
(coast and alley lines for the map), and opens the south end of the Corniche. Safe to run again."""
import math,random,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
A=Path(sys.argv[1]);root=A/'world'
def load(p):
    d=p.read_bytes();magic,n=struct.unpack_from('<II',d);o=8;out={}
    for _ in range(n):
        t,c=struct.unpack_from('<II',d,o);o+=8
        out.setdefault(t,[]).extend(list(struct.unpack_from('<12f',d,o+48*k)) for k in range(c));o+=48*c
    return magic,out
def save(p,magic,batches):
    d=bytearray(struct.pack('<II',magic,len(batches)))
    for t,v in batches.items():
        d+=struct.pack('<II',t,len(v))
        for q in v:d+=struct.pack('<12f',*q)
    p.write_bytes(d)

# ---- the Corniche no longer ends at a barrier: the road runs on over the first bridge
magic,sea=load(root/'seafront.rwg')
def barrier(f):return all(-40.0<=v[0]<=-30.0 and -182.26<=v[2]<=-181.74 and v[1]<=.86 for v in f)
for t,vs in list(sea.items()):
    sea[t]=[v for i in range(0,len(vs),3) if not barrier(vs[i:i+3]) for v in vs[i:i+3]]
save(root/'seafront.rwg',magic,sea)
s=(root/'seafront.txt').read_text().split('\n')
s=[l for l in s if l!='block -46 0 -182.3 -23.5 1.2 -181.7']
(root/'seafront.txt').write_text('\n'.join(s))

rng=random.Random(2029)
out={};rows=[];lamps=[]
def tri(a,b,c,col,n,kind,uv=((0,0),(0,0),(0,0)),tex=0):
    out.setdefault(tex,[]).extend([[*p,*t,*col,*n,kind] for p,t in zip((a,b,c),uv)])
def quad(a,b,c,d,col,n,kind,uv=((0,0),(0,0),(0,0),(0,0)),tex=0):
    tri(a,b,c,col,n,kind,(uv[0],uv[1],uv[2]),tex);tri(a,c,d,col,n,kind,(uv[0],uv[2],uv[3]),tex)
def normal(a,b,c,up=True):
    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);l=math.sqrt(sum(q*q for q in n)) or 1
    n=tuple(q/l for q in n)
    return tuple(-q for q in n) if up and n[1]<0 else n
def face4(a,b,c,d,col,kind=2.,tex=0,uv=None):
    n=normal(a,b,c);quad(a,b,c,d,col,n,kind,uv or ((a[0]*.29,a[2]*.29),(b[0]*.29,b[2]*.29),(c[0]*.29,c[2]*.29),(d[0]*.29,d[2]*.29)),tex)
def flat(x0,z0,x1,z1,y0,col,kind=2.,tex=0,y1=None):
    y1=y0 if y1 is None else y1
    face4((x0,y0,z0),(x0,y0,z1),(x1,y1,z1),(x1,y1,z0),col,kind,tex)
def cut(x0,z0,x1,z1,y,col,kind=2.,tex=0,step=6.):
    z=z0
    while z<z1-1e-6:
        x=x0
        while x<x1-1e-6:
            flat(x,z,min(x+step,x1),min(z+step,z1),y,col,kind,tex);x+=step
        z+=step
def box(x0,y0,z0,x1,y1,z1,col,kind=2.):
    c=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    for ids,n in (((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))):
        quad(*(c[i] for i in ids),col,n,kind)
def block(x0,y0,z0,x1,y1,z1):rows.append('block %.3f %.3f %.3f %.3f %.3f %.3f'%(x0,y0,z0,x1,y1,z1))
def lamp(x,z,side,base):
    # post at x,z with its head reaching toward side (+1 or -1 along x)
    box(x-.08,base,z-.08,x+.08,base+4.0,z+.08,(.20,.22,.21),4.)
    hx=x+side*.77
    box(min(x,hx),base+3.92,z-.09,max(x,hx),base+4.02,z+.09,(.20,.22,.21),4.)
    box(hx-.18,base+3.82,z-.17,hx+.18,base+3.93,z+.17,(.95,.86,.62),6.)
    lamps.append('lamp %.3f %.3f %.3f'%(hx,base+3.98,z))

ASPHALT=(.604,.576,.525);FLAG=(.60,.57,.50);KERB=(.70,.662,.56);EARTH=(.42,.36,.26);SCRUB=(.30,.34,.19)
STONE=(.50,.45,.36);ROCK=(.36,.33,.28);SANDC=(.80,.70,.49);WATER=(.10,.33,.40)

# ---- the islands' coasts
ISLAND1=[(-46,-210),(140,-210),(182,-170),(182,140),(140,165),(-30,165),(-46,110)]
ISLAND3=[(-46,-332),(40,-332),(100,-352),(112,-430),(70,-498),(-20,-506),(-46,-500)]
BEACHES=[(-68,-210,-46,90),(-68,-500,-46,-332)]
def inside(poly,x,z):
    hit=False
    for i in range(len(poly)):
        (ax,az),(bx,bz)=poly[i],poly[(i+1)%len(poly)]
        if (az>z)!=(bz>z) and x<ax+(bx-ax)*(z-az)/(bz-az):hit=not hit
    return hit
def ground(poly,y,col):
    cx=sum(p[0] for p in poly)/len(poly);cz=sum(p[1] for p in poly)/len(poly)
    for i in range(len(poly)):
        a,b=poly[i],poly[(i+1)%len(poly)]
        m=max(1,int(math.dist(a,b)/14))
        for k in range(m):
            p=[(a[0]+(b[0]-a[0])*t/m,a[1]+(b[1]-a[1])*t/m) for t in (k,k+1)]
            for r in range(5):
                f,g=r/5,(r+1)/5
                q=lambda v,t:(cx+(v[0]-cx)*t,y,cz+(v[1]-cz)*t)
                tint=tuple(c*rng.uniform(.93,1.06) for c in col)
                if r==0:tri(q(p[0],0),q(p[0],g),q(p[1],g),tint,(0,1,0),2.)
                else:face4(q(p[0],f),q(p[0],g),q(p[1],g),q(p[1],f),tint)
def coast(poly,top):
    # A stone sea wall with tumbled rock at its foot, everywhere there is no beach.
    cx=sum(p[0] for p in poly)/len(poly);cz=sum(p[1] for p in poly)/len(poly)
    for i in range(len(poly)):
        a,b=poly[i],poly[(i+1)%len(poly)]
        if a[0]==-46 and b[0]==-46:continue
        l=math.dist(a,b);dx,dz=(b[0]-a[0])/l,(b[1]-a[1])/l;nx,nz=dz,-dx
        if ((a[0]+b[0])/2-cx)*nx+((a[1]+b[1])/2-cz)*nz<0:nx,nz=-nx,-nz
        m=int(l/6)+1
        for k in range(m):
            u=[(a[0]+dx*l*t/m,a[1]+dz*l*t/m) for t in (k,k+1)]
            col=tuple(c*rng.uniform(.9,1.08) for c in STONE)
            quad((u[0][0],-1.,u[0][1]),(u[1][0],-1.,u[1][1]),(u[1][0],top+.04,u[1][1]),(u[0][0],top+.04,u[0][1]),col,(nx,0,nz),2.)
        d=1.2
        while d<l:
            if not (abs(a[0]+dx*d+35)<10):
                px,pz=a[0]+dx*d+nx*rng.uniform(.3,1.6),a[1]+dz*d+nz*rng.uniform(.3,1.6);r=rng.uniform(.5,1.3)
                top_=(px+rng.uniform(-.3,.3),-.4+r*.7,pz+rng.uniform(-.3,.3))
                ring=[(px+r*math.cos(j*math.tau/5),-.6,pz+r*math.sin(j*math.tau/5)) for j in range(5)]
                tint=tuple(c*rng.uniform(.8,1.15) for c in ROCK)
                for j in range(5):tri(ring[j],ring[(j+1)%5],top_,tint,normal(ring[j],ring[(j+1)%5],top_),2.)
            d+=rng.uniform(2.,3.6)
ground(ISLAND1,-.09,(.36,.34,.26));coast(ISLAND1,-.09)
ground(ISLAND3,-.02,EARTH);coast(ISLAND3,-.02)

# ---- open sea under everything that is not land or beach
def lines(lo,hi,extra,step=16.):
    v=sorted(set([lo,hi,*extra,*[lo+step*i for i in range(int((hi-lo)/step)+1)]]));return v
xs=lines(-200,488,(-68,-46));zs=lines(-576,304,(-500,-332,-210,90))
for i in range(len(xs)-1):
    for j in range(len(zs)-1):
        x0,x1,z0,z1=xs[i],xs[i+1],zs[j],zs[j+1];mx,mz=(x0+x1)/2,(z0+z1)/2
        if any(a<mx<c and b<mz<d for a,b,c,d in BEACHES):continue
        if x1<=-68 and -210<=z0 and z1<=90:continue   # the Corniche bake has this water already
        if any(all(inside(p,x,z) for x,z in ((x0+.1,z0+.1),(x1-.1,z0+.1),(x0+.1,z1-.1),(x1-.1,z1-.1))) for p in (ISLAND1,ISLAND3)):continue
        flat(x0,z0,x1,z1,-.415,WATER,30.)

# ---- giant bridges: an arched deck on piers, two towers, swept cables
RED=(.56,.19,.12);CONC=(.58,.55,.48);PALE=(.82,.80,.72)
def bridge(axis,a0,a1,mid,rise,ramp,name):
    # The deck runs from a0 to a1 along axis, centred on mid across it.
    L=a1-a0
    def H(a):
        d=min(a-a0,a1-a)
        return .012+(rise-.012)*max(0,min(1,d/ramp))
    def P(a,o,y):return (mid+o,y,a) if axis=='z' else (a,y,mid+o)
    def beam(a,o0,o1,b,y0,y1,col,kind=2.,follow=False):
        # a box from a to b along the deck, between offsets o0..o1; follow adds the deck height.
        ha,hb=(H(a),H(b)) if follow else (0,0)
        c={(i,j,k):P((a,b)[i],(o0,o1)[j],(y0,y1)[k]+(ha,hb)[i]) for i in (0,1) for j in (0,1) for k in (0,1)}
        for ids in (((0,0,0),(0,0,1),(0,1,1),(0,1,0)),((1,0,0),(1,1,0),(1,1,1),(1,0,1)),((0,0,0),(1,0,0),(1,0,1),(0,0,1)),
                    ((0,1,0),(0,1,1),(1,1,1),(1,1,0)),((0,0,0),(0,1,0),(1,1,0),(1,0,0)),((0,0,1),(1,0,1),(1,1,1),(0,1,1))):
            pts=[c[i] for i in ids]
            cen=[sum(p[i] for p in c.values())/8 for i in range(3)]
            n=normal(pts[0],pts[1],pts[2],False)
            if sum((pts[0][i]-cen[i])*n[i] for i in range(3))<0:n=tuple(-q for q in n)
            quad(*pts,col,n,kind)
    n=int(L/3)
    for i in range(n):
        a,b=a0+L*i/n,a0+L*(i+1)/n;ya,yb=H(a),H(b)
        def strip(o0,o1,col,kind,lift=0.,tex=0):
            face4(P(a,o0,ya+lift),P(a,o1,ya+lift),P(b,o1,yb+lift),P(b,o0,yb+lift),col,kind,tex)
        strip(-5,5,ASPHALT,1.,tex=1)
        for o in (-7,5):strip(o,o+2,FLAG,2.,.004)
        for o in (-5.08,4.94):strip(o,o+.14,KERB,2.,.012)
        strip(-4.62,-4.5,(.80,.79,.74),2.,.008);strip(4.5,4.62,(.80,.79,.74),2.,.008)
        if i%2==0:strip(-.08,.08,(.86,.80,.55),2.,.008)
        for o in (-7.25,7.):
            beam(a,o,o+.25,b,-1.0,.02,RED,follow=True)        # deep side girder
            beam(a,o+.06,o+.18,b,1.0,1.12,PALE,4.,follow=True) # hand rail
            beam(a,o+.08,o+.16,b,.52,.60,PALE,4.,follow=True)
            beam(a,o+.06,o+.18,a+.12,0,1.0,PALE,4.,follow=True)
        face4(P(a,-7,ya-1.),P(a,7,ya-1.),P(b,7,yb-1.),P(b,-7,yb-1.),(.30,.14,.10))
        beam(a,-7,7,a+.35,-1.35,-1.0,RED,follow=True)          # cross girder
    # piers into the sea
    for k in range(1,int(L/25)):
        a=a0+k*25
        if H(a)<1.6:continue
        for o in (-5.2,4.):beam(a-.8,o,o+1.2,a+.8,-1.4,H(a)-1.2,CONC)
        beam(a-1.,-6.4,6.4,a+1.,H(a)-1.7,H(a)-1.3,CONC)
    # towers
    T=(a0+L*.27,a1-L*.27);TOP=rise+27.
    for t in T:
        for o in (-8.9,7.4):
            beam(t-1.1,o,o+1.5,t+1.1,-1.4,TOP,RED)
            beam(t-1.7,o-.6,o+2.1,t+1.7,-1.4,1.2,CONC)
            beam(t-.4,o+.55,o+.95,t+.4,TOP,TOP+1.4,PALE)
        for y in (rise+9.,rise+17.,TOP-1.6):beam(t-.7,-7.4,7.4,t+.7,y,y+1.4,RED)
        for o in (-8.9,7.4):
            x=P(t,o,0)
            block(x[0]-(0 if axis=='z' else 1.1),-1,x[2]-(1.1 if axis=='z' else 0),x[0]+(1.5 if axis=='z' else 1.1),TOP,x[2]+(1.1 if axis=='z' else 1.5))
    def cable(a):
        t0,t1=T
        if a<t0:u=(a-a0)/(t0-a0);return H(a0)+.9+(TOP-H(a0)-.9)*u*u
        if a>t1:u=(a1-a)/(a1-t1);return H(a1)+.9+(TOP-H(a1)-.9)*u*u
        u=(a-t0)/(t1-t0)*2-1;low=H((t0+t1)/2)+3.
        return low+(TOP-low)*u*u
    m=int(L/3)
    for o in (-7.85,7.65):
        for i in range(m):
            a,b=a0+L*i/m,a0+L*(i+1)/m;ya,yb=cable(a),cable(b)
            for q0,q1 in (((0,-.14),(.22,-.14)),((0,.14),(.22,.14))):
                face4(P(a,o+q0[0],ya+q0[1]),P(a,o+q1[0],ya+q1[1]),P(b,o+q1[0],yb+q1[1]),P(b,o+q0[0],yb+q0[1]),PALE,4.)
            face4(P(a,o,ya-.14),P(a,o,ya+.14),P(b,o,yb+.14),P(b,o,yb-.14),PALE,4.)
            face4(P(a,o+.22,ya-.14),P(a,o+.22,ya+.14),P(b,o+.22,yb+.14),P(b,o+.22,yb-.14),PALE,4.)
            if i and yb and cable(a)-H(a)>.6:beam(a-.04,o+.07,o+.15,a+.04,H(a),cable(a),PALE,4.)
    for k in range(int(L/36)):
        a=a0+18+k*36
        if axis=='z':lamp(mid-6.7,a,1,H(a))
    def rec(op,lo,hi,*v):
        r=(mid-5,lo,mid+5,hi) if axis=='z' else (lo,mid-5,hi,mid+5)
        rows.append(op+' %g %g %g %g'%r+''.join(' %g'%x for x in v))
    rec('drive',a0,a1)
    w=(mid-7,a0,mid+7,a1) if axis=='z' else (a0,mid-7,a1,mid+7)
    rows.append('walk %g %g %g %g'%w);rows.append('district %g %g %g %g %s'%(*w,name))
    op='ramps' if axis=='z' else 'ramp_x'
    for lo,hi,u,v in ((a0,a0+ramp,.012,rise),(a0+ramp,a1-ramp,rise,rise),(a1-ramp,a1,rise,.012)):
        r=(mid-7,lo,mid+7,hi) if axis=='z' else (lo,mid-7,hi,mid+7)
        rows.append(op+' %g %g %g %g'%r+' %g %g'%(u,v))
bridge('z',-332,-182,-35,5.5,46,'Corniche Bridge')

# ---- island three: the beach road carries on, wide and straight, with shops and people
Z0,Z1=-496.,-332.
cut(-46,Z0,-40,Z1,.088,(.66,.60,.50),step=3.)
cut(-40,Z0,-30,Z1,.012,ASPHALT,1.,tex=1)
cut(-30,Z0,-23.5,Z1,.088,FLAG,step=3.)
box(-30,0,Z0,-29.86,.092,Z1,KERB);box(-40,0,Z0,-39.86,.092,Z1,KERB)
z=Z0+2
while z<Z1-3:
    flat(-35.08,z,-34.92,z+2.4,.016,(.86,.80,.55));z+=5.
for x in (-39.5,-30.62):flat(x,Z0,x+.12,Z1,.016,(.80,.79,.74))
rows+=['district -46 -500 -18 -332 South Corniche','district -68 -500 -46.3 -332 South Beach',
       'walk -46 %g -23.5 %g'%(Z0,Z1),'walk -66 %g -45.6 %g'%(Z0,Z1),'drive -40 %g -30 %g'%(Z0,Z1),
       'flat -46 %g -40 %g 0.088'%(Z0,Z1),'flat -40 %g -30 %g 0.012'%(Z0,Z1),'flat -30 %g -23.5 %g 0.088'%(Z0,Z1),
       'ramp_x -68 -500 -47.2 -332 -0.52 -0.118','ramp_x -47.2 -500 -46 -332 -0.118 0.088']
for x in range(-40,-30,2):
    box(x+.1,0,Z0-.25,x+1.9,.85,Z0+.25,(.80,.78,.72) if (x//2)%2 else (.62,.20,.15))
block(-46,0,Z0-.3,-23.5,1.2,Z0+.3)
GAPS=((-368.,-360.),(-428.,-420.),(-476.,-468.))
z=Z0
while z<=Z1+.01:
    if not any(a<z<b for a,b in GAPS):box(-46.02,.088,z-.05,-45.92,1.02,z+.05,(.80,.80,.77),4.)
    z+=2.
start=Z0
for a,b in (*GAPS,(Z1,Z1)):
    box(-46.04,.98,start,-45.9,1.08,a,(.82,.82,.79),4.);box(-46.02,.55,start,-45.94,.60,a,(.70,.70,.68),4.)
    block(-46.3,0,start,-45.9,1.1,a);start=b
box(-46.25,-.6,-500,-46.0,.09,-332,(.52,.50,.46))
def sand(x):return -.52+(x+68.)*.42/21.75
z=-500.
while z<-332-1e-6:
    z1=min(z+8,-332.)
    flat(-68,z,-46.25,z1,-.52,SANDC,31.,y1=-.10)
    flat(-71,z,-67.4,z1,-.50,WATER,30.,y1=-.43)
    wave=(0,.35,.6,.25)[int(-z/8)%4]
    for x0,x1,col,lift in ((-67.4,-61.5+wave,(.66,.56,.40),.008),(-62.8+wave,-62.3+wave,(.88,.90,.86),.016)):
        flat(x0,z,x1,z1,sand(x0)+lift,col,y1=sand(x1)+lift)
    z=z1
HUES=((.72,.18,.14),(.10,.36,.62),(.86,.62,.12),(.12,.48,.36),(.76,.34,.50))
def umbrella(x,z,c):
    g=sand(x)
    box(x-.04,g-.05,z-.04,x+.04,g+2.2,z+.04,(.82,.80,.74),4.)
    for k in range(10):
        a,b=k*math.tau/10,(k+1)*math.tau/10;col=c if k%2==0 else (.90,.87,.78)
        p=((x,g+2.45,z),(x+1.35*math.cos(a),g+2.03,z+1.35*math.sin(a)),(x+1.35*math.cos(b),g+2.03,z+1.35*math.sin(b)))
        tri(*p,col,normal(*p),2.)
    for dz in (-1.15,1.15):
        box(x-1.,g,z+dz-.3,x+.3,g+.3,z+dz+.3,HUES[(int(-z)+1)%5])
        block(x-1.,g-.05,z+dz-.3,x+.3,g+.4,z+dz+.3)
    block(x-.08,g-.1,z-.08,x+.08,g+2.2,z+.08)
z=-490.;i=0
while z<-340:
    if not any(a-4<z<b+4 for a,b in GAPS):umbrella((-50.2,-57.0,-54.5)[i%3],z,HUES[i%5]);i+=1
    z+=7.3
def palm(px,pz,s,rot):
    lean=.13 if int(pz)%2 else -.10
    def center(y):return (lean*y*y*.12,y,.034*y*y*.12)
    def T(a,b,c,col):
        p=[(px+q[0]*s,.088+q[1]*s,pz+q[2]*s) for q in (a,b,c)];n=normal(*p)
        tri(*p,col,n,2.);tri(p[0],p[2],p[1],col,n,2.)
    def ring(j,y,r):
        a=rot+j*math.tau/6;c=center(y);return (c[0]+r*math.cos(a),c[1],c[2]+r*math.sin(a))
    for k in range(8):
        y=k*.386;top=(k+1)*.386;r=.12+.044*math.exp(-y*2.5)
        for j in range(6):
            v=.37+.021*(j%3)+.021*(k%3);bark=(v,v*.83,v*.63)
            a,b=ring(j,y,r*.91),ring(j+1,y,r*.91);c,d=ring(j,top,r),ring(j+1,top,r)
            T(b,a,c,bark);T(b,c,d,bark)
    hub=center(3.02)
    for j in range(11):
        high=j>=8;a=rot+j*2.3999632;R=(1.15 if high else 1.55)+.12*(j%4);d=(math.cos(a),math.sin(a));side=(-d[1],d[0])
        def pt(t,w):
            rise=(.90 if high else .41)*math.sin(t*2.54)-(.04 if high else .72)*t*t
            return (hub[0]+d[0]*R*t+side[0]*w,hub[1]+rise-abs(w)*.3,hub[2]+d[1]*R*t+side[1]*w)
        g=(.192+.011*(j%5),.367+.013*(j%5),.128+.006*(j%3))
        for k in range(6):
            t,u=k/6,(k+1)/6
            wa=.30*math.sin(min(1,t+.08)*math.pi)**.8;wb=.30*math.sin(min(1,u+.08)*math.pi)**.8 if k<5 else 0
            for sg in (-1,1):
                T(pt(t,0),pt(t+.05,sg*wa),pt(u,0),g);T(pt(t+.05,sg*wa),pt(u+.04 if k<5 else 1,sg*wb),pt(u,0),tuple(q*.87 for q in g))
def planted(x,z,i):
    palm(x,z,1.38+.05*(i%3),.7*i);box(x-.3,.088,z-.3,x+.3,.24,z+.3,KERB);block(x-.3,.088,z-.3,x+.3,4.5,z+.3)
for i,z in enumerate(range(-488,-336,16)):planted(-41.0,z,i)
for z in range(-480,-340,28):lamp(-40.64,z,1,.088)

# ---- shop fronts from the city's own building kit, each with a name board
_,market=load(root/'market_open.rwg')
CUT=(0.65,7.3,-9.45,3.65)
kit=[]
for t,vs in market.items():
    for i in range(0,len(vs),3):
        f=vs[i:i+3]
        if t!=1 and all(CUT[0]<=v[0]<=CUT[1] and CUT[2]<=v[2]<=CUT[3] and -.05<=v[1]<=14 for v in f) and max(v[1] for v in f)>.1:kit.append((t,f))
assert len(kit)>=400
cx=(min(v[0] for _,f in kit for v in f)+max(v[0] for _,f in kit for v in f))/2
cz=(min(v[2] for _,f in kit for v in f)+max(v[2] for _,f in kit for v in f))/2
top=max(v[1] for _,f in kit for v in f)
def place(tx,tz,tint):
    pts=[]
    for tex,f in kit:
        g=[]
        for v in f:
            q=v[:];q[0],q[2],q[8],q[10]=tx-(v[0]-cx),tz-(v[2]-cz),-v[8],-v[10]
            for k in range(3):q[5+k]=min(1.,q[5+k]*tint[k])
            g.append(q);pts.append(q)
        out.setdefault(tex,[]).extend(g)
    block(min(p[0] for p in pts),.09,min(p[2] for p in pts),max(p[0] for p in pts),top,max(p[2] for p in pts))
src=(here/'bake_corniche.py').read_text()
start=src.index("FONT=dict(");end=src.index('def sign(name')
exec(src[start:end])
def sign(name,plane,at,board,ink=(.96,.91,.74)):
    def put(u0,u1,y0,y1,d0,d1,col):box(plane-d1,y0,at+u0,plane-d0,y1,at+u1,col,4.)
    w=len(name)*6*PX-PX;half=max(w/2+.45,4.4)
    put(-half,half,2.80,3.70,0,.10,board)
    for i,ch in enumerate(name):
        bits=FONT[ch]
        for r in range(7):
            row=int(bits[r*2:r*2+2],16)
            for k in range(5):
                if row&(16>>k):
                    u=-w/2+(i*6+k)*PX;y=3.25+(3-r)*PX
                    put(u,u+PX,y-PX/2,y+PX/2,.10,.125,ink)
tints=[(1,1,1),(1.12,1.04,.90),(.86,.98,1.10),(1.10,.90,.84),(.92,1.08,.94),(1.14,1.10,1.02)]
BOARDS=((.07,.24,.38),(.45,.20,.11),(.06,.30,.28),(.55,.16,.30),(.10,.30,.16),(.50,.12,.09),(.08,.34,.20),(.56,.33,.04))
panel=5.551-cx
NAMES=("LIGHTHOUSE CAFE","SURF SHOP","GRILL HOUSE","ISLAND MARKET","PEARL JEWELS","SHAWARMA","DIVE CENTER","MANGO JUICE","SUNRISE BAKERY","CAPTAIN FISH")
ENTRY=-408.
k=0
for i in range(12):
    z=-340.6-13.3*i
    if z<Z0+5:break
    if abs(z-ENTRY)<9:continue
    place(-21.15,z,tints[(k*5+1)%len(tints)]);sign(NAMES[k%len(NAMES)],-21.15-panel,z,BOARDS[(k*3+2)%len(BOARDS)]);k+=1
for x0,x1,z0,z1,speed in ((-45.2,-41.6,-404,-340,.95),(-45.2,-41.6,-492,-412,.9),(-28.8,-25.0,-400,-338,1.0),(-28.8,-25.0,-490,-412,.95),(-55.8,-52.2,-418,-370,.85)):
    length=2*(x1-x0+z1-z0)-8*.9+math.tau*.9
    for j in range(2 if x0<-50 else 3):rows.append('sidewalk_loop %g %g %g %g 0.9 %g %d %.2f'%(x0,z0,x1,z1,speed,1 if x0<-40 else -1,(j/3+.07)*length))

# ---- island three inland: a poor quarter of crooked, branching alleys
PATHS=[([(-12,-408),(2,-408),(14,-398),(31,-401),(46,-388),(68,-391),(84,-380)],2.2),
       ([(14,-398),(12,-382),(20,-368),(17,-352)],1.5),
       ([(46,-388),(44,-372),(54,-361),(72,-362)],1.4),
       ([(31,-401),(36,-418),(28,-433),(33,-452),(22,-470)],1.6),
       ([(36,-418),(55,-424),(66,-440),(88,-443)],1.5),
       ([(2,-408),(-3,-428),(6,-447),(-2,-470)],1.3),
       ([(28,-433),(12,-436),(6,-447)],1.2),
       ([(68,-391),(78,-408),(72,-424),(55,-424)],1.25)]
PLAZA=(31,-401,5.5)
LOTPOLY=[(-12,-346),(36,-340),(93,-356),(103,-428),(66,-488),(-12,-494)]
SEGS=[(a,b,w) for pts,w in PATHS for a,b in zip(pts,pts[1:])]
def seg_dist(p,a,b):
    ax,az=a;dx,dz=b[0]-ax,b[1]-az
    t=max(0,min(1,((p[0]-ax)*dx+(p[1]-az)*dz)/(dx*dx+dz*dz)))
    return math.hypot(p[0]-ax-dx*t,p[1]-az-dz*t)
def rect(cx_,cz_,w,d,ang):
    c,s=math.cos(ang),math.sin(ang)
    return [(cx_+c*u-s*v,cz_+s*u+c*v) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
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
def legal(r):
    if any(not inside(LOTPOLY,x,z) for x,z in r):return False
    for p in samples(r):
        if math.hypot(p[0]-PLAZA[0],p[1]-PLAZA[1])<PLAZA[2]:return False
        if any(seg_dist(p,a,b)<w for a,b,w in SEGS):return False
    return True
houses=[]
for size,tries in ((1.0,2200),(.78,1600),(.6,1200)):
    for _ in range(tries):
        x,z=rng.uniform(-12,103),rng.uniform(-494,-340)
        a,b,w=min(SEGS,key=lambda s:seg_dist((x,z),s[0],s[1]))
        if seg_dist((x,z),a,b)>14:continue
        ang=math.atan2(b[1]-a[1],b[0]-a[0])+rng.uniform(-.09,.09)
        r=rect(x,z,rng.uniform(3.6,6.4)*size,rng.uniform(3.2,5.0)*size,ang)
        if legal(r) and not any(math.dist(r[0],h[0])<12 and overlap(r,h,.06) for h in houses):houses.append(r)
for a,b,w in SEGS:
    l=math.dist(a,b);sx,sz=-(b[1]-a[1])/l*(w-.1),(b[0]-a[0])/l*(w-.1);y=.020+rng.random()*.006
    face4((a[0]-sx,y,a[1]-sz),(a[0]+sx,y,a[1]+sz),(b[0]+sx,y,b[1]+sz),(b[0]-sx,y,b[1]-sz),(.33,.29,.23))
for i in range(14):
    a,b=i*math.tau/14,(i+1)*math.tau/14
    tri((PLAZA[0],.030,PLAZA[1]),(PLAZA[0]+5.4*math.cos(a),.030,PLAZA[1]+5.4*math.sin(a)),(PLAZA[0]+5.4*math.cos(b),.030,PLAZA[1]+5.4*math.sin(b)),(.52,.47,.37),(0,1,0),2.)
flat(-23.5,ENTRY-3.5,-11,ENTRY+3.5,.026,(.55,.52,.45))
def stepped_block(r,y1,step=.8):
    # Collision that follows a turned wall closely enough to walk beside it.
    lo,hi=min(p[1] for p in r),max(p[1] for p in r);n=max(1,int(math.ceil((hi-lo)/step)))
    for i in range(n):
        z0,z1=lo+(hi-lo)*i/n,lo+(hi-lo)*(i+1)/n;xs_=[x for x,z in r if z0<=z<=z1]
        for k in range(4):
            (ax,az),(bx,bz)=r[k],r[(k+1)%4]
            for zz in (z0,z1):
                if abs(bz-az)>1e-6 and 0<=(zz-az)/(bz-az)<=1:xs_.append(ax+(bx-ax)*(zz-az)/(bz-az))
        if xs_ and max(xs_)-min(xs_)>.05:block(min(xs_),0,z0,max(xs_),y1,z1)
def wallface(a,b,n,u0,u1,y0,y1,off,col,kind=2.):
    l=math.dist(a,b);dx,dz=(b[0]-a[0])/l,(b[1]-a[1])/l
    p=lambda u,y:(a[0]+dx*u+n[0]*off,y,a[1]+dz*u+n[1]*off)
    quad(p(u0,y0),p(u1,y0),p(u1,y1),p(u0,y1),col,(n[0],0,n[1]),kind,((u0/29,y0/18.6),(u1/29,y0/18.6),(u1/29,y1/18.6),(u0/29,y1/18.6)))
WALLS=[(.66,.56,.42),(.58,.45,.35),(.55,.58,.52),(.70,.64,.52),(.50,.39,.31),(.45,.52,.58),(.68,.50,.36),(.61,.60,.55)]
DOORS=[(.18,.28,.33),(.30,.18,.11),(.16,.30,.22),(.40,.16,.12)]
for r in houses:
    h=rng.choice((2.7,3.0,3.1,3.4,5.2,5.6));col=WALLS[rng.randrange(len(WALLS))]
    hx=sum(p[0] for p in r)/4;hz=sum(p[1] for p in r)/4;walls=[]
    for k in range(4):
        a,b=r[k],r[(k+1)%4];l=math.dist(a,b);nx,nz=(b[1]-a[1])/l,-(b[0]-a[0])/l
        if ((a[0]+b[0])/2-hx)*nx+((a[1]+b[1])/2-hz)*nz<0:nx,nz=-nx,-nz
        shade=rng.uniform(.93,1.05)
        wallface(a,b,(nx,nz),0,l,-.05,h,0,tuple(c*shade for c in col),9.)
        wallface(a,b,(nx,nz),0,l,0,.55,.012,tuple(c*.62 for c in col),9.)
        wallface(a,b,(nx,nz),0,l,h,h+.28,.03,tuple(c*.80 for c in col))
        mid=((a[0]+b[0])/2+nx*1.2,(a[1]+b[1])/2+nz*1.2)
        walls.append((min(seg_dist(mid,s,t)-w for s,t,w in SEGS),k,a,b,l,(nx,nz)))
    quad(*[(x,h,z) for x,z in r],(.36,.33,.29),(0,1,0),2.)
    walls.sort()
    for rank,(_,k,a,b,l,nrm) in enumerate(walls[:2]):
        if l<1.5:continue
        if rank==0:
            u=rng.uniform(.3,max(.31,l-1.3))
            wallface(a,b,nrm,u-.07,u+1.02,0,2.17,.02,(.72,.68,.58));wallface(a,b,nrm,u,u+.95,0,2.1,.03,rng.choice(DOORS))
            spots=[v for v in (u-1.35,u+1.45) if .2<v<l-1.1]
        else:spots=[v for v in (l*.18,l*.62) if v<l-1.1]
        for f in range(2 if h>4.5 else 1):
            for v in (spots if f==0 else [l*.16,l*.60]):
                if v+.95>l-.1:continue
                y=1.05+f*2.45
                wallface(a,b,nrm,v-.06,v+.96,y-.06,y+1.01,.02,(.74,.70,.60));wallface(a,b,nrm,v,v+.9,y,y+.95,.03,(.11,.14,.17))
    if rng.random()<.5:
        tank=rng.choice(((.62,.64,.62),(.12,.13,.14),(.55,.30,.18)))
        box(hx-.45,h,hz-.45,hx+.45,h+.3,hz+.45,(.25,.23,.20));box(hx-.5,h+.3,hz-.5,hx+.5,h+1.25,hz+.5,tank)
    stepped_block(r,h)
# Washing lines across the alleys.
CLOTH=((.75,.73,.68),(.58,.16,.13),(.17,.33,.52),(.70,.55,.18),(.24,.45,.30),(.46,.28,.45))
for a,b,w in SEGS:
    l=math.dist(a,b);ux,uz=(b[0]-a[0])/l,(b[1]-a[1])/l;s=4.
    while s<l-1.2:
        px,pz=a[0]+ux*s,a[1]+uz*s
        if math.hypot(px-PLAZA[0],pz-PLAZA[1])>8:
            span=w+.35;at=lambda t,y:(px-uz*t,y,pz+ux*t);y=3.85+rng.uniform(-.1,.3)
            quad(at(-span,y),at(span,y),at(span,y+.02),at(-span,y+.02),(.12,.11,.10),(ux,0,uz),2.)
            t=-span+.35
            while t<span-.6:
                cw=rng.uniform(.25,.45);ch=rng.uniform(.28,.55)
                quad(at(t,y-ch),at(t+cw,y-ch),at(t+cw,y),at(t,y),rng.choice(CLOTH),(-ux,0,-uz),2.)
                t+=cw+rng.uniform(.18,.55)
        s+=rng.uniform(9.,13.)
# Palms and scrub fill what the houses leave, so no bare plate is left standing.
def bush(x,z,r,col):
    top_=(x,r*.9,z);ring=[(x+r*math.cos(j*math.tau/6),-.02,z+r*math.sin(j*math.tau/6)) for j in range(6)]
    mid=[(x+r*.8*math.cos(j*math.tau/6+.5),r*.55,z+r*.8*math.sin(j*math.tau/6+.5)) for j in range(6)]
    for j in range(6):
        for p in ((ring[j],ring[(j+1)%6],mid[j]),(mid[j],ring[(j+1)%6],mid[(j+1)%6]),(mid[j],mid[(j+1)%6],top_)):
            tri(*p,tuple(c*rng.uniform(.8,1.2) for c in col),normal(*p),2.)
def clear(x,z,r):
    if any(seg_dist((x,z),a,b)<w+r for a,b,w in SEGS) or math.hypot(x-PLAZA[0],z-PLAZA[1])<PLAZA[2]+r:return False
    if x<-11 and (x<-16 or abs(z-ENTRY)<4.5):return False
    return not any(inside(h,x+dx,z+dz) for h in houses if math.dist(h[0],(x,z))<9 for dx in (-r,0,r) for dz in (-r,0,r))
for _ in range(1500):
    x,z=rng.uniform(-17,110),rng.uniform(-503,-335)
    if inside(ISLAND3,x,z) and clear(x,z,1.0):bush(x,z,rng.uniform(.4,1.0),SCRUB)
n=0
for _ in range(600):
    x,z=rng.uniform(-10,106),rng.uniform(-500,-338)
    if n<34 and inside(ISLAND3,x,z) and clear(x,z,1.5):
        palm(x,z,1.2+rng.random()*.5,rng.random()*6);block(x-.25,0,z-.25,x+.25,4.5,z+.25);n+=1
rows+=['district -23.5 -506 112 -332 Lighthouse Quarter',
       'walk -23.5 %g -11 %g'%(ENTRY-3.5,ENTRY+3.5),'walk -12 -494 93 -346','walk -12 -346 36 -340',
       'flat -23.5 -506 112 -332 0.012']
rows+=['sidewalk_loop 28 -404 34 -398 0.9 0.75 1 1','sidewalk_loop 28 -404 34 -398 0.9 0.75 1 9']

rows=['mesh islands.rwg',*rows,*lamps]
save(root/'islands.rwg',magic,out)
(root/'islands.txt').write_text('\n'.join(rows)+'\n')
# The same coasts and alleys, for the city map.
def inc(name,poly):return 'static constexpr float %s[][2]{%s};\n'%(name,','.join('{%g.f,%g.f}'%p for p in poly))
(here/'islands.inc').write_text('// Generated by bake_islands.py.\n'+inc('coast1',ISLAND1)+inc('coast3',ISLAND3)+
    'static constexpr float islandPaths[][5]{%s};\n'%','.join('{%g.f,%g.f,%g.f,%g.f,%.1ff}'%(a[0],a[1],b[0],b[1],w*2) for a,b,w in SEGS))
print('houses',len(houses),'triangles',sum(map(len,out.values()))//3,'blocks',sum(r.startswith('block') for r in rows),'lamps',len(lamps))

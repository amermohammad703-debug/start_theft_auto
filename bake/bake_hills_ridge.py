#!/usr/bin/env python3
"""Harbor Hill: the shore road climbs north to high ground with a viewpoint above the sea.
Original layout. Writes hills.rwg and hills.txt only."""
import math,random,struct,sys
from pathlib import Path
root=Path(sys.argv[1])/'world'
rng=random.Random(5)
def load(p):
    d=p.read_bytes();magic,n=struct.unpack_from('<II',d);o=8;out={}
    for _ in range(n):
        t,c=struct.unpack_from('<II',d,o);o+=8
        out.setdefault(t,[]).extend(list(struct.unpack_from('<12f',d,o+48*k)) for k in range(c));o+=48*c
    return magic,out
magic,market=load(root/'market_open.rwg')
CUT=(0.65,7.3,-9.45,3.65)
kit=[(t,f) for t,vs in market.items() if t!=1 for f in (vs[i:i+3] for i in range(0,len(vs),3))
     if all(CUT[0]<=v[0]<=CUT[1] and CUT[2]<=v[2]<=CUT[3] and -.05<=v[1]<=14 for v in f) and max(v[1] for v in f)>.1]
out={};rows=[]
TOP=5.5;Z0,Z1,Z2=56.,100.,136.
def height(z):return .012+(TOP-.012)*min(1,max(0,(z-Z0)/(Z1-Z0)))
def tri(a,b,c,col,n,kind,tex=0,uv=((0,0),(0,0),(0,0))):
    out.setdefault(tex,[]).extend([[*p,*t,*col,*n,kind] for p,t in zip((a,b,c),uv)])
def quad(a,b,c,d,col,n,kind,tex=0):
    uv=[(p[0]*.29,p[2]*.29) if abs(n[1])>.5 else ((p[0]+p[2])/29,p[1]/18.6) for p in (a,b,c,d)]
    tri(a,b,c,col,n,kind,tex,(uv[0],uv[1],uv[2]));tri(a,c,d,col,n,kind,tex,(uv[0],uv[2],uv[3]))
def ground(x0,z0,x1,z1,col,kind,lift=0.,tex=0,step=3.):
    z=z0
    while z<z1-1e-6:
        zb=min(z+step,z1)
        if z<Z1<zb:zb=Z1
        x=x0
        while x<x1-1e-6:
            xb=min(x+step,x1);ya,yb=height(z)+lift,height(zb)+lift
            l=math.hypot(zb-z,yb-ya);k=rng.uniform(.96,1.04) if kind==2. and tex==0 else 1.
            quad((x,ya,z),(x,yb,zb),(xb,yb,zb),(xb,ya,z),tuple(c*k for c in col),(0,(zb-z)/l,-(yb-ya)/l),kind,tex);x=xb
        z=zb
def box(x0,y0,z0,x1,y1,z1,col,kind=2.,solid=False):
    c=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    for ids,n in (((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))):
        quad(*(c[i] for i in ids),col,n,kind)
    if solid:rows.append('block %g %g %g %g %g %g'%(x0,y0,z0,x1,y1,z1))
ASPHALT=(.604,.576,.525);FLAG=(.60,.57,.50);EARTH=(.40,.33,.23);GRASS=(.29,.36,.19);STONE=(.55,.49,.39)
# Climbing road, its sidewalks and lane lines.
ground(-40,Z0,-30,112,ASPHALT,1.,tex=1);ground(-40,122,-30,126,ASPHALT,1.,tex=1);ground(-40,112,-14,122,ASPHALT,1.,tex=1)
ground(-46,Z0,-40,Z1,FLAG,2.);ground(-30,Z0,-28,Z1,FLAG,2.)
z=Z0+1
while z<108:ground(-35.08,z,-34.92,z+2.4,(.86,.80,.55),2.,.006);z+=5.
for x in (-39.5,-30.62):ground(x,Z0,x+.12,112 if x<-35 else Z1+10,(.80,.79,.74),2.,.006)
for x in range(-36,-16,5):ground(x,116.92,x+2.4,117.08,(.86,.80,.55),2.,.006)
# Top of the hill.
ground(-30,106.8,-16,112,ASPHALT,1.,.006,tex=1)
ground(-46,Z1,-40,Z2,FLAG,2.);ground(-30,Z1,-10,112,FLAG,2.);ground(-30,122,-10,Z2,GRASS,2.)
ground(-14,112,-10,122,ASPHALT,1.,.004,tex=1);ground(-40,126,-30,Z2,GRASS,2.)
# Stone retaining walls down to the beach and the lots behind.
def wall(a,b,n,base,step=3.):
    l=math.dist(a,b);m=max(1,int(math.ceil(l/step)))
    for i in range(m):
        p=[(a[0]+(b[0]-a[0])*k/m,a[1]+(b[1]-a[1])*k/m) for k in (i,i+1)]
        k=rng.uniform(.9,1.06)
        quad((p[0][0],base,p[0][1]),(p[1][0],base,p[1][1]),(p[1][0],height(p[1][1]),p[1][1]),(p[0][0],height(p[0][1]),p[0][1]),tuple(c*k for c in STONE),(n[0],0,n[1]),9.)
wall((-46,Z0),(-46,Z2),(-1,0),-.7)
wall((-28,Z0),(-28,Z1),(1,0),-.2);wall((-28,Z1),(-10,Z1),(0,-1),-.2);wall((-10,Z1),(-10,Z2),(1,0),-.2);wall((-10,Z2),(-46,Z2),(0,1),-.7)
# Railings along every drop.
def rail(a,b):
    l=math.dist(a,b);m=int(l/2)+1
    for i in range(m+1):
        x,z=a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m;y=height(z)
        box(x-.05,y,z-.05,x+.05,y+1.02,z+.05,(.80,.80,.77),4.)
        if i:
            px,pz,py=last
            for h,t in ((1.02,.05),(.58,.03)):
                quad((px,py+h-t,pz),(x,y+h-t,z),(x,y+h+t,z),(px,py+h+t,pz),(.82,.82,.79),(0,0,1) if abs(x-px)>abs(z-pz) else (1,0,0),4.)
                quad((px,py+h+t,pz),(x,y+h+t,z),(x,y+h-t,z),(px,py+h-t,pz),(.82,.82,.79),(0,0,-1) if abs(x-px)>abs(z-pz) else (-1,0,0),4.)
        last=(x,z,y)
rail((-45.9,Z0),(-45.9,Z2-.1));rail((-28.1,Z0+.2),(-28.1,Z1));rail((-28,Z1+.1),(-10.1,Z1+.1));rail((-10.1,Z1),(-10.1,112.05));rail((-10.1,121.95),(-10.1,Z2));rail((-10,Z2-.1),(-46,Z2-.1))
# Close the sidewalk strip that does not climb.
box(-28,0,Z0-.3,-23.5,1.0,Z0+.3,STONE,9.);rows.append('block -28 0 %g -23.5 1.2 %g'%(Z0-.3,Z0+.3))
# Beach and water carry on beside the hill.
for z in range(90,200,10):
    quad((-68,-.52,z),(-68,-.52,z+10),(-46.25,-.10,z+10),(-46.25,-.10,z),(.80,.70,.49),(-.0194,1,0),31.)
    x=-200
    while x<-68:
        quad((x,-.40,z),(x,-.40,z+10),(min(x+12,-68),-.40,z+10),(min(x+12,-68),-.40,z),(.10,.33,.40),(0,1,0),30.);x+=12
# Houses on the crest, the same building kit as the shore, raised onto the hill.
xs=[v[0] for _,f in kit for v in f];zs=[v[2] for _,f in kit for v in f];ys=[v[1] for _,f in kit for v in f]
cx,cz=(min(xs)+max(xs))/2,(min(zs)+max(zs))/2
def place(tx,tz,heading,tint):
    pts=[]
    for tex,f in kit:
        for v in f:
            q=v[:];dx,dz,nx,nz=v[0]-cx,v[2]-cz,v[8],v[10]
            if heading==90:q[0],q[2],q[8],q[10]=tx+dz,tz-dx,nz,-nx
            else:q[0],q[2],q[8],q[10]=tx-dx,tz-dz,-nx,-nz
            q[1]+=TOP
            for k in range(3):q[5+k]=min(1.,q[5+k]*tint[k])
            out.setdefault(tex,[]).append(q);pts.append(q)
    X=[p[0] for p in pts];Z=[p[2] for p in pts]
    rows.append('block %g %g %g %g %g %g'%(min(X),TOP,min(Z),max(X),TOP+max(ys),max(Z)))
place(-21.5,129.5,90,(1.14,1.08,.92));place(-37.0,131.0,90,(.90,1.02,1.12))
# Name boards over the painted signs.
FONT=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ &',"""0E11111F111111 1E11111E11111E 0F10101010100F 1E11111111111E 1F10101E10101F 1F10101E101010 0F10101711110F
1111111F111111 0E04040404040E 0702020212120C 11121418141211 1010101010101F 111B1515111111 11191513111111 0E11111111110E 1E11111E101010
0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E 11111111110A04 1111111515150A 11110A040A1111 11110A04040404 1F01020408101F""".split()+['00000000000000','0C12140815120D']))
PX=.105
panel=5.551-cx
for name,col,tx in (("HILL CAFE",(.45,.20,.11),-21.5),("LOOKOUT STORE",(.07,.24,.38),-37.0)):
    plane=(129.5 if tx>-30 else 131.0)-panel;w=len(name)*6*PX-PX
    box(tx-4.4,TOP+2.80,plane-.10,tx+4.4,TOP+3.70,plane,col,4.)
    for i,ch in enumerate(name):
        for r in range(7):
            row=int(FONT[ch][r*2:r*2+2],16)
            for k in range(5):
                if row&(16>>k):
                    u=-w/2+(i*6+k)*PX;y=TOP+3.25+(3-r)*PX
                    box(tx-u-PX,y-PX/2,plane-.125,tx-u,y+PX/2,plane-.10,(.96,.91,.74),4.)
# Viewpoint benches.
for z in (104,110):
    y=TOP
    box(-44.3,y+.40,z-.9,-43.8,y+.52,z+.9,(.42,.27,.15));box(-43.85,y+.52,z-.9,-43.72,y+1.0,z+.9,(.42,.27,.15))
    for dz in (-.75,.75):box(-44.2,y,z+dz-.06,-43.9,y+.4,z+dz+.06,(.16,.17,.18),4.)
    rows.append('block -44.3 %g %g -43.72 %g %g'%(y,z-.9,y+1,z+.9))
# A water tower as the hill's landmark.
tx,tz=-15.0,107.0
for dx in (-1.5,1.5):
    for dz in (-1.5,1.5):box(tx+dx-.12,TOP,tz+dz-.12,tx+dx+.12,TOP+7,tz+dz+.12,(.24,.20,.17),4.)
for h in (2.4,4.8):
    box(tx-1.5,TOP+h,tz-1.56,tx+1.5,TOP+h+.1,tz-1.44,(.24,.20,.17),4.);box(tx-1.5,TOP+h,tz+1.44,tx+1.5,TOP+h+.1,tz+1.56,(.24,.20,.17),4.)
def drum(y0,y1,r0,r1,col,m=14):
    for i in range(m):
        a,b=i*math.tau/m,(i+1)*math.tau/m;mid=(a+b)/2;k=1.0 if i%2 else .92
        quad((tx+r0*math.cos(a),y0,tz+r0*math.sin(a)),(tx+r0*math.cos(b),y0,tz+r0*math.sin(b)),(tx+r1*math.cos(b),y1,tz+r1*math.sin(b)),(tx+r1*math.cos(a),y1,tz+r1*math.sin(a)),tuple(c*k for c in col),(math.cos(mid),0,math.sin(mid)),2.)
drum(TOP+7,TOP+10,2.3,2.3,(.62,.28,.18));drum(TOP+10,TOP+11.2,2.45,.1,(.30,.31,.33))
rows.append('block %g %g %g %g %g %g'%(tx-1.65,TOP,tz-1.65,tx+1.65,TOP+7,tz+1.65))
# Palms up the climb and around the top.
def tri2(a,b,c,col):
    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);l=math.sqrt(sum(q*q for q in n))
    if l<1e-7:return
    n=tuple(q/l for q in n)
    if n[1]<0:n=tuple(-q for q in n)
    tri(a,b,c,col,n,2.);tri(a,c,b,col,n,2.)
def palm(px,pz,s,rot):
    base=height(pz)
    def T(a,b,c,col):tri2(*[(px+q[0]*s,base+q[1]*s,pz+q[2]*s) for q in (a,b,c)],col)
    def ring(j,y,r):
        a=rot+j*math.tau/7;return (.012*y*y+r*math.cos(a),y,.004*y*y+r*math.sin(a))
    for k in range(12):
        y=k*.257;top=(k+1)*.257;r=.117+.044*math.exp(-y*2.5)
        for j in range(7):
            v=.37+.021*(j%3)+.021*(k%3);bark=(v,v*.83,v*.63)
            a,b,c,d=ring(j,y,r*.91),ring(j+1,y,r*.91),ring(j,top,r),ring(j+1,top,r)
            T(b,a,c,bark);T(b,c,d,bark)
    hub=(.11,3.02,.04)
    for j in range(13):
        high=j>=9;a=rot+j*2.4;R=(1.15 if high else 1.5)+.123*(j%4);d=(math.cos(a),math.sin(a));side=(-d[1],d[0])
        def pt(t,w,down):
            rise=(.9 if high else .41)*math.sin(t*2.54)-(.04 if high else .72)*t*t
            return (hub[0]+d[0]*R*t+side[0]*w,hub[1]+rise-down,hub[2]+d[1]*R*t+side[1]*w)
        g=(.192+.011*(j%5),.367+.013*(j%5),.128)
        for k in range(9):
            t=.1+.093*k;w=.27*max(0,math.sin(t*math.pi))**.8
            for sg in (-1,1):T(pt(t,0,0),pt(t+.08,sg*w*.7,w*.15),pt(min(1,t+.11),sg*w,w*.3),g);T(pt(t,0,0),pt(min(1,t+.11),sg*w,w*.3),pt(t+.075,0,0),g)
for i,z in enumerate((64,76,88)):palm(-44.6,z,1.3+.08*i,i)
for i,(x,z) in enumerate(((-26,104),(-12,104),(-28,126),(-12,125),(-43,122))):palm(x,z,1.35+.06*i,1.3*i)
for x,z in ((-26,104),(-12,104),(-28,126),(-12,125),(-43,122),(-44.6,64),(-44.6,76),(-44.6,88)):
    rows.append('block %g %g %g %g %g %g'%(x-.25,height(z),z-.25,x+.25,height(z)+4.5,z+.25))
for paint,x,z,h in (('ochre',-19,109.0,180),('slate',-23.5,109.0,0)):
    rows.append('parked_sedan %s %g %g %d -1.064985 -0.007559985 -2.3995 1.064985 1.445645 2.374635'%(paint,x,z,h))
d=bytearray(struct.pack('<II',magic,len(out)))
for t,v in out.items():
    d+=struct.pack('<II',t,len(v))
    for q in v:d+=struct.pack('<12f',*q)
(root/'hills.rwg').write_bytes(d)
head=['district -46 56 -10 136 Harbor Hill','mesh hills.rwg',
      'walk -46 56 -28 100','walk -46 100 -10 134','drive -40 56 -30 126','drive -32 112 -14 122','drive -30 106.8 -16 112',
      'ramps -46 56 -28 100 0.012 5.5','flat -46 100 -10 136 5.5']
# Drive regions and roads need the sidewalks of the top to be walkable too.
for x0,z0,x1,z1,start in ((-24.5,101.5,-17,105.4,.5),(-24.5,101.5,-17,105.4,11.0)):
    rows.append('sidewalk_loop %g %g %g %g 0.9 0.8 1 %g'%(x0,z0,x1,z1,start))
(root/'hills.txt').write_text('\n'.join(head+rows)+'\n')
print('kit',len(kit),'vertices',sum(map(len,out.values())),'rows',len(head)+len(rows))

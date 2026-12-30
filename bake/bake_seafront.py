#!/usr/bin/env python3
"""Seafront expansion: a side street from Market Street to a straight shore road with shops, sand and sea.
Writes new files only; the sealed market assets stay as they are. Layout is original, not traced."""
import math,struct,sys
from pathlib import Path
root=Path(sys.argv[1])/'world'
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
magic,market=load(root/'market_open.rwg')
# One west-side building makes way for the side street.
CUT=(0.65,7.3,-9.45,3.65)
def inside(f):return all(CUT[0]<=v[0]<=CUT[1] and CUT[2]<=v[2]<=CUT[3] and -0.05<=v[1]<=14 for v in f)
kept={};kit=[]
for t,vs in market.items():
    for i in range(0,len(vs),3):
        f=vs[i:i+3]
        if t!=1 and inside(f) and max(v[1] for v in f)>0.1:kit.append((t,f))
        else:kept.setdefault(t,[]).extend(f)
if len(kit)<400:raise SystemExit('building kit not found: %d'%len(kit))
save(root/'market_open_sea.rwg',magic,kept)
out={};rows=[]
def tri(tex,a,b,c,tint,n,kind,uv=((0,0),(0,0),(0,0))):
    out.setdefault(tex,[]).extend([[*p,*t,*tint,*n,kind] for p,t in zip((a,b,c),uv)])
def flat(x0,z0,x1,z1,y0,tint,kind,tex=0,y1=None):
    y1=y0 if y1 is None else y1
    p=[(x0,y0,z0),(x0,y0,z1),(x1,y1,z1),(x1,y1,z0)];uv=[(q[0]*.29,q[2]*.29) for q in p]
    l=((y1-y0)**2+(x1-x0)**2)**.5;n=((y0-y1)/l,(x1-x0)/l,0)
    tri(tex,p[0],p[1],p[2],tint,n,kind,(uv[0],uv[1],uv[2]));tri(tex,p[0],p[2],p[3],tint,n,kind,(uv[0],uv[2],uv[3]))
def cut_flat(x0,z0,x1,z1,y,tint,kind,tex=0,step=6.):
    z=z0
    while z<z1-1e-6:
        x=x0
        while x<x1-1e-6:
            flat(x,z,min(x+step,x1),min(z+step,z1),y,tint,kind,tex);x+=step
        z+=step
def box(x0,y0,z0,x1,y1,z1,tint,kind=2.,solid=False):
    c=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    for ids,n in (((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))):
        a,b,d,e=(c[i] for i in ids);tri(0,a,b,d,tint,n,kind);tri(0,a,d,e,tint,n,kind)
    if solid:rows.append('block %g %g %g %g %g %g'%(x0,y0,z0,x1,y1,z1))
ASPHALT=(.604,.576,.525);FLAG=(.60,.57,.50);KERB=(.70,.662,.56);EARTH=(.34,.31,.26)
Z0,Z1=-62.,56.
# Ground under the lots, roads, sidewalks.
cut_flat(-23.5,Z0,-8.6,Z1,-.02,EARTH,2.)
cut_flat(-8.6,3.5,.8,Z1,.006,EARTH,2.);cut_flat(-8.6,Z0,.8,-9.3,.006,EARTH,2.)
cut_flat(-40,Z0,-30,Z1,.012,ASPHALT,1.,tex=1)
cut_flat(-30,-6.9,3.0,1.1,.012,ASPHALT,1.,tex=1)
flat(3.0,-6.9,5.1,1.1,.012,ASPHALT,1.,tex=1,y1=.089)
flat(5.1,-6.9,11.24,1.1,.0892,ASPHALT,1.,tex=1)
for z0,z1 in ((Z0,-6.9),(1.1,Z1)):
    cut_flat(-30,z0,-23.5,z1,.088,FLAG,2.,step=3.)
    box(-30,0,z0,-29.86,.092,z1,KERB)
    box(-40,0,z0,-39.86,.092,z1,KERB)
cut_flat(-23.5,-9.3,5.1,-6.9,.088,FLAG,2.,step=3.);cut_flat(-23.5,1.1,5.1,3.5,.088,FLAG,2.,step=3.)
box(-23.5,0,-7.04,5.1,.092,-6.9,KERB);box(-23.5,0,1.1,5.1,.092,1.24,KERB)
# Lane markings.
z=Z0+2
while z<Z1-3:
    flat(-35.08,z,-34.92,z+2.4,.016,(.86,.80,.55),2.);z+=5.
flat(-39.5,Z0,-39.38,Z1,.016,(.80,.79,.74),2.);flat(-30.62,Z0,-30.5,-7.2,.016,(.80,.79,.74),2.);flat(-30.62,1.4,-30.5,Z1,.016,(.80,.79,.74),2.)
# Promenade, railing, beach and water.
cut_flat(-46,Z0,-40,Z1,.088,(.66,.60,.50),2.,step=3.)
z=Z0
while z<=Z1+.01:
    box(-46.02,.088,z-.05,-45.92,1.02,z+.05,(.80,.80,.77),4.);z+=2.
box(-46.04,.98,Z0,-45.9,1.08,Z1,(.82,.82,.79),4.);box(-46.02,.55,Z0,-45.94,.60,Z1,(.70,.70,.68),4.)
box(-46.25,-.6,-90,-46.0,.09,90,(.52,.50,.46))
rows.append('block -46.3 0 %g -45.9 1.1 %g'%(Z0,Z1))
for z in range(-90,90,10):
    flat(-68,z,-46.25,z+10,-.52,(.80,.70,.49),31.,y1=-.10)
    x=-200
    while x<-68:
        flat(x,z,min(x+12,-68),z+10,-.40,(.10,.33,.40),30.);x+=12
    flat(-71,z,-67.4,z+10,-.50,(.10,.33,.40),30.,y1=-.43)
# End barriers.
for z in (Z0,):
    for x in range(-40,-30,2):
        box(x+.1,0,z-.25,x+1.9,.85,z+.25,(.80,.78,.72) if (x//2)%2 else (.62,.20,.15))
    rows.append('block -46 0 %g -23.5 1.2 %g'%(z-.3,z+.3))
# Lamps on the promenade edge.
for z in (-52,-36,-20,-4,12,28,44):
    box(-40.72,.088,z-.08,-40.56,4.0,z+.08,(.20,.22,.21),4.)
    box(-40.72,3.92,z-.09,-39.95,4.02,z+.09,(.20,.22,.21),4.)
    box(-40.14,3.82,z-.17,-39.78,3.93,z+.17,(.95,.86,.62),6.)
    rows.append('block -40.8 0.088 %g -40.48 4.3 %g'%(z-.16,z+.16))
    rows.append('lamp -39.96 4.067 %g'%z)
# Shop fronts copied from the city's own building kit.
cx=sum(v[0] for _,f in kit for v in f)/(3*len(kit))
xs=[v[0] for _,f in kit for v in f];zs=[v[2] for _,f in kit for v in f];ys=[v[1] for _,f in kit for v in f]
cx,cz=(min(xs)+max(xs))/2,(min(zs)+max(zs))/2
def place(tx,tz,heading,tint):
    pts=[]
    for tex,f in kit:
        g=[]
        for v in f:
            q=v[:];dx,dz,nx,nz=v[0]-cx,v[2]-cz,v[8],v[10]
            if heading==180:q[0],q[2],q[8],q[10]=tx-dx,tz-dz,-nx,-nz
            elif heading==90:q[0],q[2],q[8],q[10]=tx+dz,tz-dx,nz,-nx
            else:q[0],q[2],q[8],q[10]=tx-dz,tz+dx,-nz,nx
            for k in range(3):q[5+k]=min(1.,q[5+k]*tint[k])
            g.append(q);pts.append(q)
        out.setdefault(tex,[]).extend(g)
    X=[p[0] for p in pts];Z=[p[2] for p in pts]
    rows.append('block %g 0.09 %g %g %g %g'%(min(X),min(Z),max(X),max(ys),max(Z)))
tints=[(1,1,1),(1.12,1.04,.90),(.86,.98,1.10),(1.10,.90,.84),(.92,1.08,.94),(1.14,1.10,1.02)]
for i,z in enumerate((-55.6,-42.3,-29.0,-15.75,9.95,23.25,36.55,49.55)):
    place(-21.15,z,180,tints[i%len(tints)])
place(-9.0,5.9,90,tints[3]);place(-9.0,-11.7,270,tints[2])
# Palms along the promenade: an original trunk-and-frond shape, baked still.
def tri2(a,b,c,col):
    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    nx,ny,nz=u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]
    l=math.sqrt(nx*nx+ny*ny+nz*nz)
    if l<1e-7:return
    n=(nx/l,ny/l,nz/l)
    if n[1]<0:n=tuple(-q for q in n)
    tri(0,a,b,c,col,n,2.);tri(0,a,c,b,col,n,2.)
def palm(px,pz,s,rot):
    lean=.13 if int(pz)%2 else -.10
    def center(y):return (lean*y*y*.12,y,.034*y*y*.12)
    def T(a,b,c,col):tri2(*[(px+q[0]*s,.088+q[1]*s,pz+q[2]*s) for q in (a,b,c)],col)
    def ring(j,y,r):
        a=rot+j*math.tau/7;c=center(y);return (c[0]+r*math.cos(a),c[1],c[2]+r*math.sin(a))
    for k in range(12):
        y=k*.25733;top=(k+1)*.25733;r=.117+.044*math.exp(-y*2.5)
        for j in range(7):
            v=.37+.021*(j%3)+.021*(k%3);bark=(v,v*.83,v*.63);scar=(v*.81,v*.68,v*.48)
            a,b=ring(j,y,r*.91),ring(j+1,y,r*.91);c,d=ring(j,top-.023,r),ring(j+1,top-.023,r);e,f=ring(j,top,r*.91),ring(j+1,top,r*.91)
            T(b,a,c,bark);T(b,c,d,bark);T(d,c,e,scar);T(d,e,f,scar)
    hub=center(3.02)
    for j in range(13):
        high=j>=9;a=rot+j*2.3999632;R=(1.15 if high else 1.50)+.123*(j%4)
        d=(math.cos(a),math.sin(a));side=(-d[1],d[0])
        def pt(t,w,down):
            rise=(.90 if high else .41)*math.sin(t*2.54)-(.04 if high else .72)*t*t
            return (hub[0]+d[0]*R*t+side[0]*w,hub[1]+rise-down,hub[2]+d[1]*R*t+side[1]*w)
        g=(.192+.011*(j%5),.367+.013*(j%5),.128+.006*(j%3))
        for k in range(6):
            t,u=k/6,(k+1)/6;w=.018*(1-.78*t);ww=.018*(1-.78*u)
            T(pt(t,-w,0),pt(t,w,0),pt(u,ww,0),(.28,.40,.15));T(pt(t,-w,0),pt(u,ww,0),pt(u,-ww,0),(.28,.40,.15))
        for sign in (-1,1):
            for k in range(9):
                t=.16+.084*k+(.034 if sign>0 else 0)
                w=(.234 if high else .289)*max(0,math.sin(t*math.pi))**.83;end=min(1,t+.105)
                b,c=pt(t,sign*.006,0),pt(t+.074,sign*.012,0);dd,e=pt(t+.076,sign*w*.67,w*.15),pt(end,sign*w,w*.29)
                T(b,dd,e,g);T(b,e,c,tuple(q*.87 for q in g))
for i,z in enumerate((-44,-28,-12,4,20,36,50)):
    palm(-41.0,z,1.38+.05*(i%3),.7*i)
    box(-41.3,.088,z-.3,-40.7,.24,z+.3,KERB)
    rows.append('block -41.3 0.088 %g -40.7 4.5 %g'%(z-.3,z+.3))
# Each shop front gets its own name board over the repeated painted sign.
FONT=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ &',"""0E11111F111111 1E11111E11111E 0F10101010100F 1E11111111111E 1F10101E10101F 1F10101E101010 0F10101711110F
1111111F111111 0E04040404040E 0702020212120C 11121418141211 1010101010101F 111B1515111111 11191513111111 0E11111111110E 1E11111E101010
0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E 11111111110A04 1111111515150A 11110A040A1111 11110A04040404 1F01020408101F""".split()+['00000000000000','0C12140815120D']))
PX=.105
def sign(name,heading,at,plane,board,ink=(.96,.91,.74)):
    # u runs left to right as read from the street; d is out of the wall.
    def put(u0,u1,y0,y1,d0,d1,col):
        if heading==180:box(plane-d1,y0,at+u0,plane-d0,y1,at+u1,col,4.)
        elif heading==90:box(at-u1,y0,plane-d1,at-u0,y1,plane-d0,col,4.)
        else:box(at+u0,y0,plane+d0,at+u1,y1,plane+d1,col,4.)
    w=len(name)*6*PX-PX
    half=max(w/2+.45,4.4)
    put(-half,half,2.80,3.70,0,.10,board)
    for i,ch in enumerate(name):
        bits=FONT[ch]
        for r in range(7):
            row=int(bits[r*2:r*2+2],16)
            for k in range(5):
                if row&(16>>k):
                    u=-w/2+(i*6+k)*PX;y=3.25+(3-r)*PX
                    put(u,u+PX,y-PX/2,y+PX/2,.10,.125,ink)
NAMES=("BLUE WAVE CAFE","CORNICHE BAKERY","FISH MARKET","ICE CREAM","PALM PHONES","SUNSET GRILL","SEA PHARMACY","JUICE CORNER")
BOARDS=((.07,.24,.38),(.45,.20,.11),(.06,.30,.28),(.55,.16,.30),(.10,.30,.16),(.50,.12,.09),(.08,.34,.20),(.56,.33,.04))
panel=5.551-cx
for name,col,z in zip(NAMES,BOARDS,(-55.6,-42.3,-29.0,-15.75,9.95,23.25,36.55,49.55)):sign(name,180,z,-21.15-panel,col)
sign("SEA STREET BOOKS",90,-9.0,5.9-panel,(.25,.14,.30));sign("NET & ROPE",270,-9.0,-11.7+panel,(.10,.18,.24))
# Parked cars clear of the through lanes and the junction, and people on both sidewalks.
for paint,x,z,h in (('sage',-30.95,-49,180),('ochre',-30.95,-35,180),('original',-30.95,-22,180),('slate',-30.95,14,180),('sage',-30.95,31,180),('original',-30.95,47,180),('ochre',-38.8,-40,0),('slate',-38.8,8,0),('original',-38.8,40,0)):
    rows.append('parked_sedan %s %g %g %d -1.064985 -0.007559985 -2.3995 1.064985 1.445645 2.374635'%(paint,x,z,h))
for x0,x1,z0,z1,speed in ((-45.2,-41.6,-52,-22,.95),(-45.2,-41.6,-17,13,.82),(-45.2,-41.6,18,50,1.05),(-28.8,-25.0,-54,-12,1.0),(-28.8,-25.0,6,50,.9)):
    length=2*(x1-x0+z1-z0)-8*.9+math.tau*.9
    for k in range(3):rows.append('sidewalk_loop %g %g %g %g 0.9 %g %d %.2f'%(x0,z0,x1,z1,speed,1 if x0<-40 else -1,(k/3+.07)*length))
save(root/'seafront.rwg',magic,out)
head=['district -46 -62 -18 56 Seafront','district -30 -9.3 5.1 3.5 Sea Street',
 'mesh seafront.rwg','replace market_open.rwg market_open_sea.rwg','unblock 0.79 0.09 -9.3 5.47 6.45 3.5',
 'walk -46 -62 -23.5 56','walk -30 -9.3 6.5 3.5','drive -40 -62 -30 56','drive -32 -6.9 11.3 1.1',
 'flat -46 -62 -40 56 0.088','flat -40 -62 -30 56 0.012','flat -30 -62 -23.5 56 0.088','flat -30 -6.9 3 1.1 0.012',
 'ramp_x 3 -6.9 5.1 1.1 0.012 0.088','flat -23.5 -9.3 5.1 -6.9 0.088','flat -23.5 1.1 5.1 3.5 0.088']
(root/'seafront.txt').write_text('\n'.join(head+rows)+'\n')
print('kit triangles',len(kit),'mesh vertices',{t:len(v) for t,v in out.items()},'rows',len(head)+len(rows))

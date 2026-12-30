#!/usr/bin/env python3
"""North Docks: a working port on the first island's north shore. A service road that forks into a loop,
warehouses, stacked containers, two gantry cranes, timber piers with boats, and a fish market. Level ground.
Original layout. bake_port.py ASSETS writes world/port.rwg and port.txt. Safe to run again."""
import math,random,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here/'bake_islands.py').read_text();east=(here/'bake_east.py').read_text()
A=Path(sys.argv[1]);root=A/'world'
def part(text,a,b):exec(text[text.index(a):text.index(b)],globals())
part(src,'def load(p):','# ---- the Corniche no longer')
part(src,'rng=random.Random(2029)',"# ---- the islands' coasts")
part(src,'def inside(poly,x,z):','def ground(poly,y,col):')
Y=.012
def H(z):return Y
part(east,'def spline(p,step=3.6):','HALF=4.2')
part(east,'def ribbon(pts,o0,o1','for n,r in enumerate(ROADS):')
part(east,'def seg_dist(p,a,b):','def road_d(p)')
FONT_SRC=(here/'bake_corniche.py').read_text();part(FONT_SRC,'FONT=dict(','def sign(name')
HALF=4.0
ENTRY=spline([(120,56),(120,66),(118.6,71),(115.8,77),(113.5,84),(116,95),(123,101),(132,104)],3.)  # between the backdrop blocks
LOOP=spline([(132,104),(150,108),(166,110),(170,120),(158,130),(142,140),(122,148),(100,147),(92,134),(94,116),(108,105),(132,104)])
ROADS=[ENTRY,LOOP];WIDTHS=[3.3,HALF]
RS=[(a,b) for r in ROADS for a,b in zip(r,r[1:])]
def road_d(p):return min(seg_dist(p,a,b) for a,b in RS)
YARD=[(86,97),(182,97),(182,114),(172,129),(148,147),(127,160),(86,161)]
# Concrete yard, laid in slabs.
x=86.
while x<183:
    z=97.
    while z<162:
        if inside(YARD,x+2,z+2):
            k=rng.uniform(.965,1.035)
            flat(x,z,x+4,z+4,.004,tuple(c*k for c in (.47,.46,.43)))
        z+=4.
    x+=4.

for n,r in enumerate(ROADS):
    w=WIDTHS[n]
    ribbon(r,-w,w,.030+n*.004,ASPHALT,1.,1)
    for s in (-1,1):ribbon(r,s*(w-.14),s*w,.040+n*.002,(.80,.62,.12))
    ribbon(r,-.07,.07,.046,(.86,.82,.70),dash=True)

taken=[]   # footprints already used
def free(x0,z0,x1,z1,gap=.6):
    if any(not inside(YARD,x,z) for x in (x0,x1) for z in (z0,z1)):return False
    nx,nz=int((x1-x0)/1.2)+2,int((z1-z0)/1.2)+2
    for i in range(nx):
        for j in range(nz):
            p=(x0+(x1-x0)*i/(nx-1),z0+(z1-z0)*j/(nz-1))
            if road_d(p)<HALF+.9:return False
    return not any(x0<c+gap and x1>a-gap and z0<d+gap and z1>b-gap for a,b,c,d in taken)
def solid(x0,y0,z0,x1,y1,z1):block(x0,y0,z0,x1,y1,z1);taken.append((x0,z0,x1,z1))

def lettering(name,cx,y,z,face,px=.13,ink=(.96,.92,.76),board=(.08,.14,.20)):
    # A name board on a wall that faces -z (face=-1) or +z (face=1).
    w=len(name)*6*px-px
    box(cx-w/2-.4,y-.62,min(z,z+face*.08),cx+w/2+.4,y+.62,max(z,z+face*.08),board,4.)
    for i,ch in enumerate(name):
        bits=FONT[ch]
        for r in range(7):
            row=int(bits[r*2:r*2+2],16)
            for k in range(5):
                if row&(16>>k):
                    u=-w/2+(i*6+k)*px
                    x=cx-face*-u if face>0 else cx-u
                    yy=y+(3-r)*px
                    box(x-px/2,yy-px/2,min(z+face*.08,z+face*.11),x+px/2,yy+px/2,max(z+face*.08,z+face*.11),ink,4.)
def warehouse(x0,z0,x1,z1,wall,roof,name):
    h=5.2;mid=(z0+z1)/2;ridge=h+1.5
    box(x0,0,z0,x1,h,z1,wall,9.)
    face4((x0-.3,h,z0-.3),(x1+.3,h,z0-.3),(x1+.3,ridge,mid),(x0-.3,ridge,mid),roof,4.)
    face4((x0-.3,ridge,mid),(x1+.3,ridge,mid),(x1+.3,h,z1+.3),(x0-.3,h,z1+.3),roof,4.)
    for x in (x0,x1):
        p=((x,h,z0),(x,ridge,mid),(x,h,z1));tri(*p,wall,(-1 if x==x0 else 1,0,0),2.)
    x=x0+.8
    while x<x1-.1:
        for zz,o in ((z0,-.03),(z1,.03)):box(x-.04,0,zz+o-.02,x+.04,h,zz+o+.02,tuple(c*.82 for c in wall),4.)
        x+=1.6
    face=-1 if road_d(((x0+x1)/2,z0-3))<road_d(((x0+x1)/2,z1+3)) else 1
    zf=z0 if face<0 else z1;cx=(x0+x1)/2
    for dx in (-(x1-x0)*.28,(x1-x0)*.28):
        box(cx+dx-1.5,0,min(zf,zf+face*.07),cx+dx+1.5,3.1,max(zf,zf+face*.07),(.20,.24,.26),4.)
        for i in range(8):box(cx+dx-1.5,.3+i*.36,min(zf+face*.07,zf+face*.09),cx+dx+1.5,.34+i*.36,max(zf+face*.07,zf+face*.09),(.36,.40,.41),4.)
    lettering(name,cx,4.15,zf,face)
    solid(x0,0,z0,x1,h,z1)
def fit(cx,cz,w,d,reach=14):
    for r in range(reach):
        for k in range(max(1,r*6)):
            a=k*math.tau/max(1,r*6);x,z=cx+r*math.cos(a),cz+r*math.sin(a)
            if free(x-w/2,z-d/2,x+w/2,z+d/2):return x,z
for name,cx,cz,w,d,wall,roof in (('NORTH DOCKS',137,119,17,10,(.55,.60,.63),(.42,.19,.13)),('COLD STORE',108,126,13,11,(.74,.72,.66),(.20,.30,.34)),
                                 ('SALT DEPOT',124,135,14,8,(.66,.52,.38),(.24,.25,.26)),('CUSTOMS',152,120,10,8,(.70,.62,.48),(.36,.18,.12))):
    p=fit(cx,cz,w,d)
    if p:warehouse(p[0]-w/2,p[1]-d/2,p[0]+w/2,p[1]+d/2,wall,roof,name)
    else:print('no room for',name)
for px,pz in ((96,160),(136,154)):taken.append((px-3.2,pz-10,px+3.2,pz+1))   # keep the way onto the piers open
CARGO=((.62,.16,.12),(.12,.30,.52),(.16,.42,.26),(.78,.50,.10),(.55,.55,.52),(.38,.14,.36),(.10,.44,.46))
def container(x0,z0,y,along,col):
    w,d=(6.1,2.45) if along else (2.45,6.1)
    box(x0,y,z0,x0+w,y+2.55,z0+d,col,4.)
    dark=tuple(c*.68 for c in col)
    n=11
    for i in range(1,n):
        t=i/n
        if along:
            for zz in (z0-.025,z0+d+.005):box(x0+w*t-.06,y+.14,zz,x0+w*t+.06,y+2.4,zz+.02,dark,4.)
        else:
            for xx in (x0-.025,x0+w+.005):box(xx,y+.14,z0+d*t-.06,xx+.02,y+2.4,z0+d*t+.06,dark,4.)
    box(x0-.03,y+2.47,z0-.03,x0+w+.03,y+2.58,z0+d+.03,dark,4.)
def crane(x,z,col):
    # A rail gantry: four legs, a high girder reaching over the quay, a cab and a hanging box.
    for dx in (-4.5,3.9):
        for dz in (-2.6,2.0):
            box(x+dx,0,z+dz,x+dx+.6,13,z+dz+.6,col,4.)
            solid(x+dx,0,z+dz,x+dx+.6,13,z+dz+.6)
        box(x+dx-.2,.0,z-3.1,x+dx+.8,.35,z+3.1,(.16,.16,.17),4.)
        box(x+dx,6.2,z-2.0,x+dx+.6,6.7,z+2.0,col,4.)
    for dz in (-2.6,2.0):box(x-4.5,13,z+dz,x+4.5,14,z+dz+.6,col,4.)
    box(x-1.0,14,z-4.,x+1.0,15.2,z+15.,col,4.)
    box(x-.9,15.2,z+1.,x+.9,18.6,z+1.6,col,4.)
    for zz in (z-3.6,z+14.4):
        face4((x-.08,18.6,z+1.2),(x+.08,18.6,z+1.2),(x+.08,15.2,zz),(x-.08,15.2,zz),(.14,.14,.15),4.)
    box(x-1.2,11.6,z+3.2,x+1.2,13.9,z+5.4,(.86,.85,.80),4.)
    box(x-.04,7.4,z+10.0,x+.04,14,z+10.08,(.12,.12,.12),4.)
    box(x-1.2,5.0,z+9.2,x+1.2,7.4,z+10.9,CARGO[1],4.)
for cx,cz,col in ((105.5,157.2,(.82,.60,.10)),(118.5,156.5,(.62,.18,.12))):
    if free(cx-5,cz-3.0,cx+5,cz+2.9,0):crane(cx,cz,col)
    else:print('no room for crane',cx)
loops=0
for x in range(96,172,4):
    for z in (106,112,120,128,136,142):
        if loops<4 and free(x-3,z-3,x+3,z+3,.3):
            loops+=1;taken.append((x-3,z-3,x+3,z+3))
            for j,d in ((0,1),(1,-1)):rows.append('sidewalk_loop %g %g %g %g 0.9 %g %d %g'%(x-2.6,z-2.6,x+2.6,z+2.6,.8+.1*j,d,1+j*9))
count=0
for _ in range(1400):
    along=rng.random()<.6;w,d=(6.1,2.45) if along else (2.45,6.1)
    x0=round(rng.uniform(88,176)/1.3)*1.3;z0=round(rng.uniform(98,156)/1.3)*1.3
    if count<46 and free(x0,z0,x0+w,z0+d,.35 if rng.random()<.6 else 1.6):
        tiers=rng.choice((1,1,1,2,2,3))
        for t in range(tiers):container(x0,z0,t*2.57,along,CARGO[rng.randrange(len(CARGO))]);count+=1
        solid(x0,0,z0,x0+w,tiers*2.57,z0+d)
# Fish market: awnings and crates along the inner side of the road.
AWN=((.70,.16,.14),(.10,.36,.60),(.86,.62,.12),(.12,.46,.34))
stalls=0
for x in range(96,168,3):
    for z in (112,113.5,115,140,141.5):
        if stalls<10 and free(x-1.2,z-.9,x+1.2,z+.9,.3):
            c=AWN[stalls%4];stalls+=1
            for dx in (-1.15,1.07):
                for dz in (-.85,.77):box(x+dx,0,z+dz,x+dx+.08,2.3,z+dz+.08,(.30,.24,.18),4.)
            face4((x-1.3,2.45,z-1.05),(x+1.3,2.45,z-1.05),(x+1.3,2.15,z+1.05),(x-1.3,2.15,z+1.05),c,2.)
            box(x-1.0,0,z-.55,x+1.0,.85,z+.45,(.50,.36,.20))
            for k in range(5):box(x-.9+k*.38,.85,z-.4,x-.6+k*.38,1.0,z+.3,((.62,.70,.74),(.80,.42,.30))[k%2])
            solid(x-1.2,0,z-.9,x+1.2,2.3,z+.9)
for _ in range(500):
    x,z=rng.uniform(88,178),rng.uniform(99,157);s=rng.uniform(.35,.6)
    if len(taken)<150 and free(x-s,z-s,x+s,z+s,.2):
        box(x-s,0,z-s,x+s,s*1.7,z+s,rng.choice(((.52,.38,.21),(.44,.31,.17),(.30,.32,.33))))
        solid(x-s,0,z-s,x+s,s*1.7,z+s)
# Two timber piers over the water, with bollards and boats.
def coast_z(x):return 163.+(x-128)*-5./88. if x<=128 else 163-(x-128)*.7
def pier(x,z0,z1):
    z=z0
    while z<z1:
        k=rng.uniform(.9,1.08);box(x-2.2,-.18,z,x+2.2,.03,min(z+.55,z1),(.47*k,.33*k,.20*k));z+=.6
    for z in range(int(z0)+2,int(z1)+1,4):
        for dx in (-2.15,1.9):
            box(x+dx,-1.2,z-.12,x+dx+.25,.45,z+.13,(.25,.18,.11))
            box(x+dx+.02,.45,z-.1,x+dx+.23,.55,z+.11,(.12,.12,.13),4.)
    rows.append('walk %g %g %g %g'%(x-1.9,z0-6,x+1.9,z1-.3))
def boat(x,z,c):
    rim=[(x-1.3,.25,z-3),(x+1.3,.25,z-3),(x+1.45,.3,z+1.2),(x,.5,z+3.8),(x-1.45,.3,z+1.2)]
    keel=[(x-.8,-.7,z-2.7),(x+.8,-.7,z-2.7),(x+.8,-.7,z+1),(x,-.55,z+2.8),(x-.8,-.7,z+1)]
    for k in range(5):
        a,b,cc,d=rim[k],rim[(k+1)%5],keel[(k+1)%5],keel[k];face4(a,b,cc,d,c,2.)
    for p in ((rim[0],rim[1],rim[2]),(rim[0],rim[2],rim[4]),(rim[4],rim[2],rim[3])):
        tri(*[(q[0],q[1]-.12,q[2]) for q in p],(.55,.42,.27),(0,1,0),2.)
    box(x-.7,.13,z-2.2,x+.7,1.5,z-.6,(.88,.87,.82));box(x-.8,1.5,z-2.3,x+.8,1.62,z-.5,c)
    box(x-.04,.13,z+.9,x+.04,3.4,z+.98,(.30,.22,.14),4.)
pier(96,160,184);pier(136,154,176)
for x,z,c in ((100.3,175,(.10,.30,.50)),(91.7,170,(.62,.16,.12)),(140.3,168,(.14,.40,.28)),(131.7,172,(.80,.56,.12)),(158,152,(.62,.16,.12))):boat(x,z,c)
for x,z in ((113,100),(127,97),(143,99),(160,101),(176,108),(97,104),(88,122),(166,133),(150,143),(131,156),(109,157),(90,140)):
    if free(x-.4,z-.4,x+.4,z+.4,0):lamp(x,z,1 if x<130 else -1,Y);solid(x-.1,0,z-.1,x+.1,4,z+.1)

for r,w in zip(ROADS,WIDTHS):
    for a,b in zip(r,r[1:]):rows.append('road_link %.2f %.2f %.2f %.2f %g'%(*a,*b,w))
# Parked cars on the straights of the loop, and people about the yard.
PAINTS=('ochre','slate','sage','original');parked=[]
for a,b in zip(LOOP,LOOP[1:]):
    dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);mx_,mz_=(a[0]+b[0])/2,(a[1]+b[1])/2
    if len(parked)>=3 or min(abs(dx),abs(dz))>.2*l:continue
    px,pz=mx_+dz/l*(HALF-1.25),mz_-dx/l*(HALF-1.25)
    if any(math.dist((px,pz),q)<16 for q in parked):continue
    parked.append((px,pz))
    if abs(dz)>abs(dx):rows.append('parked_sedan %s %.2f %.2f %d -1.064985 -0.007559985 -2.3995 1.064985 1.445645 2.374635'%(PAINTS[len(parked)%4],px,pz,180 if dz>0 else 0))
    else:rows.append('parked_sedan %s %.2f %.2f 90 -2.39 -0.008 -1.065 2.39 1.446 1.065'%(PAINTS[len(parked)%4],px,pz))
def north(x):
    z=97.
    while z<162 and all(inside(YARD,q,z+1.) for q in (x+.01,x+2,x+3.99)):z+=1.
    return z
x=86.
while x<182:
    if north(x)>98:rows.append('walk %g 97 %g %g'%(x,min(x+4,182),north(x)))
    x+=4.
rows+=['district 84 62 186 186 North Docks','walk 115.5 61 124 73','walk 108 70 119.5 99','flat 84 66 184 162 %g'%Y]
rows=['mesh port.rwg',*rows,*lamps]
save(root/'port.rwg',load(root/'seafront.rwg')[0],out)
(root/'port.txt').write_text('\n'.join(rows)+'\n')
print('containers',count,'stalls',stalls,'walk loops',loops,'parked',len(parked),'lamps',len(lamps),'triangles',sum(map(len,out.values()))//3)

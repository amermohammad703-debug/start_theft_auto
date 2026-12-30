# The cargo port on the north east corner (his purple circle, Dec 29): quays, three cargo ships, cranes,
# containers, warehouses, small boats. Exec'd by bake_land.py just before the island is saved. Cargo ships only.
def _clear_zone():
    for t,v in out.items():
        out[t]=[p for i in range(0,len(v),3) if not port_zone(sum(q[0] for q in v[i:i+3])/3,sum(q[2] for q in v[i:i+3])/3) for p in v[i:i+3]]
def _tidy(lines):
    "old records under the new port go; walks that now end in the sea are pulled back to the land"
    o=[]
    for l in lines:
        s=l.split()
        if s and s[0]=='block' and port_zone((float(s[1])+float(s[4]))/2,(float(s[3])+float(s[6]))/2):continue
        if s and s[0] in('walk','drive') and float(s[2])>=299:
            x0,x1=max(float(s[1]),5.),float(s[3])
            if x0>=x1:continue
            l='%s %g %s %g %s'%(s[0],x0,s[2],x1,s[4])
        o.append(l)
    return o
_clear_zone();head=_tidy(head);rows[:]=_tidy(rows)
def bx(x0,y0,z0,x1,y1,z1,c):box(x0,y0,z0,x1,y1,z1,c,4.)
def solid_(x0,y0,z0,x1,y1,z1,c):bx(x0,y0,z0,x1,y1,z1,c);block(x0,y0,z0,x1,y1,z1)
def ground(x0,z0,x1,z1,drive=True):
    rows.append('walk %g %g %g %g'%(x0,z0,x1,z1))
    if drive:rows.append('drive %g %g %g %g'%(x0,z0,x1,z1))
CON=(.66,.65,.60);EDGE=(.90,.74,.18);DARK=(.20,.22,.25);RED=(.78,.22,.14);WHITE=(.90,.90,.87);HULL=(.16,.18,.24);ORANGE=(.82,.42,.12);WOOD=(.48,.36,.24)
def slab(x0,z0,x1,z1,y=.06,c=CON):
    n=max(1,int((x1-x0)/8));m=max(1,int((z1-z0)/8))
    for i in range(n):
        for j in range(m):
            a,b=x0+(x1-x0)*i/n,z0+(z1-z0)*j/m
            flat(a,b,x0+(x1-x0)*(i+1)/n,z0+(z1-z0)*(j+1)/m,y,tuple(v*rng.uniform(.95,1.05) for v in c))
def quay(x0,z0,x1,z1):
    slab(x0,z0,x1,z1);bx(x0,-1.2,z0,x1,.04,z1,(.44,.42,.38))
# the loading apron wraps the corner
quay(-134,135,-88,272);quay(-134,272,0,300)
# a long loading pier east, a ferry pier north, a small-boat jetty
quay(-190,176,-134,190);quay(-190,128,-134,138);quay(-66,300,-54,358)
bx(-168,-.4,143,-134,.1,146,WOOD);bx(-156,-.4,146,-154,.1,160,WOOD)
for z in range(140,296,9):solid_(-133.6,0,z,-133,.8,z+.7,DARK)
ground(-134,135,-88,272);ground(-134,272,0,300);ground(-190,176,-134,190);ground(-190,128,-134,138);ground(-66,300,-54,358)
ground(-168,143,-134,146,False);ground(-156,146,-154,160,False)
slab(-134.2,135,-133.4,300,.09,EDGE)
def hullpts(cx,cz,L,B,axis):
    pts=[(-L/2,-B/2),(L*.30,-B/2),(L/2,0),(L*.30,B/2),(-L/2,B/2)]
    return [(cx+a,cz+b) if axis=='x' else (cx+b,cz+a) for a,b in pts]
def prism_(pts,y0,y1,col,deck=None):
    n=len(pts);cx=sum(p[0] for p in pts)/n;cz=sum(p[1] for p in pts)/n
    for i in range(n):
        a,b=pts[i],pts[(i+1)%n];mx,mz=(a[0]+b[0])/2-cx,(a[1]+b[1])/2-cz;l=math.hypot(mx,mz) or 1
        quad((a[0],y0,a[1]),(b[0],y0,b[1]),(b[0],y1,b[1]),(a[0],y1,a[1]),col,(mx/l,0,mz/l),4.)
        tri((cx,y1,cz),(a[0],y1,a[1]),(b[0],y1,b[1]),deck or col,(0,1,0),4.)
BOX=[(.74,.24,.18),(.18,.42,.66),(.86,.62,.16),(.24,.52,.34),(.82,.82,.80),(.52,.30,.20)]
def containers(x,z,nx,nz,base,along='x'):
    for i in range(nx):
        for j in range(nz):
            for k in range(rng.randint(1,3)):
                a,b=(x+i*6.4,z+j*2.8) if along=='x' else (x+i*2.8,z+j*6.4)
                w,d=(6,2.4) if along=='x' else (2.4,6)
                (solid_ if k==0 else bx)(a,base+k*2.6,b,a+w,base+k*2.6+2.45,b+d,rng.choice(BOX))
# cargo ships only (his word): one under the cranes, one where the liner was, one at the second berth of the east side
def cargo(cx,cz,L,B,axis,hull,stern=-1):
    def P(u0,u1,v0,v1,y0,y1,c):
        if axis=='x':bx(cx+min(u0*-stern,u1*-stern),y0,cz+v0,cx+max(u0*-stern,u1*-stern),y1,cz+v1,c)
        else:bx(cx+v0,y0,cz+min(u0*-stern,u1*-stern),cx+v1,y1,cz+max(u0*-stern,u1*-stern),c)
    pts=hullpts(0,0,L,B,'x');deck=(.45,.20,.16)
    def place(q,k=1.):return [(cx-stern*u*k,cz+v*k) if axis=='x' else (cx+v*k,cz-stern*u*k) for u,v in q]
    prism_(place(pts),-1.2,3.,hull,deck);prism_(place(pts,1.015),-1.2,.3,RED)
    for i in range(int((L*.68)//6.4)):
        u=-L*.24+i*6.4
        for j in range(4):
            for k in range(rng.randint(1,3)):
                v=-5.5+j*2.8;P(u,u+6,v,v+2.4,3+k*2.6,3+k*2.6+2.45,rng.choice(BOX))
    a_,b_=(L*.46,B/2) if axis=='x' else (B/2,L*.46);block(cx-a_,-1.2,cz-b_,cx+a_,3.,cz+b_)
    P(-L*.47,-L*.30,-5,5,3,11,WHITE);P(-L*.455,-L*.32,-4,4,11,13.5,WHITE);P(-L*.42,-L*.38,-1.4,1.4,13.5,17,RED)
    for y in (5,8):P(-L*.471,-L*.299,-5.1,5.1,y,y+.9,DARK)
cargo(-170,201,58,15,'x',HULL)
cargo(-42,336,62,14,'z',(.20,.34,.30))
cargo(-170,120,52,13,'x',(.34,.14,.12))
# small boats
for x,z,c in ((-162,152,WHITE),(-148,154,ORANGE),(-166,140,(.2,.45,.6)),(-145,140,WHITE)):
    prism_(hullpts(x,z,9,3.2,'x'),-.9,.5,c,WOOD);bx(x-2,.5,z-.8,x+.5,1.7,z+.8,WHITE)
# cranes over the cargo berth
def crane(x,z):
    for dx in (-4,4):
        for dz in (-3.4,3.4):solid_(x+dx-.45,0,z+dz-.45,x+dx+.45,18,z+dz+.45,RED)
    bx(x-4.6,17,z-4,x+4.6,18.4,z+4,RED);bx(x-1.4,18.4,z-7,x+1.4,20,z+24,ORANGE)
    bx(x-2,20,z-5,x+2,23,z-1,WHITE);bx(x-.08,10,z+15,x+.08,18.4,z+15.2,DARK);bx(x-3,7.6,z+14,x+3,10,z+16.4,BOX[1])
for x in (-182,-160):crane(x,184)
# 4: container yard and 5: warehouses
containers(-126,206,6,9,.06)
containers(-84,276,8,4,.06)
for x,z,w,d in ((-114,140,22,16),(-114,162,22,16),(-30,276,22,18)):
    solid_(x,0,z,x+w,7,z+d,(.62,.66,.70));bx(x-.4,7,z-.4,x+w+.4,8,z+d+.4,(.55,.26,.18))
    for u in range(2,w-3,6):bx(x+u,0,z-.1,x+u+3.6,4.2,z+d+.1,(.30,.33,.36))
# road from the highway onto the apron
def strip(a,b,half,y,col):
    l=math.dist(a,b);nx,nz=-(b[1]-a[1])/l*half,(b[0]-a[0])/l*half
    face4((a[0]+nx,y,a[1]+nz),(b[0]+nx,y,b[1]+nz),(b[0]-nx,y,b[1]-nz),(a[0]-nx,y,a[1]-nz),col)
strip(*ROAD,6,.09,(.25,.25,.27));strip(*ROAD,.1,.11,EDGE)
for i in range(12):
    a,b=[(ROAD[0][0]+(ROAD[1][0]-ROAD[0][0])*t,ROAD[0][1]+(ROAD[1][1]-ROAD[0][1])*t) for t in (i/12,(i+1)/12)]
    ground(min(a[0],b[0])-5,min(a[1],b[1])-5,max(a[0],b[0])+5,max(a[1],b[1])+5)

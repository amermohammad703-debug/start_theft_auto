# Hills, side streets, houses and the four downtown towers. Exec'd by bake_cut.py just before it saves, so it
# shares its helpers, the island mesh being built (out, rows) and the streets already laid.
def IM(px,py):return (400-px/1.7,450-py/1.7)      # the plan picture's pixels to world metres
ringW=[tuple(p) for p in G['ring']];two=[[tuple(p) for p in r] for r in G['roads']]+MED;coastW=[tuple(p) for p in G['coast']]
def segd(x,z,p,lim=40.):
    best=lim
    for a,b in zip(p,p[1:]):
        if abs(a[0]-x)>lim+8 or abs(a[1]-z)>lim+8:continue
        dx,dz=b[0]-a[0],b[1]-a[1];L=dx*dx+dz*dz or 1
        t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/L));best=min(best,math.hypot(x-a[0]-dx*t,z-a[1]-dz*t))
    return best
def dring(x,z):return segd(x,z,ringW)
def dtwo(x,z):return min(segd(x,z,r) for r in two)
def dcoast(x,z):return segd(x,z,coastW)
def land_(x,z):
    return sum(1 for a,b in zip(coastW,coastW[1:]) if (a[1]>z)!=(b[1]>z) and x<a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]))%2==1
# The quick distance above skips a long segment whose first point is far away, which let a hill climb onto the
# highway. The hills are levelled by the exact distance.
def dexact(x,z,lines):
    best=1e9
    for p in lines:
        for a,b in zip(p,p[1:]):
            dx,dz=b[0]-a[0],b[1]-a[1];t=max(0.,min(1.,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz or 1)))
            best=min(best,math.hypot(x-a[0]-dx*t,z-a[1]-dz*t))
    return best
# ---- hills: one height grid each, flattened wherever a big road or the shore comes near
CELL=4.;FIELDS=[]
def ramp01(v):v=max(0.,min(1.,v));return v*v*(3-2*v)
for (px,py,rx,ry,top) in ((285,215,95,130,9.),(690,1330,95,160,10.),(225,665,70,100,5.5)):
    cx,cz=IM(px,py);rx/=1.7;ry/=1.7
    x0=math.floor((cx-rx)/CELL)*CELL;z0=math.floor((cz-ry)/CELL)*CELL;nx=int(2*rx/CELL)+3;nz=int(2*ry/CELL)+3
    v=[]
    for j in range(nz):
        for i in range(nx):
            x=x0+i*CELL;z=z0+j*CELL;d=math.hypot((x-cx)/rx,(z-cz)/ry)
            h=top*ramp01((1-d)/.8)*ramp01((dexact(x,z,[ringW])-15)/22)*ramp01((dexact(x,z,two)-9)/18)*ramp01((dcoast(x,z)-5)/12)
            if in_city(x,z,m=4) or not land_(x,z) or i in(0,nx-1) or j in(0,nz-1):h=0.
            v.append(round(h,2))
    FIELDS.append((x0,z0,nx,nz,v))
def rise(x,z):
    for x0,z0,nx,nz,v in FIELDS:
        u=(x-x0)/CELL;w=(z-z0)/CELL
        if 0<=u<nx-1 and 0<=w<nz-1:
            i=int(u);j=int(w);u-=i;w-=j;k=j*nx+i
            h=(v[k]*(1-u)+v[k+1]*u)*(1-w)+(v[k+nx]*(1-u)+v[k+nx+1]*u)*w
            if h>.02:return h
    return 0.
# ---- side streets. Every one starts and ends on another road; none crosses the highway.
STREETS=[('north hill',[(322,200),(262,150),(218,230),(248,318),(335,335)]),
 ('north east side',[(321,150),(392,185),(425,265),(400,340),(357,373)]),
 ('west upper',[(209,558),(228,478),(295,452),(338,488),(352,520)]),
 ('west hill',[(279,579),(232,628),(215,690),(255,745),(310,775),(362,790)]),
 ('north west coast',[(100,540),(92,450),(150,352),(245,335),(340,329)]),
 ('south west crescent',[(563,1250),(515,1295),(475,1375),(425,1438),(455,1462),(520,1455),(590,1462)]),
 ('south east loop',[(733,1158),(752,1230),(742,1330),(752,1425),(712,1468),(650,1478),(593,1475)]),
 ('south hill climb',[(577,1341),(632,1300),(690,1288),(700,1345),(650,1385),(678,1428),(752,1425)]),
 ('east coast',[(855,1525),(915,1430),(890,1340),(852,1240),(850,1140),(888,1065),(951,1012)]),
 ('south coast',[(292,1574),(355,1635),(470,1663),(640,1668),(780,1642),(850,1605),(897,1583)])]
def smooth(p,n=16):
    q=[p[0]]+p+[p[-1]];o=[]
    for a,b,c,d in zip(q,q[1:],q[2:],q[3:]):
        for i in range(n):
            t=i/n
            o.append(tuple(.5*(2*b[k]+(c[k]-a[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(3*b[k]-a[k]-3*c[k]+d[k])*t**3) for k in (0,1)))
    o.append(p[-1]);return o
def nearest(q,p):
    best=(1e9,q)
    for a,b in zip(p,p[1:]):
        dx,dz=b[0]-a[0],b[1]-a[1];L=dx*dx+dz*dz or 1
        t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dz)/L));c=(a[0]+dx*t,a[1]+dz*t);d=math.dist(c,q)
        if d<best[0]:best=(d,c)
    return best
def relax(p):
    "ease a street off the highway and back onto land, ends held"
    p=list(p)
    for _ in range(40):
        for i in range(1,len(p)-1):
            x,z=p[i]
            d,c=nearest((x,z),ringW)
            if d<17:x+=(x-c[0])/(d or 1)*(17-d)*.5;z+=(z-c[1])/(d or 1)*(17-d)*.5
            d,c=nearest((x,z),coastW)
            if not land_(x,z):x,z=c[0]+(c[0]-x)/(d or 1)*3,c[1]+(c[1]-z)/(d or 1)*3
            elif d<7:x+=(x-c[0])/(d or 1)*(7-d)*.5;z+=(z-c[1])/(d or 1)*(7-d)*.5
            p[i]=(x,z)
        p=[p[0]]+[((a[0]+2*b[0]+c[0])/4,(a[1]+2*b[1]+c[1])/4) for a,b,c in zip(p,p[1:],p[2:])]+[p[-1]]
    return resample(p,2.5)
paths=[];cityd=[d for d in drives if in_city((d[0]+d[2])/2,(d[1]+d[3])/2,m=2)]
def snap(q):
    best=(1e9,q)
    for r in two+paths:
        for a,b in zip(r,r[1:]):
            dx,dz=b[0]-a[0],b[1]-a[1];L=dx*dx+dz*dz or 1
            t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dz)/L));p=(a[0]+dx*t,a[1]+dz*t);d=math.dist(p,q)
            if d<best[0]:best=(d,p)
    for x0,z0,x1,z1 in cityd:
        p=(max(x0+1,min(x1-1,q[0])),max(z0+1,min(z1-1,q[1])));d=math.dist(p,q)
        if d<best[0]:best=(d,p)
    return best
for name,pts in STREETS:
    p=[IM(*q) for q in pts]
    for end in (0,-1):
        d,at_=snap(p[end])
        print('  %-18s end %d joins at %.0f m'%(name,end,d))
        if d<70:p[end]=at_
    p=relax(resample(smooth(p),2.5))
    if name=='north west coast':
        # his call (Dec 30): no wide connector here, the small street turns and meets the highway itself, square
        k=next(i for i,q in enumerate(p) if q[1]>156.)
        b=((326.7,137.),(338.5,137.),(344.3,143.5),p[k])
        curve=[tuple(sum(w*q[c] for w,q in zip(((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3),b)) for c in (0,1)) for t in (i/24 for i in range(24))]
        p=resample([(326.7,137.)]+curve[1:]+p[k:],2.5)
    bad=sum(1 for q in p[3:-3] if dring(*q)<15);off=sum(1 for q in p if not land_(*q))
    if bad or off:print('  WARNING',name,'near highway',bad,'off land',off)
    paths.append(p)
# ---- grade the hills under the side streets: level across, and never steeper than 10% along, so a car
# stays on the ground it is drawn over.
want={}
for p in paths:
    h=[rise(x,z) for x,z in p]
    for order in (range(1,len(p)),range(len(p)-2,-1,-1)):
        for i in order:
            j=i-1 if order.step==1 else i+1;h[i]=min(h[i],h[j]+.10*math.dist(p[i],p[j]))
    for _ in range(12):h=[h[0]]+[(h[i-1]+2*h[i]+h[i+1])/4 for i in range(1,len(h)-1)]+[h[-1]]
    for x0,z0,nx,nz,v in FIELDS:
        near={}
        for (px,pz),hh in zip(p,h):
            i0=int((px-x0)/CELL);j0=int((pz-z0)/CELL)
            for j in range(max(1,j0-5),min(nz-1,j0+6)):
                for i in range(max(1,i0-5),min(nx-1,i0+6)):
                    d=math.hypot(x0+i*CELL-px,z0+j*CELL-pz)
                    if d<18 and d<near.get(j*nx+i,(99,0))[0]:near[j*nx+i]=(d,hh)
        for k,(d,hh) in near.items():want.setdefault((id(v),k),[]).append((d,hh))
for x0,z0,nx,nz,v in FIELDS:
    for k in range(len(v)):
        c=want.get((id(v),k))
        if not c:continue
        weight=[1./(d+.5)**4 for d,_ in c];target=sum(w*h for w,(_,h) in zip(weight,c))/sum(weight)
        blend=ramp01((18-min(d for d,_ in c))/7)
        v[k]=round(v[k]+(target-v[k])*blend,2)
# A side street running close beside a big road must not carry its height sideways onto it.
for x0,z0,nx,nz,v in FIELDS:
    for k in range(len(v)):
        if v[k] and (dexact(x0+(k%nx)*CELL,z0+(k//nx)*CELL,[ringW])<16. or dexact(x0+(k%nx)*CELL,z0+(k//nx)*CELL,two)<11.):v[k]=0.
def drape(p,o0,o1,lift,col,kind=2.,tex=0,dash=False):
    def off(i,o):
        a,b=p[max(0,i-1)],p[min(len(p)-1,i+1)];l=math.dist(a,b) or 1
        x,z=p[i][0]-(b[1]-a[1])/l*o,p[i][1]+(b[0]-a[0])/l*o
        return (x,max(.012,rise(x,z)+.012)+lift,z)
    for i in range(len(p)-1):
        if dash and i%2:continue
        face4(off(i,o0),off(i,o1),off(i+1,o1),off(i+1,o0),col,kind,tex)
for p in paths:
    # In narrow strips that do not overlap, each following the ground under it.
    for o0,o1 in ((-4.4,-3.),(3.,4.4)):drape(p,o0,o1,.012,PAVE)
    for o0,o1 in ((-3.,-1.5),(-1.5,0.),(0.,1.5),(1.5,3.)):drape(p,o0,o1,.016,ASPHALT,1.,1)
    drape(p,-.07,.07,.032,WHITE,dash=True)
    drivable=set()
    for a,b in zip(p,p[1:]):
        rows.append('drive %.2f %.2f %.2f %.2f'%(min(a[0],b[0])-2.6,min(a[1],b[1])-2.6,max(a[0],b[0])+2.6,max(a[1],b[1])+2.6))
        rows.append('walk %.2f %.2f %.2f %.2f'%(min(a[0],b[0])-2.6,min(a[1],b[1])-2.6,max(a[0],b[0])+2.6,max(a[1],b[1])+2.6))
for x0,z0,nx,nz,v in FIELDS:
    for j in range(nz-1):
        for i in range(nx-1):
            q=[(x0+(i+a)*CELL,v[(j+b)*nx+i+a],z0+(j+b)*CELL) for a,b in ((0,0),(0,1),(1,1),(1,0))]
            if max(p[1] for p in q)<.03:continue
            # sunk under the streets so grass never shows through them
            q=[(p[0],p[1]-(.22 if p[1]>.02 and min(segd(p[0],p[2],r,12.) for r in paths)<8 else .02),p[2]) for p in q]
            face4(*q,tint((.36,.42,.22) if sum(p[1] for p in q)/4>2.5 else (.43,.39,.29)))
# ---- houses and trees
def dstreet(x,z):return min(segd(x,z,p,30.) for p in paths)
grid={}
def occupy(x,z,r):grid.setdefault((int(x//16),int(z//16)),[]).append((x,z,r))
def taken(x,z,r):
    i,j=int(x//16),int(z//16)
    return any(math.hypot(x-a,z-b)<r+c+.6 for u in (-1,0,1) for v in (-1,0,1) for a,b,c in grid.get((i+u,j+v),()))
for x,z,r in placed:occupy(x,z,r)
ROAD=((-66.,228.),(-104.,252.))      # off the highway onto the port apron
def port_zone(x,z,m=0.):return (x<-88+m and 130-m<z<320+m) or (x<5+m and z>268-m)
def site(x,z,r):
    if port_zone(x,z,r+4) or segd(x,z,ROAD)<8+r:return False
    if not land_(x,z) or in_city(x,z,m=r+1) or taken(x,z,r):return False
    if dring(x,z)<W+r+1 or dtwo(x,z)<6.8+r or dstreet(x,z)<4.2+r or dcoast(x,z)<r+3:return False
    i=int(x//1);k=G['kind']
    for n,(a,b) in enumerate(zip(coastW,coastW[1:])):
        if k[n%len(k)]=='sand' and abs(a[0]-x)<24 and abs(a[1]-z)<24 and math.dist(a,(x,z))<19+r:return False
    return True
def home(x,z,fx,fz,w,d):
    global houses
    r=math.hypot(w,d)/2*.86
    if not site(x,z,r):return
    base=rise(x,z);corner=[rise(x+a,z+b) for a in (-r,r) for b in (-r,r)]
    base=max([base]+corner);low=min([rise(x,z)]+corner)
    tx,tz=-fz,fx;h=rng.choice((3.1,3.3,5.9,6.2,8.6));col=tint(rng.choice(PAINT))
    def P(u,v,y):return (x+tx*u+fx*v,base+y,z+tz*u+fz*v)
    c=[(-w/2,d/2),(w/2,d/2),(w/2,-d/2),(-w/2,-d/2)]
    if dring(x,z)<33.:occupy(x,z,r);return  # none along the big highway
    for (u0,v0),(u1,v1) in zip(c,c[1:]+c[:1]):
        a,b=P(u0,v0,low-base-.4),P(u1,v1,low-base-.4);e,f=P(u1,v1,h),P(u0,v0,h)
        mu,mv=(u0+u1)/2,(v0+v1)/2;l=math.hypot(mu,mv) or 1;n=((tx*mu+fx*mv)/l,0,(tz*mu+fz*mv)/l)
        quad(a,b,e,f,tint(col),n,4.)
    quad(P(-w/2,d/2,h),P(w/2,d/2,h),P(w/2,-d/2,h),P(-w/2,-d/2,h),(.42,.34,.29),(0,1,0),4.)
    front=(fx,0,fz)
    for y in range(int(h//2.8)):
        for u in (-w*.27,w*.27):
            quad(P(u-.55,d/2+.05,y*2.8+1.1),P(u+.55,d/2+.05,y*2.8+1.1),P(u+.55,d/2+.05,y*2.8+2.3),P(u-.55,d/2+.05,y*2.8+2.3),(.16,.22,.27),front,4.)
    quad(P(-.55,d/2+.07,0),P(.55,d/2+.07,0),P(.55,d/2+.07,2.1),P(-.55,d/2+.07,2.1),(.33,.22,.15),front,4.)
    k=min(w,d)/2*.92
    trim=tint(tuple(v*.62 for v in col))
    def band(y0,y1,out_,colr):
        cc=[(-w/2-out_,d/2+out_),(w/2+out_,d/2+out_),(w/2+out_,-d/2-out_),(-w/2-out_,-d/2-out_)]
        for (u0,v0),(u1,v1) in zip(cc,cc[1:]+cc[:1]):
            mu,mv=(u0+u1)/2,(v0+v1)/2;l=math.hypot(mu,mv) or 1
            quad(P(u0,v0,y0),P(u1,v1,y0),P(u1,v1,y1),P(u0,v0,y1),colr,((tx*mu+fx*mv)/l,0,(tz*mu+fz*mv)/l),4.)
    band(h-.25,h+.45,.14,trim);band(low-base-.4,.5,.06,trim)
    for y in range(int(h//2.8)):
        band(y*2.8+2.75,y*2.8+2.92,.05,trim)
        for sx in (-1,1):
            quad(P(sx*(w/2+.04),-.6,y*2.8+1.1),P(sx*(w/2+.04),.6,y*2.8+1.1),P(sx*(w/2+.04),.6,y*2.8+2.3),P(sx*(w/2+.04),-.6,y*2.8+2.3),(.16,.22,.27),(tx*sx,0,tz*sx),4.)
    quad(P(-1.1,d/2+.55,2.45),P(1.1,d/2+.55,2.45),P(1.1,d/2+.03,2.75),P(-1.1,d/2+.03,2.75),tint(rng.choice(((.70,.24,.18),(.20,.45,.42),(.84,.66,.25)))),(0,1,0),4.)
    block(x-k,low,z-k,x+k,base+h,z+k)
    s=min(w,d)*.35;OCC.append((x-s,low-.4,z-s,x+s,base+h,z+s))
    occupy(x,z,r);houses+=1
for off in (8.4,17.5):
    for p in paths:
        q=resample(p,8.4)
        for a,b in zip(q,q[1:]):
            nx,nz=normal2(a,b)
            for side in (-1,1):
                home((a[0]+b[0])/2+nx*side*off,(a[1]+b[1])/2+nz*side*off,-nx*side,-nz*side,rng.uniform(5.8,7.2),rng.uniform(5,6.2))
trees=0
sys.path.insert(0,str(here));import trees as treegen
for _ in range(9000):
    if trees>=420:break
    x=rng.uniform(-170,360);z=rng.uniform(-570,420)
    if site(x,z,1.6):
        y=rise(x,z);t=tint((.24,.41,.19))
        tint((.28,.46,.22));sapling=random.Random(int(x*97+z*89));tree_places.append((x,y,z,treegen.pick(sapling),sapling.uniform(0,6.283)))
        block(x-.2,y,z-.2,x+.2,y+1.6,z+.2);occupy(x,z,1.6);trees+=1
(A/'street_paths.json').write_text(json.dumps(paths))
parks=0
for p in paths:
    if parks>=10:break
    for i in range(14,len(p)-14,7):
        a,b=p[i-3],p[i+3];dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz) or 1
        axis=0 if abs(dx)/l<.09 else 90 if abs(dz)/l<.09 else None
        if axis is None:continue
        x=p[i][0]-dz/l*2.7;z=p[i][1]+dx/l*2.7
        face=(0 if dz>0 else 180) if axis==0 else (90 if dx>0 else 270)
        if rise(x,z) or dtwo(x,z)<14 or dring(x,z)<22 or in_city(x,z,m=6):continue
        hx,hz=(1.065,2.4) if axis==0 else (2.4,1.065)
        text['south.txt'].insert(1,'parked_sedan %s %.2f %.2f %d %g -0.008 %g %g 1.446 %g'%(('slate','sage','ochre','original')[parks%4],x,z,face,-hx,-hz,hx,hz))
        text['south.txt'].insert(2,'drive %.2f %.2f %.2f %.2f'%(x-hx-.3,z-hz-.3,x+hx+.3,z+hz+.3))  # lay-by, so the parked car is clear of the lane
        parks+=1;break
print('parked on new streets',parks)
hrows=['hfield %g %g %g %d %d %s'%(x0,z0,CELL,nx,nz,' '.join('%g'%a for a in v)) for x0,z0,nx,nz,v in FIELDS]
# ---- the four towers, each its own mesh so it can also be shown far away
def prism(cx,cz,y0,y1,r0,r1,n,col,rot=0.,kind=4.):
    a=[(cx+r0*math.cos(rot+i*math.tau/n),y0,cz+r0*math.sin(rot+i*math.tau/n)) for i in range(n)]
    b=[(cx+r1*math.cos(rot+i*math.tau/n),y1,cz+r1*math.sin(rot+i*math.tau/n)) for i in range(n)]
    for i in range(n):
        j=(i+1)%n;m_=rot+(i+.5)*math.tau/n
        quad(a[i],a[j],b[j],b[i],col,(math.cos(m_),0,math.sin(m_)),kind)
        tri((cx,y1,cz),b[i],b[j],col,(0,1,0),kind)
GLASS=(.30,.50,.62);FRAME=(.80,.82,.84);SAND_=(.80,.70,.54);DARK=(.20,.26,.33);RED=(.75,.25,.18)
def glass(x,z):
    w,d,h=8,6,62
    box(x-w,0,z-d,x+w,h,z+d,GLASS,4.)
    for y in range(3,h,3):box(x-w-.08,y,z-d-.08,x+w+.08,y+.3,z+d+.08,FRAME,4.)
    box(x-w+2,h,z-d+2,x+w-2,h+4,z+d-2,DARK,4.);block(x-w,0,z-d,x+w,h,z+d);OCC.append((x-w+.1,0,z-d+.1,x+w-.1,h,z+d-.1))
def deco(x,z):
    y=0
    for half,h in ((8,24),(6,18),(4,14),(3,9)):
        box(x-half,y,z-half,x+half,y+h,z+half,SAND_,4.)
        for u in range(-half+1,half,2):
            box(x+u-.35,y+1,z-half-.07,x+u+.35,y+h-1,z+half+.07,DARK,4.);box(x-half-.07,y+1,z+u-.35,x+half+.07,y+h-1,z+u+.35,DARK,4.)
        box(x-half-.25,y+h-.5,z-half-.25,x+half+.25,y+h,z+half+.25,FRAME,4.);y+=h
    prism(x,z,y,y+14,1.6,.1,4,FRAME,math.pi/4);block(x-8,0,z-8,x+8,y,z+8);OCC.append((x-7.8,0,z-7.8,x+7.8,23.8,z+7.8))
def twist(x,z):
    for i in range(24):
        r=7.2-i*.13;prism(x,z,i*3,i*3+2.5,r,r,8,(.24,.55,.55),i*.085);prism(x,z,i*3+2.5,i*3+3,r+.25,r+.25,8,FRAME,i*.085)
    prism(x,z,72,78,4.,.5,8,DARK);block(x-5.6,0,z-5.6,x+5.6,72,z+5.6)
def needle(x,z):
    white=(.86,.85,.80)
    prism(x,z,0,64,3.2,1.5,10,white);prism(x,z,64,68,2.,7.,12,white);prism(x,z,68,71,7.,7.,12,GLASS)
    prism(x,z,71,73.5,7.3,3.,12,FRAME);prism(x,z,73.5,84,1.,.7,8,RED);prism(x,z,84,96,.45,.15,6,FRAME);block(x-2.4,0,z-2.4,x+2.4,64,z+2.4)
exec((here/'bake_harbor.py').read_text())
main_out=out;tower_rows=[]
for name,fn,(x,z,half) in zip(('a','b','c','d'),(glass,deco,twist,needle),PLOTS):
    out={};fn(x,z)
    flat(x-half,z-half,x+half,z+half,.02,(.66,.64,.58))
    save(root/('tower_%s.rwg'%name),magic,out);tower_rows.append('mesh tower_%s.rwg'%name)
out=main_out
print('streets',len(paths),'metres %.0f'%sum(math.dist(a,b) for p in paths for a,b in zip(p,p[1:])),'houses total',houses,'trees',trees,'hill peaks',[max(f[4]) for f in FIELDS])

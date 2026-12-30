# Dresses the empty back lots: gardens, shops, hangouts of young men (adults only) and fire barrels.
# Writes world/backlots.rwg, appends its mesh and collision lines to seafront.txt, and lists the fires in backlots.fire.
import numpy as np,struct,sys,random,math
from PIL import Image
A=sys.argv[1] if len(sys.argv)>1 else '/tmp/salt-android/assets-next'
z=np.load('/tmp/bl/empty.npz');empty=z['empty'].copy();x0,z0,c=z['org'];nz,nx=empty.shape
random.seed(7)
def cells(a,b,d,e):return slice(max(0,int((b-z0)/c)),int((e-z0)/c)+1),slice(max(0,int((a-x0)/c)),int((d-x0)/c)+1)
def fits(x,zz,hx,hz,pad=0.):
    s=cells(x-hx-pad,zz-hz-pad,x+hx+pad,zz+hz+pad);return empty[s].size>0 and empty[s].mean()>.999
def take(x,zz,hx,hz,pad=0.):empty[cells(x-hx-pad,zz-hz-pad,x+hx+pad,zz+hz+pad)]=False
def near(x,zz,hx,hz,pad=0.,reach=8.):
    """the closest spot to (x,z) where this footprint fits"""
    best=None
    for r in np.arange(0,reach,.6):
        for a in np.arange(0,6.28,max(.25,1.2/(r+1))):
            p=(x+r*math.cos(a),zz+r*math.sin(a))
            if fits(p[0],p[1],hx,hz,pad):return p
    return None
batches={};blocks=[];fires=[];counts={}
def emit(tex,v):batches.setdefault(tex,[]).append(np.asarray(v,np.float32).reshape(-1,12))
def block(a,b,d,e,h,y=.09):blocks.append(f'block {a:.3f} {y:.3f} {b:.3f} {d:.3f} {y+h:.3f} {e:.3f}')
def tri(a,b,cc,col,kind,tex=0):
    a,b,cc=map(np.array,(a,b,cc));n=np.cross(b-a,cc-a);n=n/(np.linalg.norm(n)+1e-9)
    emit(tex,[[*p,0,0,*col,*n,kind] for p in (a,b,cc)])
def quad(a,b,cc,d,col,kind):tri(a,b,cc,col,kind);tri(a,cc,d,col,kind)
def boxm(x,y,zz,sx,sy,sz,col,kind=2,turn=0.):
    ca,sa=math.cos(turn),math.sin(turn)
    def P(i,j,k):
        lx,lz=i*sx/2,k*sz/2;return (x+lx*ca+lz*sa,y+(sy if j else 0),zz-lx*sa+lz*ca)
    quad(P(-1,0,1),P(1,0,1),P(1,1,1),P(-1,1,1),col,kind);quad(P(1,0,-1),P(-1,0,-1),P(-1,1,-1),P(1,1,-1),col,kind)
    quad(P(1,0,1),P(1,0,-1),P(1,1,-1),P(1,1,1),col,kind);quad(P(-1,0,-1),P(-1,0,1),P(-1,1,1),P(-1,1,-1),col,kind)
    quad(P(-1,1,1),P(1,1,1),P(1,1,-1),P(-1,1,-1),col,kind)
def tint(col,k):return tuple(min(1,v*k) for v in col)
def cyl(x,y,zz,r0,r1,h,col,kind,n=8,cap=True):
    for i in range(n):
        a,b=i*6.2832/n,(i+1)*6.2832/n
        p=lambda an,r,yy:(x+r*math.cos(an),yy,zz+r*math.sin(an))
        s=.85+.3*(i%2)
        quad(p(a,r0,y),p(a,r1,y+h),p(b,r1,y+h),p(b,r0,y),tint(col,s),kind)
        if cap:tri((x,y+h,zz),p(b,r1,y+h),p(a,r1,y+h),tint(col,1.1),kind)
T=(1+5**.5)/2
ICO=[np.array(v)/np.linalg.norm(v) for v in [(-1,T,0),(1,T,0),(-1,-T,0),(1,-T,0),(0,-1,T),(0,1,T),(0,-1,-T),(0,1,-T),(T,0,-1),(T,0,1),(-T,0,-1),(-T,0,1)]]
FACES=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
def blob(x,y,zz,rx,ry,col,kind=2):
    pts=[np.array((x,y,zz))+v*np.array((rx,ry,rx))*(.82+.36*random.random()) for v in ICO]
    for f in FACES:tri(pts[f[0]],pts[f[1]],pts[f[2]],tint(col,.8+.45*random.random()),kind)
LEAF=[(.19,.31,.13),(.25,.37,.14),(.16,.27,.15),(.31,.36,.12)]
def tree(x,zz):
    if not fits(x,zz,.5,.5,.5):return
    h=1.8+random.random()*.8;cyl(x,.09,zz,.17,.11,h,(.29,.20,.13),2,7,False)
    col=random.choice(LEAF);blob(x,h+.75,zz,1.25,.95,col)
    for k in range(3):a=random.random()*6.28;blob(x+.65*math.cos(a),h+.35+.3*k,zz+.65*math.sin(a),.75,.6,col)
    block(x-.2,zz-.2,x+.2,zz+.2,h);take(x,zz,.2,.2,1.0);counts['trees']=counts.get('trees',0)+1
def bush(x,zz):
    if not fits(x,zz,.45,.45,.2):return
    blob(x,.42,zz,.5,.42,random.choice(LEAF));block(x-.35,zz-.35,x+.35,zz+.35,.8);take(x,zz,.35,.35,.6)
    for k in range(5):
        fx,fz=x+random.uniform(-.8,.8),zz+random.uniform(-.8,.8)
        boxm(fx,.10,fz,.09,.16,.09,random.choice([(.75,.2,.2),(.85,.7,.15),(.8,.75,.8),(.55,.25,.6)]),2,random.random())
def bench(x,zz,turn):
    if not fits(x,zz,.95,.95,.3):return
    ca,sa=math.cos(turn),math.sin(turn);wood=(.42,.27,.15)
    at=lambda lx,lz:(x+lx*ca+lz*sa,zz-lx*sa+lz*ca)
    boxm(x,.47,zz,1.5,.07,.46,wood,2,turn);p=at(0,.25);boxm(p[0],.70,p[1],1.5,.32,.07,tint(wood,.9),2,turn)
    for lx in (-.62,.62):p=at(lx,0);boxm(p[0],.09,p[1],.08,.40,.44,(.08,.09,.09),2,turn)
    hx,hz=abs(ca)*.78+abs(sa)*.28,abs(sa)*.78+abs(ca)*.28;block(x-hx,zz-hz,x+hx,zz+hz,1.0);take(x,zz,hx,hz,.7)
def lawn(a,b,d,e):
    """grass in 1.5 m tiles wherever the ground is free, with a paved cross through it"""
    mx,mz=(a+d)/2,(b+e)/2;t=1.5
    for i in range(int((d-a)/t)):
        for j in range(int((e-b)/t)):
            x,zz=a+(i+.5)*t,b+(j+.5)*t
            if not fits(x,zz,.75,.75):continue
            path=abs(x-mx)<1.4 or abs(zz-mz)<1.4
            col=(.46,.42,.35) if path else random.choice([(.24,.34,.13),(.26,.37,.14),(.22,.31,.12)])
            y=.096 if path else .101
            quad((x-t/2,y,zz-t/2),(x-t/2,y,zz+t/2),(x+t/2,y,zz+t/2),(x+t/2,y,zz-t/2),col,1 if path else 2)
def garden(a,b,d,e):
    lawn(a,b,d,e);mx,mz=(a+d)/2,(b+e)/2
    for k in (-1,1):
        bench(mx+2.3*k,mz+4.*k,math.pi/2*k);bench(mx+5.*k,mz-2.3*k,0 if k>0 else math.pi)
    for x in np.arange(a+1.8,d-1.2,3.3):
        for zz in np.arange(b+1.8,e-1.2,3.3):
            if abs(x-mx)<2.0 or abs(zz-mz)<2.0:continue
            px,pz=x+random.uniform(-.6,.6),zz+random.uniform(-.6,.6)
            (tree if random.random()<.85 else bush)(px,pz)
    counts['gardens']=counts.get('gardens',0)+1
# ---- shops and buildings: real houses from the seafront, copied
def load(path):
    d=open(path,'rb').read();_,nb=struct.unpack_from('II',d,0);o=8;out=[]
    for _ in range(nb):
        tex,cnt=struct.unpack_from('II',d,o);o+=8;out.append((tex,np.frombuffer(d,np.float32,cnt*12,o).reshape(-1,3,12).copy()));o+=cnt*48
    return out
sea=load(A+'/world/seafront.rwg')
SRC=[(-24.45,-141.95,-17.9,-128.85),(-24.45,-115.35,-17.9,-102.25),(-24.45,-62.15,-17.9,-49.05),(-24.45,16.7,-17.9,29.8),(-15.55,-14.96,-2.45,-8.44),(-24.45,-88.75,-17.9,-75.65)]
def house(k):
    a,b,d,e=SRC[k];out=[]
    for tex,t in sea:
        p=t[:,:,:3];inside=((p[:,:,0]>=a)&(p[:,:,0]<=d)&(p[:,:,2]>=b)&(p[:,:,2]<=e)).all(1)&(p[:,:,1].max(1)>.14)
        if inside.any():out.append((tex,t[inside]))
    return out,((a+d)/2,(b+e)/2),(d-a,e-b)
def shop(k,x,zz,quarter):
    parts,(cx,cz),(w,l)=house(k)
    # footprint without the awnings, which hang over the pavement
    if w<l: core=(-.75+.0,0,w-1.5,l)   # fronts face -x
    else: core=(0,.0,w,l)
    ang=quarter*math.pi/2;ca,sa=round(math.cos(ang)),round(math.sin(ang))
    rot=lambda lx,lz:(lx*ca+lz*sa,-lx*sa+lz*ca)
    hx,hz=(w/2,l/2) if quarter%2==0 else (l/2,w/2)
    if not fits(x,zz,hx,hz,.9):
        p=near(x,zz,hx,hz,.9,10.)
        if not p:return False
        x,zz=p
    ntri=0
    for tex,t in parts:
        v=t.reshape(-1,12).copy();lx=v[:,0]-cx;lz=v[:,2]-cz;nxx=v[:,8].copy();nzz=v[:,10].copy()
        v[:,0]=x+lx*ca+lz*sa;v[:,2]=zz-lx*sa+lz*ca;v[:,8]=nxx*ca+nzz*sa;v[:,10]=-nxx*sa+nzz*ca
        emit(tex,v);ntri+=len(v)//3
    ox,oz=rot(.75 if w<l else 0,0);bw,bl=(w-1.5,l) if w<l else (w,l)
    if quarter%2:bw,bl=bl,bw
    block(x+ox-bw/2,zz+oz-bl/2,x+ox+bw/2,zz+oz+bl/2,7.2);take(x,zz,hx,hz,1.6)
    counts['buildings']=counts.get('buildings',0)+1;counts['shop_tris']=counts.get('shop_tris',0)+ntri;return True
# ---- people: walker meshes, thinned to a phone budget
RAP=[];WALLS=[]
def figure(name,x,zz,face,scale=1.,arms=0.,grade=1.,hue=(1,1,1),voxel=.062,solid=True,rap=None):
    ca,sa=math.cos(face),math.sin(face)   # the model looks down -z; face is the heading it should look
    yaw=face+math.pi;cy,sy=math.cos(yaw),math.sin(yaw)
    mine=[]
    for part,(tex,t) in enumerate(load(A+f'/{name}.rwg')):
        if part==5:continue   # brows are painted into the skin texture
        if tex==15:m_=t[:,:,:3].mean(1);t=t[~((m_[:,2]<-.055)&(m_[:,1]<1.632))]   # no hair over the face
        v=t.reshape(-1,12).copy();p=v[:,:3]
        fine=p[:,1]>p[:,1].max()*0+1.47
        key=np.where(fine[:,None],np.round(p/.0105).astype(np.int64)+10**6,np.round(p/(voxel if part!=1 else min(voxel,.042))).astype(np.int64))   # jackets keep enough detail not to tear
        # the face keeps every vertex, like the walkers: front of the head, eyes and brows
        if part==0:face_=(p[:,1]>p[:,1].max()-.235)&(p[:,2]<-.035)
        else:face_=np.full(len(p),part in(4,5))
        key=np.where(face_[:,None],np.round(p/.0006).astype(np.int64)+2*10**6,key);_,inv=np.unique(key,axis=0,return_inverse=True);inv=inv.ravel()
        cnt=np.bincount(inv)
        for k in range(3):p[:,k]=(np.bincount(inv,weights=p[:,k])/cnt)[inv]
        f=inv.reshape(-1,3);ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])
        v=v.reshape(-1,3,12)[ok].reshape(-1,12)
        if not len(v):continue
        if arms and part not in (1,2):
            w=np.clip((np.abs(v[:,0])-.15)/.06,0,1)*(v[:,1]<1.45)*(v[:,1]>.6);an=arms*w;dy=v[:,1]-1.40;lz=v[:,2].copy()
            v[:,1]=1.40+dy*np.cos(an)-lz*np.sin(an);v[:,2]=lz*np.cos(an)+dy*np.sin(an)
        v[:,5:8]*=grade
        if part==1:v[v[:,1]>.98,5:8]*=np.array(hue,np.float32)   # only the top changes colour, never skin
        if rap is not None:mine.append((tex,part,v.astype(np.float32)));continue
        v[:,:3]*=scale
        lx,lz=v[:,0].copy(),v[:,2].copy();nxx,nzz=v[:,8].copy(),v[:,10].copy()
        v[:,0]=x+lx*cy+lz*sy;v[:,2]=zz-lx*sy+lz*cy;v[:,1]+=.09;v[:,8]=nxx*cy+nzz*sy;v[:,10]=-nxx*sy+nzz*cy
        emit(tex,v);counts['people_tris']=counts.get('people_tris',0)+len(v)//3
    if rap is not None:RAP.append(((x,zz,yaw,scale,rap[0],rap[1]),mine))
    if solid:block(x-.2,zz-.2,x+.2,zz+.2,1.7)
    counts['people']=counts.get('people',0)+1
def toward(x,zz,tx,tz):return math.atan2(tx-x,tz-zz)
def barrel(x,zz,n=3):
    p=near(x,zz,1.3,1.3,.7,9.)
    if not p:print('no room for barrel near',x,zz);return
    x,zz=p;rust=(.28,.14,.08)
    cyl(x,.09,zz,.29,.31,.9,rust,2,10,False)
    for y in (.22,.62,.96):cyl(x,y,zz,.325,.325,.05,(.12,.07,.05),2,10,False)
    cyl(x,.93,zz,.27,.27,.02,(.9,.35,.05),2,10,True)
    block(x-.33,zz-.33,x+.33,zz+.33,1.0)
    who=['market_walker','market_walker_foundry','market_walker_freight','market_walker_north','market_walker_second']
    base=random.random()*6.28
    for i in range(n):
        a=base+i*6.283/n*(.85 if n==4 else .9);px,pz=x+1.0*math.cos(a),zz+1.0*math.sin(a)
        figure(random.choice(who),px,pz,toward(px,pz,x,zz),.98,arms=.75+random.random()*.3,grade=.55,hue=random.choice([(1,.92,.8),(.8,.85,.8),(.85,.8,.95),(1,.85,.7)]))
    boxm(x+1.5,.09,zz+.6,.9,.03,.7,(.45,.33,.2),2,random.random());boxm(x-1.45,.09,zz-.8,.45,.3,.4,(.3,.2,.12),2,random.random())
    take(x,zz,1.4,1.4,.6);fires.append((x,1.0,zz));counts['barrels']=counts.get('barrels',0)+1
MURAL_TEX=71   # one sheet of four original paintings made for this game
def mural(cx,cz,nx,nz,w,y0,h,i):
    """one painting flat on a wall whose outward side is (nx,nz)"""
    rx,rz=nz,-nx;u0,v0=(i%2)*.5+.004,(i//2)*.5+.004
    P=lambda s,t:[cx+rx*(s-.5)*w,y0+t*h,cz+rz*(s-.5)*w,u0+s*.492,v0+(1-t)*.492,1,1,1,nx,0,nz,8]
    q=[P(0,0),P(1,0),P(1,1),P(0,1)]
    emit(MURAL_TEX,[q[0],q[1],q[2],q[0],q[2],q[3]]);counts['murals']=counts.get('murals',0)+1
from decals import MARKS
def mark(cx,cz,nx,nz,y0,h,name,out=.008):
    """black or white spray paint, flat on a wall whose outward side is (nx,nz)"""
    (boxes,aspect),col=MARKS[name];w=h*aspect;rx,rz=nz,-nx;cx,cz=cx+nx*out,cz+nz*out
    P=lambda s,t:(cx+rx*(s-.5)*w,y0+(1-t)*h,cz+rz*(s-.5)*w)
    for u0,v0,u1,v1 in boxes:
        q=[P(u0,v1),P(u1,v1),P(u1,v0),P(u0,v0)]
        for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3])):emit(0,[[*p,0,0,*col,nx,0,nz,2] for p in t])
    counts[name]=counts.get(name,0)+1;counts['mark_tris']=counts.get('mark_tris',0)+2*len(boxes)
def graffiti(x,zz,turn):
    ca,sa=math.cos(turn),math.sin(turn)
    at=lambda lx,lz:(x+lx*ca+lz*sa,zz-lx*sa+lz*ca)
    hx,hz=abs(ca)*3+abs(sa)*.2,abs(sa)*3+abs(ca)*.2
    boxm(x,.09,zz,6.,2.3,.28,(.42,.41,.39),3,turn)
    block(x-hx,zz-hz,x+hx,zz+hz,2.3)
    for side in (-1,1):
        for k in range(26):
            lx=random.uniform(-2.6,1.9);y=random.uniform(.5,1.7);w=random.uniform(.18,.6);h=random.uniform(.08,.34);sk=random.uniform(-.2,.2)
            col=random.choice([(.85,.12,.45),(.1,.65,.75),(.95,.75,.08),(.2,.7,.2),(.95,.95,.95),(.05,.05,.07),(.9,.35,.05)])
            d=side*(.146+k*.0004)
            def P(u,vv):p=at(u,d);return (p[0],vv,p[1])
            q=[P(lx,y),P(lx+w,y+sk),P(lx+w+.08,y+sk+h),P(lx+.05,y+h)]
            if side<0:q=q[::-1]
        for j in (0,1):
            c=at((j*2-1)*1.48,side*.15);mural(c[0],c[1],side*sa,side*ca,2.7,.22,2.05,(j*2+(side>0)+int(abs(x)))%4)
def hangout(x,zz,n=4,turn=0.):
    p=near(x,zz,3.2,2.4,.7,10.)
    if not p:print('no room for hangout near',x,zz);return
    x,zz=p;HANG.append((x,zz))
    graffiti(x,zz-1.9,0.)
    for dx,dz,h in [(-2.4,-1.1,.5),(-2.4,-1.1+.0,1.0),(2.3,-1.0,.5)]:
        boxm(x+dx,.09+h-.5,zz+dz,.55,.48,.55,(.36,.25,.13),2,random.random()*.4)
    block(x-2.75,zz-1.45,x-2.05,zz-.75,1.0);block(x+1.95,zz-1.35,x+2.65,zz-.65,.55)
    who=['market_walker','market_walker_second','market_walker_north','market_walker_west','market_walker_lantern']
    hoods=[(1.5,.35,.3),(.35,.5,1.3),(.3,.3,.32),(1.4,1.1,.25),(.4,1.1,.5)]
    for i in range(n):
        a=.3+i*2.6/max(1,n-1);px,pz=x+1.35*math.cos(a)+random.uniform(-.2,.2),zz-.2+1.0*math.sin(a)
        figure(who[(i+int(x))%len(who)],px,pz,toward(px,pz,x,zz-.1)+random.uniform(-.4,.4),random.uniform(.99,1.04),hue=hoods[(i+int(zz))%5],rap=(i*1.7,1.0 if i==n//2 else .55))
    for k in range(9):boxm(x+random.uniform(-2,2),.095,zz+random.uniform(-1,1.8),.07,.05,.13,random.choice([(.7,.7,.72),(.7,.1,.1),(.1,.4,.2)]),2,random.random()*3)
    take(x,zz,3.2,2.4,.8);counts['hangouts']=counts.get('hangouts',0)+1
# ---- tin shacks: an informal quarter of corrugated huts with narrow lanes between them
shacks_marked=[]
TIN=[(.45,.46,.47),(.38,.22,.13),(.50,.38,.24),(.24,.36,.42),(.55,.53,.48),(.33,.30,.27),(.22,.34,.26)]
def shack(x,zz,turn):
    w,d,h=random.uniform(2.1,2.9),random.uniform(1.8,2.4),random.uniform(1.85,2.2)
    ca,sa=math.cos(turn),math.sin(turn);hx,hz=(abs(ca)*w+abs(sa)*d)/2,(abs(sa)*w+abs(ca)*d)/2
    if not fits(x,zz,hx,hz,.35):return False
    at=lambda lx,y,lz:(x+lx*ca+lz*sa,y,zz-lx*sa+lz*ca)
    base=random.choice(TIN);patch=random.choice(TIN)
    def wall(a,b,h0,h1,col):
        n=max(4,int(math.hypot(b[0]-a[0],b[1]-a[1])/.17))
        ox,oz=(b[1]-a[1]),-(b[0]-a[0]);l=math.hypot(ox,oz);ox,oz=ox/l*.035,oz/l*.035
        if ox*(a[0]+b[0])+oz*(a[1]+b[1])<0:ox,oz=-ox,-oz
        for i in range(n):
            f,g=i/n,(i+1)/n;k=1.14 if i%2 else .84;o0,o1=(0,1) if i%2 else (1,0)
            P=lambda t,o,y:at(a[0]+(b[0]-a[0])*t+ox*o,y,a[1]+(b[1]-a[1])*t+oz*o)
            T=lambda t:h0+(h1-h0)*t
            q=[P(f,o0,.09),P(g,o1,.09),P(g,o1,.09+T(g)),P(f,o0,.09+T(f))]
            quad(*q,tint(col,k),2);quad(q[1],q[0],q[3],q[2],tint(col,k*.6),2)
    A,B,C,D=(-w/2,d/2),(w/2,d/2),(w/2,-d/2),(-w/2,-d/2);low=h-.28
    wall(A,B,h,h,base);wall(B,C,h,low,patch);wall(C,D,low,low,base);wall(D,A,low,h,base)
    own=random.Random(int(x*97)*7919+int(zz*89))
    if own.random()<.85:
        first=own.randrange(4)
        order=own.sample([(w/2+.055,0,1,0,d),(-w/2-.055,0,-1,0,d),(0,-d/2-.055,0,-1,w)],3)
        lx,lz,lnx,lnz,wide=order[2];c=at(lx,0,lz)
        which=('chevrons','zigzag','skull')[len(shacks_marked)%3];shacks_marked.append(1);nx,nz=lnx*ca+lnz*sa,-lnx*sa+lnz*ca
        if which!='skull':mark(c[0],c[2],nx,nz,.34,low-.5,which+'_edge',.008)
        mark(c[0],c[2],nx,nz,.34,low-.5,which,.012)
        for k,(lx,lz,lnx,lnz,wide) in enumerate(order[:2]):
            c=at(lx,0,lz);mural(c[0],c[2],lnx*ca+lnz*sa,-lnx*sa+lnz*ca,min(wide-.2,(low-.2)*1.25),.17,low-.22,(first+k)%4)
    r=[at(-w/2-.18,.09+h+.03,d/2+.22),at(w/2+.18,.09+h+.03,d/2+.22),at(w/2+.18,.09+low+.03,-d/2-.15),at(-w/2-.18,.09+low+.03,-d/2-.15)]
    roof=random.choice(TIN);quad(*r,roof,2);quad(r[3],r[2],r[1],r[0],tint(roof,.55),2)
    def panel(u,y,pw,ph,col):
        q=[at(u,y,d/2+.05),at(u+pw,y,d/2+.05),at(u+pw,y+ph,d/2+.05),at(u,y+ph,d/2+.05)];quad(*q,col,2)
    door=random.uniform(-w/2+.2,w/2-.95);panel(door,.09,.72,1.6,(.05,.045,.04))
    panel(door+.5,.45,.25,1.2,random.choice([(.45,.12,.1),(.12,.25,.45),(.5,.42,.2)]))
    panel(-w/2+.15 if door>0 else w/2-.6,1.05,.45,.4,(.09,.11,.13))
    for k in range(3):
        p=at(random.uniform(-w/2+.3,w/2-.3),.09+h-.02,random.uniform(-d/2+.3,d/2-.3));boxm(p[0],p[1]-.06,p[2],.28,.14,.2,(.2,.2,.21),2,random.random()*3)
    block(x-hx,zz-hz,x+hx,zz+hz,h);take(x,zz,hx,hz,.0);counts['shacks']=counts.get('shacks',0)+1;return True
def clothes(x,zz):
    if not fits(x,zz,1.6,.3,.2):return
    for e in (-1.5,1.5):boxm(x+e,.09,zz,.09,2.0,.09,(.25,.17,.1),2);block(x+e-.08,zz-.08,x+e+.08,zz+.08,2.0)
    boxm(x,1.98,zz,3.0,.02,.02,(.1,.1,.1),2)
    for i in range(5):boxm(x-1.1+i*.55,1.98-.6,zz,.36,random.uniform(.4,.58),.025,random.choice([(.75,.75,.72),(.15,.3,.55),(.6,.15,.12),(.2,.4,.25),(.3,.3,.33)]),2)
    take(x,zz,1.6,.3,.3)
def slum(a,b,d,e):
    for x,zz in [((a+d)/2,(b+e)/2),(a+6,e-6)]:barrel(x,zz,3)
    row=0
    for zz in np.arange(b+2,e-1,4.1):
        for x in np.arange(a+2+(row%2)*1.4,d-1,4.2):
            if random.random()<.1:clothes(x,zz);continue
            shack(x+random.uniform(-.35,.35),zz+random.uniform(-.35,.35),random.choice([0,math.pi/2,math.pi,-math.pi/2])+random.uniform(-.12,.12))
        row+=1
    counts['slums']=counts.get('slums',0)+1
# ---- night workers: adult women, tall adult proportions, night-out clothes; they only stand and wait
def loft(O,rings,col,n=9,kind=2,open_front=False,pose=None):
    (x,zz,yaw)=O;
    if pose:rings=[(r[0],r[1]+pose(r[0]),*r[2:]) for r in rings]
    ca,sa=math.cos(yaw),math.sin(yaw)
    def P(r,i):
        y,cx,cz,rx,rz=r;a=i*6.2832/n;lx,lz=cx+rx*math.cos(a),cz+rz*math.sin(a);return (x+lx*ca+lz*sa,.09+y,zz-lx*sa+lz*ca)
    for r0,r1 in zip(rings,rings[1:]):
        for i in range(n):
            if open_front and abs(((i+.5)*6.2832/n)-1.5708)<.75:continue
            quad(P(r0,i),P(r1,i),P(r1,i+1),P(r0,i+1),tint(col,(.97+.06*(.5+.5*math.sin(i*6.2832/n+1))) if col[0]>.3 and col[1]>.2 and col[2]<col[1] else (.9+.2*(.5+.5*math.sin(i*6.2832/n+1)))),kind)
    for r,flip in (() if open_front else ((rings[0],True),(rings[-1],False))):
        c=(x+r[1]*ca+r[2]*sa,.09+r[0],zz-r[1]*sa+r[2]*ca)
        for i in range(n):
            q=(c,P(r,i),P(r,i+1)) if flip else (c,P(r,i+1),P(r,i));tri(*q,col,kind)
_HEAD=None
def thin(v,voxel):
    p=v[:,:3];_,inv=np.unique(np.round(p/voxel).astype(np.int64),axis=0,return_inverse=True);inv=inv.ravel();cnt=np.bincount(inv)
    for k in range(3):p[:,k]=(np.bincount(inv,weights=p[:,k])/cnt)[inv]
    f=inv.reshape(-1,3);ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])
    return v.reshape(-1,3,12)[ok].reshape(-1,12)
def realhead(x,zz,face,shift,skin,hair):
    """head, eyes, brows and hair from the walker model, lips painted bright red"""
    global _HEAD
    if _HEAD is None:
        _HEAD=[]
        for tex,t in load(A+'/market_walker.rwg'):
            if tex==12:t=t[t[:,:,1].min(1)>1.462]
            elif tex not in (15,16):continue
            if tex==15:
                m=t[:,:,:3].mean(1);t=t[~((m[:,2]<-.055)&(m[:,1]<1.632))]   # nothing hangs over her eyes and mouth
            v_=t.reshape(-1,12).copy();front=(v_.reshape(-1,3,12)[:,:,2].mean(1)<-.035).repeat(3) if tex==12 else np.full(len(v_),tex==16)
            kept=v_[front];rest_=thin(v_[~front],.0095 if tex==12 else .016) if (~front).any() else v_[:0]
            _HEAD.append((tex,np.concatenate([kept,rest_])))
        eyes=dict(_HEAD)[16];realhead.eye=float(eyes[:,1].mean())
    ca,sa=math.cos(face),math.sin(face);top=max(v[:,1].max() for _,v in _HEAD)
    for tex,src in _HEAD:
        v=src.copy();lx,y,lz=v[:,0].copy(),v[:,1].copy(),v[:,2].copy()
        if tex==12:
            lips=(np.abs(y-(realhead.eye-.0635))<.0055)&(np.abs(lx)<.021)&(lz<-.09)
            v[:,5:8]*=np.clip(np.array(skin,np.float32)/np.array((.72,.54,.43),np.float32),.45,1.2)
            v[lips,5:8]=(1.02,.42,.44)
        if tex==15:v[:,5:8]*=np.clip(np.array(hair,np.float32)/np.array((.09,.05,.045),np.float32),.8,4.5)
        lx,lz=-lx,-lz;lz=lz+.012
        nxx,nzz=-v[:,8].copy(),-v[:,10].copy()
        v[:,0]=x+(lx+shift)*ca+lz*sa;v[:,2]=zz-(lx+shift)*sa+lz*ca;v[:,1]=.09+y+(1.785-top)
        v[:,8]=nxx*ca+nzz*sa;v[:,10]=-nxx*sa+nzz*ca
        emit(tex,v);counts['women_head_tris']=counts.get('women_head_tris',0)+len(v)//3
import gen_women
WOMEN=[];_made={}
_skin_at=None
def skin_of(tint):
    """the head's own tint, and a spot on its texture just under the chin, so body and face match"""
    global _skin_at
    if _skin_at is None:
        im=np.array(Image.open(A+'/tex_12.png').convert('RGB'),float);h,w,_=im.shape
        v=dict(load(A+'/market_walker.rwg'))[12].reshape(-1,12)
        v=v[(v[:,1]>1.53)&(v[:,1]<1.57)&(np.abs(v[:,0])>.025)&(np.abs(v[:,0])<.055)&(v[:,2]<-.05)]
        c=im[(v[:,4]*h).astype(int)%h,(v[:,3]*w).astype(int)%w];i=np.argmin(((c-np.median(c,0))**2).sum(1));_skin_at=(float(v[i,3]),float(v[i,4]))
    return tuple(float(a) for a in np.clip(np.array(tint,float)/np.array((.72,.54,.43)),.45,1.2)),_skin_at
def head_of(skin,hair,far):
    global emit
    got={};keep=emit
    emit=lambda tex,v:got.setdefault(tex,[]).append(np.asarray(v,np.float32).reshape(-1,12).copy())
    realhead(0,0,0,0,skin,hair);emit=keep
    out={}
    for tex,parts in got.items():
        v=np.concatenate(parts);v[:,1]-=.09
        if far:v=thin(v,.013 if tex!=15 else .02)
        elif tex==15:v=thin(v,.0085)
        elif tex==12:v=thin(v,.0035)
        out[tex]=v
    return out
def woman(x,zz,face,style):
    # one look for all, as asked: short black skirt, sleeveless tank top, bright red lips
    skin=[(.72,.52,.40),(.55,.37,.27),(.82,.62,.49),(.38,.25,.18)][style%4]
    top=[(.62,.04,.08),(.86,.84,.82),(.42,.07,.45),(.80,.10,.40),(.55,.02,.05)][style%5]
    hair=[(.05,.035,.03),(.62,.45,.16),(.30,.09,.05),(.12,.07,.05)][(style+1)%4]
    boots=(.07,.06,.07) if style%2 else (.45,.04,.07)
    ca,sa=math.cos(face),math.sin(face);lods=[]
    for far in (False,True):
        parts,hip=gen_women.figure(style,skin_of(skin)[0],None,top,boots,far,hair)
        for tex,v in parts.items():
            lx,lz=v[:,0].copy(),v[:,2].copy();nxx,nzz=v[:,8].copy(),v[:,10].copy()
            v[:,0]=x+lx*ca+lz*sa;v[:,2]=zz-lx*sa+lz*ca;v[:,1]+=.09;v[:,8]=nxx*ca+nzz*sa;v[:,10]=-nxx*sa+nzz*ca
        lods.append(parts)
        counts['women_far_tris' if far else 'women_near_tris']=counts.get('women_far_tris' if far else 'women_near_tris',0)+sum(len(v)//3 for v in parts.values())
    WOMEN.append((x,zz,lods))
    block(x-.2,zz-.2,x+.2,zz+.2,1.8);counts['women']=counts.get('women',0)+1
HANG=[]
def corner(x,zz,n,face,start):
    p=near(x,zz,1.4,.7,.5,9.)
    if not p:print('no room for women near',x,zz);return
    x,zz=p
    d=min(math.hypot(x-a,zz-b) for a,b in HANG)
    if d<30:print('too close to a hangout',x,zz,d);return
    for i in range(n):woman(x+(i-(n-1)/2)*1.05,zz+random.uniform(-.25,.25),face+random.uniform(-.5,.5),start+i)
    take(x,zz,1.4,.7,.5);counts['corners']=counts.get('corners',0)+1;counts['nearest_hangout']=round(min(d,counts.get('nearest_hangout',999)))
    print('women at',round(x,1),round(zz,1))
# ---- the plan, lot by lot
# fire barrels first: in the slots between buildings
barrel(-6,-86,3)
garden(-17.,-90.,-1.,-34.)
hangout(-9.,-24.,4)
garden(34.,-46.,62.,-18.)
hangout(48.,-10.,3)
garden(-27.,58.,-5.,77.)
# a shopping yard in the big south lot, two rows facing each other
for x,zz,q,k in [(56,-145,0,0),(56,-128,0,1),(72,-143,2,2),(72,-126,2,3),(63,-108,1,4),(79,-106,2,5),
                 (118,-55,0,2),(118,-24,0,0)]:
    shop(k,x,zz,q)
barrel(64,-135,4);barrel(30,-133,3);barrel(120,-40,3);barrel(175,-4,3);barrel(110,76,3);barrel(90,-100,3)
hangout(88,-135,4);hangout(150,-9,3);hangout(122,24,3)
slum(6.,-154.,47.,-124.)
slum(84.,-124.,98.,-95.)
garden(12.,-122.,33.,-100.)
garden(84.,-152.,97.,-142.)
for x,zz in [(64,-92),(70,-92),(76,-92),(45,-152),(15,-135),(95,-115),(108,-80),(108,-72),(168,0),(184,6)]:tree(x,zz)
for x,zz,n,face,start in [(36,-138,3,0.0,0),(14,-126,2,0.0,3),(24,-108,2,1.6,5),(112,-42,3,1.6,2),(20,-97,2,0.0,7)]:corner(x,zz,n,face,start)
# ---- paint on bare building walls across town (never over windows, signs or doors)
from wallart import spots
walls,_,_=spots(lambda p:[(t,a.reshape(-1,12)) for t,a in load(p)],gap=13.,limit=80)
for k,(cx,cz,nx,nz,lum,_t,_k) in enumerate(walls):
    pick=('mural','chevrons','mural','skull','mural','zigzag')[k%6]
    if pick=='mural':mural(cx+nx*.014,cz+nz*.014,nx,nz,2.45,.45,2.0,k//2%4)
    else:
        if pick!='skull' and lum<.47:mark(cx,cz,nx,nz,.6,1.7,pick+'_edge',.014)
        mark(cx,cz,nx,nz,.6,1.7,pick,.02)
    counts['wall_art']=counts.get('wall_art',0)+1;WALLS.append((cx,cz,nx,nz,pick))
open('walls.txt','w').write(''.join(f'{x} {z} {nx} {nz} {p}\n' for x,z,nx,nz,p in WALLS))
# ---- write
with open(A+'/world/backlots.rwg','wb') as f:
    f.write(struct.pack('II',0x32574752,len(batches)))
    for tex,parts in sorted(batches.items()):
        v=np.concatenate(parts).astype(np.float32);v[:,:3]=np.round(v[:,:3]*512)/512;v[:,3:11]=np.round(v[:,3:11]*128)/128;f.write(struct.pack('II',tex,len(v)));f.write(np.round(v,3).astype(np.float32).tobytes())
s=open('/tmp/bl/seafront.orig.txt').read()
assert s.count('mesh seafront.rwg\n')==1
s=s.replace('mesh seafront.rwg\n','mesh seafront.rwg\nmesh backlots.rwg\n')
open(A+'/world/seafront.txt','w').write(s.rstrip('\n')+'\n# back lots\n'+'\n'.join(blocks)+'\n')
with open(A+'/world/rappers.bin','wb') as f:
    f.write(struct.pack('I',len(RAP)))
    for head,parts in RAP:
        f.write(struct.pack('6fI',*head,len(parts)))
        for tex,part,v in parts:f.write(struct.pack('III',tex,part,len(v)));f.write(np.round(v,3).astype(np.float32).tobytes())
print('rappers',len(RAP),'tris',sum(len(v)//3 for _,p in RAP for _,_,v in p))
with open(A+'/world/women.bin','wb') as f:
    f.write(struct.pack('I',len(WOMEN)))
    for x,zz,lods in WOMEN:
        f.write(struct.pack('ff',x,zz))
        for parts in lods:
            f.write(struct.pack('I',len(parts)))
            for tex,v in sorted(parts.items()):
                f.write(struct.pack('II',tex,len(v)));v=v.astype(np.float32);v[:,:3]=np.round(v[:,:3]*1024)/1024;v[:,3:5]=np.round(v[:,3:5]*2048)/2048;v[:,5:11]=np.round(v[:,5:11]*64)/64;f.write(v.tobytes())
gen_women.texture(A+'/tex_72.png');gen_women.face_texture(A+'/tex_73.png');gen_women.cloth_texture(A+'/tex_74.png')
open(A+'/world/backlots.fire','w').write(''.join('%.3f %.3f %.3f\n'%p for p in fires))
print(counts,'blocks',len(blocks),'tris',sum(len(np.concatenate(p))//3 for p in batches.values()))

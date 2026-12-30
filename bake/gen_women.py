# The night-shift women, built on MakeHuman's CC0 adult female base mesh: smooth clothed body, mini skirt over
# fitted shorts, sleeveless tank top, knee boots. Local space: feet at y=0, looking +z, metres.
import sys,json,math,numpy as np
sys.path.append('/tmp/pylib')
import fast_simplification
from PIL import Image,ImageDraw,ImageFilter
H='/workspace/salt-harbor-continuation/librw-android/next/mh/';TEX=72
V=[];F=[];EF=[];G=None;JV={}
for line in open(H+'base.obj'):
    p=line.split()
    if not p:continue
    if p[0]=='v':V.append([float(a) for a in p[1:4]])
    elif p[0]=='g':G=p[1]
    elif p[0]=='f':
        ix=[int(a.split('/')[0])-1 for a in p[1:]]
        if G=='body':F+= [ix[:3]]+([[ix[0],ix[2],ix[3]]] if len(ix)==4 else [])
        elif G in ('helper-l-eye','helper-r-eye'):EF+= [ix[:3],[ix[0],ix[2],ix[3]]]
        elif G.startswith('joint-'):JV.setdefault(G,set()).update(ix)
V=np.array(V);F=np.array(F);EF=np.array(EF);FACE=73
for line in open(H+'caucasian-female-young.target'):
    p=line.split()
    if len(p)==4 and p[0][0]!='#':V[int(p[0])]+=[float(a) for a in p[1:]]
body=np.unique(F);lo=V[body,1].min()
J={k[6:]:V[list(v)].mean(0) for k,v in JV.items()}
eye=(J['l-eye'] if 'l-eye' in J else J['head-2'])[1]
S=1.615/(eye-lo)   # metres per unit, eyes 1.615 above the sole, boot heels add 4 cm
V=(V-[0,lo,0])*S;V[:,1]+=.04;J={k:(v-[0,lo,0])*S+[0,.04,0] for k,v in J.items()}
W=json.load(open(H+'weights.json'))['weights'];skel=json.load(open(H+'skel.json'))
def weight(pred):
    w=np.zeros(len(V))
    for b,l in W.items():
        if pred(b):
            for i,x in l:w[i]+=x
    return np.clip(w,0,1)
def joint(bone,end):
    name=skel['bones'][bone][end];ids=skel['joints'][name];return V[ids].mean(0)
side_of={1:'.L',-1:'.R'}
ARM={}
for s,t in side_of.items():
    up=weight(lambda b:b.startswith(('upperarm','lowerarm','wrist','finger','metacarpal','shoulder01')) and b.endswith(t) and not b.startswith('shoulder01'))
    low=weight(lambda b:b.startswith(('lowerarm','wrist','finger','metacarpal')) and b.endswith(t))
    ARM[s]=(up,low,joint('upperarm01'+t,'head'),joint('lowerarm01'+t,'head'),joint('wrist'+t,'head'))
armw=np.clip(ARM[1][0]+ARM[-1][0],0,1)
headw=weight(lambda b:b.startswith(('head','jaw','neck','eye','orbicularis','oris','levator','temporalis','risorius','tongue','special')))
crotch=J['l-upper-leg'][1]-.085;knee=J['l-knee'][1];waist=J['spine-3'][1] if 'spine-3' in J else crotch+.22
waist=crotch+.215;shoulder=ARM[1][2][1];neck=shoulder+.055;eyey=1.655
HEM=crotch-.055      # short mini; the fitted shorts under it end just above the hem
def normals(P,T):
    n=np.zeros_like(P);f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
    for k in range(3):np.add.at(n,T[:,k],f)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
# clothed parts of the body are smoothed hard: cloth hides the anatomy under it
def smooth(P,mask,it):
    nb=np.zeros_like(P);c=np.zeros(len(P))
    E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);E=np.concatenate([E,E[:,::-1]])
    for _ in range(it):
        nb[:]=0;c[:]=0;np.add.at(nb,E[:,0],P[E[:,1]]);np.add.at(c,E[:,0],1)
        m=mask&(c>0);P[m]=nb[m]/c[m,None]
    return P
body_v=np.unique(F)
RAW=V.copy()
covered=(V[:,1]>crotch-.06)&(V[:,1]<shoulder-.04)&(armw<.3)
V=smooth(V.copy(),covered,14)
# a lined top: round off the tip of each side of the chest so no detail shows through the cloth
def normals(P,T):
    n=np.zeros_like(P);f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
    for k in range(3):np.add.at(n,T[:,k],f)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
for s_ in (1,-1):
    near_=np.isin(np.arange(len(V)),body_v)&(np.hypot(V[:,0]-s_*.098,V[:,1]-1.30)<.055)&(V[:,2]>.04)
    V=smooth(V.copy(),near_,250)
    # then give the chest back one soft, natural curve
    front_=np.isin(np.arange(len(V)),body_v)&(V[:,2]>.04)&(armw<.3)
    d2=((V[front_,0]-s_*.080)/.058)**2+((V[front_,1]-np.where(V[front_,1]>1.265,1.265,1.265))/np.where(V[front_,1]>1.265,.085,.056))**2
    V[front_,2]+=.078*np.exp(-d2**1.25)
    V[front_,0]+=s_*.010*np.exp(-d2)
# figure: a narrower waist and fuller hips
w_=(1-armw)*(V[:,1]<shoulder);zmid=J['spine-3'][2] if 'spine-3' in J else 0.
f_=1+(np.interp(V[:,1],[knee,crotch-.08,crotch+.07,waist,waist+.13],[1,1.02,1.085,.88,1])-1)*w_
V[:,0]*=f_;V[:,2]=zmid+(V[:,2]-zmid)*f_
# a little more shape behind the hips, rounded and natural
rear=np.isin(np.arange(len(V)),body_v)&(V[:,2]<zmid)&(armw<.3)
for s_ in (1,-1):
    V[rear,2]-=.030*np.exp(-((V[rear,0]-s_*.075)/.070)**2-((V[rear,1]-(crotch+.055))/.072)**2)
hd=(V[:,1]>1.53)&(V[:,1]<1.70)&(np.abs(V[:,0])<.09)&(V[:,2]>.02)
V[:,0]*=1+hd*(np.interp(V[:,1],[1.53,1.555,1.58,1.615,1.63],[1,.90,.92,1,1])-1)
nose=hd&(np.abs(V[:,0])<.024)&(V[:,1]>1.604)&(V[:,1]<1.65)&(V[:,2]>.12)
V[nose,0]*=.88;V[nose,2]-=.0025
V[:,2]+=.002*hd*np.exp(-((V[:,0]/.02)**2+((V[:,1]-1.589)/.008)**2))
def rot(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def pose(P,style):
    hip=1 if style%2 else -1;out=P.copy()
    for s in (1,-1):
        up,low,sh,el,wr=ARM[s]
        if s==hip and style%3!=2:u,f=(s*.52,-.82,-.20),(-s*.70,-.66,.26)    # hand on the hip
        else:u,f=(s*.17,-.985,0),(s*.07,-.97,.22)
        R=rot(el-sh,np.array(u,float));e2=sh+R@(el-sh);R2=rot(R@(wr-el),np.array(f,float))
        a=sh+(P-sh)@R.T;b=e2+(a-e2)@R2.T
        out+=(up-low)[:,None]*(a-P)+low[:,None]*(b-P)
    return out,hip
def sway(P,hip):   # weight on one leg: hips out, the other knee eased forward
    y=P[:,1];P=P.copy()
    P[:,0]+=hip*np.interp(y,[0,.45,waist-.14,waist,shoulder,2],[0,.02,.042,.02,-.008,0])
    P[:,2]+=np.where(P[:,0]*hip<-.0,1,0)*np.interp(y,[0,.1,knee,crotch,waist],[.07,.07,.055,0,0])*(np.abs(P[:,0])<.3)*(y<crotch)
    return P
def atlas(P,T,quad,y0,y1,cx=0.):
    """one unwrap per garment: u is the way round, v the height"""
    c=P[T];u=np.arctan2(c[:,:,0]-cx,c[:,:,2])/(2*math.pi)+.5
    wrap=(u.max(1)-u.min(1))>.5;u[wrap]=np.where(u[wrap]<.5,1.,u[wrap])
    v=1-np.clip((c[:,:,1]-y0)/(y1-y0),0,1)
    return np.stack([(quad%2)*.5+.004+u*.492,(quad//2)*.5+.004+v*.492],2)
def soup(P,T,N,col,tex=TEX,uv=None):
    v=np.zeros((len(T),3,12),np.float32);v[:,:,:3]=P[T];v[:,:,5:8]=col;v[:,:,8:11]=N[T];v[:,:,11]=8
    if uv is not None:v[:,:,3:5]=uv
    return tex,v.reshape(-1,12)
def thin(P,T,keep):
    ids,inv=np.unique(T,return_inverse=True);p=P[ids].astype(np.float32);t=inv.reshape(-1,3).astype(np.int32)
    if len(t)>keep>0:p,t=fast_simplification.simplify(p,t,target_reduction=1-keep/len(t))
    return np.asarray(p,float),np.asarray(t,int)
def clip(T,P,N,R,f):
    """keep the part of the mesh where f(rest position) > 0, cutting triangles exactly on the line"""
    P=list(P);N=list(N);R=list(R);val=list(f);cache={};out=[]
    def cut(a,b):
        k=(min(a,b),max(a,b))
        if k not in cache:
            i,j=k;t=val[i]/(val[i]-val[j]);cache[k]=len(P)
            for L in (P,N,R):L.append(L[i]+(L[j]-L[i])*t)
            val.append(0.)
        return cache[k]
    for tri_ in T:
        poly=[]
        for i in range(3):
            a,b=int(tri_[i]),int(tri_[(i+1)%3])
            if val[a]>0:poly.append(a)
            if (val[a]>0)!=(val[b]>0):poly.append(cut(a,b))
        out+=[(poly[0],poly[i],poly[i+1]) for i in range(1,len(poly)-1)]
    return np.array(out,int).reshape(-1,3),np.array(P),np.array(N),np.array(R)
def piece(P,N,mask,fields,off,keep,col,quad=None,yr=None,tex=None,uvat=None):
    T=F[mask];Q,M,R=P,N,V
    for fn in fields:
        if not len(T):return []
        T,Q,M,R=clip(T,Q,M,R,fn(R))
    if not len(T):return []
    p,t=thin(Q+M*off,T,keep);n=normals(p,t)
    if uvat is not None:return [soup(p,t,n,col,tex,np.broadcast_to(np.array(uvat,np.float32),(len(t),3,2)))]
    uv=None if quad is None else atlas(p,t,quad,*yr)
    return [soup(p,t,n,col,(tex or TEX) if quad is not None else 0,uv)]
def hull(pts):
    pts=sorted(map(tuple,pts))
    def half(q):
        h=[]
        for p in q:
            while len(h)>1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=0:h.pop()
            h.append(p)
        return h[:-1]
    return np.array(half(pts)+half(pts[::-1]))
def ring(pts,y,n,grow):
    """n points round the outline of a slice, measured from its middle"""
    h=hull(pts);c=(h.max(0)+h.min(0))/2;out=[]
    for i in range(n):
        a=-math.pi+2*math.pi*(i+.5)/n;d=np.array((math.sin(a),math.cos(a)));best=0
        for p,q in zip(h,np.roll(h,-1,0)):
            e=q-p;den=d[0]*e[1]-d[1]*e[0]
            if abs(den)<1e-12:continue
            w=p-c;t=(w[0]*e[1]-w[1]*e[0])/den;s=(w[0]*d[1]-w[1]*d[0])/den
            if t>0 and -1e-6<=s<=1+1e-6:best=max(best,t)
        q=c+d*(best+grow);out.append((q[0],y,q[1]))
    return np.array(out)
def tube(rings,col,quad,yr,cx=0.,cap=False,tex=TEX):
    n=len(rings[0]);P=np.concatenate(rings);T=[]
    for k in range(len(rings)-1):
        for i in range(n):
            a,b,c,d=k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i;T+=[(a,b,c),(a,c,d)]
    if cap:
        P=np.concatenate([P,[rings[-1].mean(0)]]);m=len(P)-1;b0=(len(rings)-1)*n
        T+=[(b0+i,b0+(i+1)%n,m) for i in range(n)]
    T=np.array(T);N=normals(P,T)
    if (N[:n]*(P[:n]-rings[0].mean(0))).sum()<0:T=T[:,::-1];N=-N
    return soup(P,T,N,col,tex,atlas(P,T,quad,*yr,cx=cx))
OUT=['jeans','dress','shorts','leather','leopard','plaid','leodress','black','leather']
CLOTH=74     # second atlas: denim, leather, leopard, tartan
def figure(style,skin_tint,skin_uv,top,boot,far=False,locks=None):
    fit=OUT[style%len(OUT)]
    pants=fit in('jeans','leather');skirted=fit in('dress','leodress','leopard','plaid','black')
    W1=(1,1,1)
    if fit=='dress':top=(.62,.03,.09)
    if fit=='jeans':top=(.86,.84,.82)
    if fit=='leopard':top=(.07,.065,.075)
    if fit=='plaid':top=(.82,.80,.80)
    toptex=(CLOTH,2) if fit=='leodress' else (TEX,1)
    topcol=W1 if fit=='leodress' else top
    skirt={'dress':(TEX,1,top),'leodress':(CLOTH,2,W1),'leopard':(CLOTH,2,W1),'plaid':(CLOTH,3,W1),'black':(TEX,2,(.075,.072,.082))}.get(fit)
    P,hip=pose(V,style);P=sway(P,hip);N=normals(P,F);N0=N
    y=V[F,1].mean(1);x=V[F,0].mean(1);z=V[F,2].mean(1);ar=armw[F].mean(1);hd=headw[F].mean(1)
    nz=normals(V,F)[F,2].mean(1)
    JACK=(.085,.08,.092);SKIRT=(.075,.072,.082);SHORTS=(.03,.028,.034)
    zc=J['spine-1'][2] if 'spine-1' in J else 0.
    front=nz>.15
    # neckline: a scoop at the front, higher at the back
    nl=np.where(front,shoulder-.08+np.minimum(np.abs(x),.14)**2*5.0,shoulder-.05)
    keep=.22 if far else 1.
    k=lambda n:int(n*keep)
    out=[];body=(y<eyey-.06)&(y>.09)
    hand=ar>.5;nh=(~hand)&(ar<.3)
    def front_(R):return R[:,2]>zc
    nl=lambda R:np.where(front_(R),shoulder-.08+np.minimum(np.abs(R[:,0]),.14)**2*5.0,shoulder-.05)
    gapv=lambda yy:np.interp(yy,[waist-.05,waist+.12,shoulder-.11,shoulder,neck],[.045,.052,.10,.078,.058])
    nearby=lambda lo_,hi_:(y>lo_-.04)&(y<hi_+.04)
    # skin: the whole body less what is well inside a garment (a margin stays under each edge)
    hidden=(~hand)&(((y>knee-.0)&(y<waist-.03)&(y>crotch-.02)&(ar<.3))|((y<knee-.07))|((y>waist+.04)&(y<shoulder-.16)&(ar<.3)))
    # the tank top: scoop neck, wide straps over the shoulders, open armholes
    def tank(R):
        yy=R[:,1];ax=np.abs(R[:,0])
        strap=np.minimum(np.minimum(ax-.058,.118-ax),neck+.02-yy)
        body_=np.minimum(nl(R)-yy,np.interp(yy,[waist,shoulder-.17,shoulder-.11,shoulder-.05],[.24,.19,.15,.125])-ax)
        return np.minimum(np.maximum(body_,strap),yy-(waist+.015))
    # skin well inside the top is left out, so none can poke through it
    plain=(.02,.02)
    if pants:hidden|=(~hand)&(y<waist-.02)&(ar<.3)
    if fit=='shorts':hidden|=(~hand)&(y<waist-.02)&(y>crotch-.035)&(ar<.3)
    out+=piece(P,N,body&~hidden&(y<1.52),[lambda R:1.50-R[:,1],lambda R:.018-tank(R)],0,k(3600),skin_tint,tex=FACE,uvat=plain)
    T,Q,M,R_=clip(F[y>1.47],P,N,V,V[:,1]-1.50)
    p,t=thin(Q,T,900 if far else 5200);n=normals(p,t)
    c=p[t]
    u=(c[:,:,0]+hip*.008+.10)/.20;v=(1.72-c[:,:,1])/.21
    frontal=(n[t][:,:,2].mean(1)>.2)&(c[:,:,2].mean(1)>.07)
    uv=np.where(frontal[:,None,None],np.clip(np.stack([u,v],2),.004,.996),np.array(plain))
    out.append(soup(p,t,n,skin_tint,FACE,uv))
    for s_ in (1,-1):
        E=EF[V[EF,0].mean(1)*s_>0];cen=P[np.unique(E)].mean(0);c=P[E]
        uv=np.stack([.9375+(c[:,:,0]-cen[0])/.03*.0625,.9375-(c[:,:,1]-cen[1])/.03*.0625],2)
        out.append(soup(P,E,normals(P,E),(min(.85,skin_tint[0]*.8),)*3,FACE,np.clip(uv,.877,.998)))
    # hair over the scalp, strands running back from the hairline
    T,Q,M,R_=clip(F[y>1.53],P,N,V,V[:,1]-np.interp(V[:,2],[-.1,.02,.055,.085,.11,.13,.2],[1.555,1.575,1.655,1.688,1.708,1.718,1.720])-(np.clip((V[:,0]+.022)*.55,0,.036)+np.clip((-V[:,0]-.04)*.9,0,.03))*(V[:,2]>.085))
    p,t=thin(Q+M*(.007+.006*np.clip((R_[:,1]-1.70)/.05,0,1))[:,None],T,300 if far else 1500);n=normals(p,t)
    out.append(soup(p,t,n,locks,TEX,atlas(p,t,0,1.55,1.78)))
    if skirted:out+=piece(P,N,nh&nearby(crotch-.045,waist+.02),[lambda R:R[:,1]-(crotch-.045),lambda R:waist+.035-R[:,1]],.002,k(500),SHORTS)
    else:
        low_,quad_={'jeans':(.09,0),'leather':(.09,1),'shorts':(crotch-.065,0)}[fit]
        out+=piece(P,N,nh&nearby(low_,waist+.02),[lambda R:R[:,1]-low_,lambda R:waist+.032-R[:,1]],.007,k(2400 if pants else 900),W1,quad_,(0,waist+.04),tex=CLOTH)
    out+=piece(P,N,(~hand)&(ar<.7)&nearby(waist,neck),[tank],.0095,k(1800),topcol,toptex[1],(waist,neck),tex=toptex[0])
    out+=piece(P,N,(~hand)&(y<knee+.02)&(y>.09),[lambda R:knee-.03-R[:,1],lambda R:R[:,1]-.105],.013 if pants else .008,k(500),boot,3,(0,knee))
    # skirt: rings round the hips and both thighs, flared a little, with a band at the waist
    core=P[(armw<.2)&np.isin(np.arange(len(V)),body_ids)]
    n=12 if far else 28
    if skirted:
        R=[]
        levels=np.linspace(HEM,waist+.035,4 if far else 9)
        for yy in levels:
            s=core[np.abs(core[:,1]-yy)<.02][:,[0,2]]
            flare=.010+.014*max(0,(crotch+.06-yy)/(crotch+.06-HEM))
            R.append(ring(s,yy,n,flare))
        out.append(tube(R,skirt[2],skirt[1],(HEM,waist+.035),tex=skirt[0]))
        out.append(tube([r for r in R[::-1]],SHORTS,2,(HEM,waist+.035)) if False else soup(*inside(R),SHORTS,TEX,None))
    # belt with a buckle
    bw=ring(core[np.abs(core[:,1]-(waist+.015))<.02][:,[0,2]],waist+.008,n,.014);bt=bw+[0,.032,0]
    belted=fit not in('dress','leodress')
    if belted:out.append(tube([bw,bt],(.16,.10,.07),3,(waist,waist+.05)))
    if belted and not far:
        fz=bw[:,2].max()+.006;cx=bw[np.argmax(bw[:,2]),0]
        p=np.array([(cx-.022,waist+.008,fz),(cx+.022,waist+.008,fz),(cx+.022,waist+.04,fz),(cx-.022,waist+.04,fz)]);t=np.array([(0,1,2),(0,2,3)])
        out.append(soup(p,t,normals(p,t),(.75,.62,.3),0))
    # boots: foot and heel from slices of the foot, so no toes show
    for s in (1,-1):
        foot=P[(P[:,1]<.16)&((V[:,0]*s)>0)&np.isin(np.arange(len(V)),body_ids)]
        rings=[]
        for yy,g in ((.14,.009),(.105,.011),(.070,.010),(.038,.008),(.012,.006)):
            sl=foot[(foot[:,1]<max(yy,.075)+.012)&(foot[:,1]>yy-.03)] if yy<.1 else foot[np.abs(foot[:,1]-yy)<.018]
            rings.append(ring(sl[:,[0,2]],yy,8 if far else 16,g))
        out.append(tube(rings[::-1],boot,3,(0,knee),cx=rings[0][:,0].mean(),cap=True))
        h=rings[-1];back=h[:,2].min();cx=h[:,0].mean()
        heel=[np.array([(cx+a*.022,yy,back+.028+b*.022) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]) for yy in (0.,.022)]
        out.append(tube(heel,(.03,.028,.03),3,(0,knee),cx=cx))
        low=foot[foot[:,1]<.09][:,[0,2]]
        out.append(tube([ring(low,yy,8 if far else 16,.012) for yy in (.008,.028)],(.03,.028,.03),3,(0,knee),cx=cx,cap=True))
    if locks is not None:out+=hair(P,locks,style,hip,far)
    merged={}
    for t,v in out:merged.setdefault(t,[]).append(v)
    return {t:np.concatenate(v) for t,v in merged.items()},hip
def hair(P,col,style,hip,far):
    """long wavy hair: from the crown down the back, open round the face"""
    length=[1.24,1.33,1.18,1.29][style%4]
    ny,n=(6,12) if far else (16,32);R=[]
    torso=P[(armw<.3)&np.isin(np.arange(len(V)),body_ids)]
    for k,yy in enumerate(np.linspace(1.748,length,ny)):
        rx=np.interp(yy,[length,1.35,1.48,1.56,1.66,1.72,1.748],[.085,.135,.116,.100,.102,.088,.062])
        rz=np.interp(yy,[1.56,1.66,1.72,1.748],[.108,.114,.098,.072])
        half=np.interp(yy,[length,1.46,1.55,1.66,1.71,1.748],[1.05,1.15,1.72,1.85,2.2,2.6])   # how far round from the back
        sl=torso[np.abs(torso[:,1]-yy)<.02]
        ring_=[]
        for i in range(n+1):
            t=-1+2*i/n;a=math.pi+t*half
            wave=1+.07*math.sin(yy*48+t*7+style)*(yy<1.62)
            x=math.sin(a)*rx*wave
            z=.048+math.cos(a)*rz*wave
            if yy<1.56:      # below the jaw it lies on her back
                near_=sl[np.abs(sl[:,0]-x)<.045]
                back=near_[:,2].min() if len(near_) else -.06
                drape=back-.016-.018*(1-t*t)+.006*math.sin(t*11+yy*30)
                m=min(1,(1.56-yy)/.09);z=z*(1-m)+drape*m
            y_=yy-(.035*abs(t)**6 if k==ny-1 else 0)+(.01*math.sin(t*19+style) if k==ny-1 else 0)
            ring_.append((x-hip*.008,y_,z-.004))
        R.append(ring_)
    m=n+1;Q=np.array(R).reshape(-1,3);T=[]
    for k in range(ny-1):
        for i in range(n):
            a,b,c,d=k*m+i,k*m+i+1,(k+1)*m+i+1,(k+1)*m+i;T+=[(a,b,c),(a,c,d)]
    T=np.array(T);N=normals(Q,T)
    mid=np.stack([np.zeros(len(Q)),Q[:,1],np.zeros(len(Q))],1)
    if (N*(Q-mid)).sum()<0:T=T[:,::-1];N=-N
    u=np.tile(np.linspace(0,1,m),ny);v=np.repeat(np.linspace(0,1,ny),m)
    uv=np.stack([.004+u*.492,.004+v*.492],1)[T]
    Qi=Q-N*.004
    return [soup(Q,T,N,col,TEX,uv),soup(Qi,T[:,::-1],-N,tuple(c*.7 for c in col),TEX,uv[:,::-1])]
def face_texture(path):
    """skin with the made-up face painted on: arched brows, liner, soft blush, rose-red lips"""
    S=1024;base=(184,138,110)
    px=lambda x,y:((x+.10)/.20*S,(1.72-y)/.21*S)
    im=Image.new('RGB',(S,S),base)
    def soft(pts,col,alpha,blur,width=0):
        m=Image.new('L',(S,S),0);d=ImageDraw.Draw(m);q=[px(*p) for p in pts]
        if width:d.line(q,fill=int(alpha*255),width=width,joint='curve')
        else:d.polygon(q,fill=int(alpha*255))
        im.paste(Image.new('RGB',(S,S),col),(0,0),m.filter(ImageFilter.GaussianBlur(blur)))
    def oval(cx,cy,rx,ry):return [(cx+rx*math.cos(a),cy+ry*math.sin(a)) for a in np.linspace(0,2*math.pi,32)]
    for s_ in (1,-1):
        soft(oval(s_*.046,1.624,.015,.010),(196,104,96),.45,24)
        soft(oval(s_*.031,1.665,.016,.0055),(128,82,78),.55,10)
        brow=[(.012,1.6715),(.022,1.677),(.035,1.6805),(.044,1.6795),(.054,1.673)]
        soft([(s_*x,y) for x,y in brow],(70,44,34),.75,3,11)
        soft([(s_*x,y) for x,y in brow[3:]],(70,44,34),.8,2,6)
        lid=[(.017,1.6535),(.023,1.6600),(.031,1.6622),(.039,1.6610),(.045,1.6578),(.050,1.6612)]
        soft([(s_*x,y) for x,y in lid],(36,20,18),.95,2,11)
        soft([(s_*x,y) for x,y in [(.020,1.6490),(.031,1.6463),(.043,1.6510)]],(78,46,40),.6,3,6)
    up=[(-.0245,1.5897),(-.013,1.5965),(-.0048,1.6000),(0,1.5980),(.0048,1.6000),(.013,1.5965),(.0245,1.5897),(0,1.5890)]
    low=[(-.0245,1.5897),(0,1.5893),(.0245,1.5897),(.015,1.5815),(.006,1.5785),(-.006,1.5785),(-.015,1.5815)]
    soft(low,(170,52,66),.92,4);soft(up,(146,40,54),.92,3)
    soft(oval(0,1.5832,.008,.0016),(214,116,118),.7,5)
    soft([(-.0235,1.5897),(-.008,1.5893),(0,1.5898),(.008,1.5893),(.0235,1.5897)],(84,26,34),.85,2,5)
    im=im.resize((512,512),Image.LANCZOS)
    # the eyes, in the bottom right corner
    e=Image.new('RGB',(256,256),(214,205,198));d=ImageDraw.Draw(e);c=128
    for r,col in ((27,(40,24,18)),(23,(104,66,40)),(16,(128,86,50)),(10,(14,9,8))):d.ellipse([c-r,c-r,c+r,c+r],fill=col)
    d.ellipse([c+4,c-15,c+13,c-6],fill=(245,245,245))
    im.paste(e.resize((64,64),Image.LANCZOS),(448,448));im.save(path)
def cloth_texture(path):
    rng=np.random.default_rng(9);S=256
    def noise(sc,a):
        n=Image.fromarray((rng.random((S//sc,S//sc))*255).astype(np.uint8)).resize((S,S),Image.BICUBIC);return (np.array(n,float)/255-.5)*a
    def img(a):return Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert('RGB')
    def tint(col,v):return img(np.array(col,float)[None,None,:]*(1+v[:,:,None]))
    yy,xx=np.mgrid[0:S,0:S]
    a=tint((58,92,140),(noise(2,.30)+noise(32,.22)+.06*(((xx+yy)%4)<2)));d=ImageDraw.Draw(a)
    for x in (0,62,66,128,190,194):d.line([(x,0),(x,S)],fill=(176,140,84) if x in(62,66,190,194) else (34,56,92),width=1)
    d.line([(0,14),(S,14)],fill=(176,140,84),width=2)
    b=tint((30,27,31),noise(4,.35)+noise(32,.5)+1.6*np.exp(-((((xx%128)-40)/13.)**2)));d=ImageDraw.Draw(b)
    for x in (0,128):d.line([(x,0),(x,S)],fill=(12,10,12),width=3)
    c=tint((190,138,76),noise(16,.3)+noise(2,.15));d=ImageDraw.Draw(c)
    for gy in range(8,S,30):
        for gx in range(8,S,28):
            x,y=gx+rng.integers(-7,8)+(14 if (gy//30)%2 else 0),gy+rng.integers(-7,8);r=int(rng.integers(5,9))
            d.ellipse([x-r+2,y-r+2,x+r-2,y+r-2],fill=(140,90,45))
            for a0 in (0,130,250):d.arc([x-r,y-r,x+r,y+r],a0,a0+85,fill=(34,22,16),width=4)
    bar=lambda u:np.where(u%48<20,1.,0.)+np.where((u%48>30)&(u%48<33),1.4,0.)
    e=tint((168,30,40),-.34*bar(xx)-.34*bar(yy)+noise(2,.15));d=ImageDraw.Draw(e)
    for u in range(40,S,48):d.line([(u,0),(u,S)],fill=(232,224,210),width=1);d.line([(0,u),(S,u)],fill=(232,224,210),width=1)
    out=Image.new('RGB',(512,512))
    for i,t in enumerate((a,b,c,e)):out.paste(t,((i%2)*256,(i//2)*256))
    out.save(path)
def inside(R):
    """the skirt's inner face, so the hem never shows through from below"""
    n=len(R[0]);P=np.concatenate(R);T=[]
    for k in range(len(R)-1):
        for i in range(n):
            a,b,c,d=k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i;T+=[(a,c,b),(a,d,c)]
    T=np.array(T);P=P*[.985,1,.985]+[R[0][:,0].mean()*.015,0,R[0][:,2].mean()*.015];N=normals(P,T);return P,T,N
body_ids=body
def texture(path):
    rng=np.random.default_rng(5);S=256
    def noise(sc,a):
        n=Image.fromarray((rng.random((S//sc,S//sc))*255).astype(np.uint8)).resize((S,S),Image.BICUBIC);return (np.array(n,float)/255-.5)*a
    def img(a):return Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert('RGB')
    # hair: fine strands with a soft sheen
    strand=np.tile(np.array(Image.fromarray((rng.random((1,128))*255).astype(np.uint8)).resize((S,1),Image.BICUBIC),float)/255-.5,(S,1))
    a=img(200+strand*110+noise(2,20)+38*np.exp(-((np.arange(S)/S-.3)/.1)**2)[:,None]-40*(np.arange(S)/S)[:,None])
    # top: fine knit ribs with a neckline band
    b=img(228+np.tile(np.where(np.arange(S)%6<3,18,-22),(S,1))+noise(1,18));d=ImageDraw.Draw(b);d.rectangle([0,0,256,14],fill=(196,196,196))
    # skirt: soft folds, waistband, front seam, stitched hem
    c=img(212+np.tile(26*np.sin(np.arange(S)/256*2*math.pi*14),(S,1))+noise(2,24));d=ImageDraw.Draw(c)
    d.rectangle([0,0,256,26],fill=(170,170,170))
    for yy in (30,236,246):
        for x in range(0,256,8):d.line([(x,yy),(x+4,yy)],fill=(255,255,255),width=2)
    d.line([(128,30),(128,236)],fill=(120,120,120),width=3)
    # boots: polished leather, top cuff, a back and front seam
    e=img(205+noise(4,50)+np.tile(np.clip(60*np.cos(np.arange(S)/256*4*math.pi),0,60),(S,1)));d=ImageDraw.Draw(e)
    d.rectangle([0,8,256,24],fill=(150,150,150))
    for x in (0,128,254):d.line([(x,24),(x,256)],fill=(110,110,110),width=3)
    out=Image.new('RGB',(512,512))
    for i,t in enumerate((a,b,c,e)):out.paste(t,((i%2)*256,(i//2)*256))
    out.save(path)

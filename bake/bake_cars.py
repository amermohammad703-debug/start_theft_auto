#!/usr/bin/env python3
"""Original car bodies (no imported models, no badges). Lofted, smooth-shaded shells on the sedan's wheels and footprint."""
import math,struct,sys
from pathlib import Path
FZ,RZ,WY,ARCH=1.3419,-1.3551,.39312,.465
PAINT=(.86,.86,.86);GLASS=(.07,.09,.11);TRIM=(.055,.055,.065);DARK=(.12,.12,.13);LAMP=(.80,.80,.76);RED=(.50,.04,.03);CHROME=(.60,.62,.64);PLATE=(.82,.82,.78);AMBER=(.80,.42,.05)
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def add(a,b):return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def mul(a,k):return (a[0]*k,a[1]*k,a[2]*k)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def norm(a):
    l=math.sqrt(dot(a,a));return (0,1,0) if l<1e-12 else mul(a,1/l)
def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
class Car:
    def __init__(s):s.v=[]
    def tri(s,p,n,col,kind):
        g=cross(sub(p[1],p[0]),sub(p[2],p[0]))
        if dot(g,g)<1e-12:return
        if dot(g,add(add(n[0],n[1]),n[2]))<0:p=[p[0],p[2],p[1]];n=[n[0],n[2],n[1]]
        for q,m in zip(p,n):s.v.append((*q,7 if kind==5. else 0,0,*col,*m,kind))
    def quad(s,a,b,c,d,col,kind,out):
        n=cross(sub(c,a),sub(d,b))
        if dot(n,n)<1e-14:return
        n=norm(n)
        if dot(n,out)<0:n=mul(n,-1)
        s.tri([a,b,c],[n]*3,col,kind);s.tri([a,c,d],[n]*3,col,kind)
    def grid(s,g,col,kind,out):
        """Smooth patch: g[i][j] is a point; out(p) gives the outward hint."""
        R,C=len(g),len(g[0]);N=[[(0,0,0)]*C for _ in range(R)]
        for i in range(R-1):
            for j in range(C-1):
                a,b,c,d=g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1];n=cross(sub(c,a),sub(d,b))
                m=mul(add(add(a,b),add(c,d)),.25)
                if dot(n,out(m))<0:n=mul(n,-1)
                if dot(n,n)<1e-14:continue
                n=norm(n)
                for y,x in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):N[y][x]=add(N[y][x],n)
        N=[[norm(n) for n in r] for r in N]
        for i in range(R-1):
            for j in range(C-1):
                for k in (((i,j),(i+1,j),(i+1,j+1)),((i,j),(i+1,j+1),(i,j+1))):
                    cl=col(i,j) if callable(col) else col
                    s.tri([g[y][x] for y,x in k],[N[y][x] for y,x in k],cl,kind)
    def box(s,x0,y0,z0,x1,y1,z1,col,kind=7.):
        c=lambda x,y,z:(x,y,z)
        for pts,out in (([c(x0,y0,z0),c(x0,y1,z0),c(x0,y1,z1),c(x0,y0,z1)],(-1,0,0)),([c(x1,y0,z0),c(x1,y1,z0),c(x1,y1,z1),c(x1,y0,z1)],(1,0,0)),
                        ([c(x0,y0,z0),c(x1,y0,z0),c(x1,y0,z1),c(x0,y0,z1)],(0,-1,0)),([c(x0,y1,z0),c(x1,y1,z0),c(x1,y1,z1),c(x0,y1,z1)],(0,1,0)),
                        ([c(x0,y0,z0),c(x1,y0,z0),c(x1,y1,z0),c(x0,y1,z0)],(0,0,-1)),([c(x0,y0,z1),c(x1,y0,z1),c(x1,y1,z1),c(x0,y1,z1)],(0,0,1))):
            s.quad(*pts,col,kind,out)
    def tube(s,path,r,col,kind=7.,sides=8):
        g=[]
        for i,p in enumerate(path):
            t=norm(sub(path[min(i+1,len(path)-1)],path[max(i-1,0)]));u=norm(cross(t,(0,1,0) if abs(t[1])<.9 else (1,0,0)));w=cross(t,u)
            g.append([add(p,add(mul(u,r*math.cos(k*math.tau/sides)),mul(w,r*math.sin(k*math.tau/sides)))) for k in range(sides+1)])
        for i in range(len(path)-1):s.grid(g[i:i+2],col,kind,lambda m,a=path[i],b=path[i+1]:sub(m,mul(add(a,b),.5)))
    def blob(s,c,rx,ry,rz,col,kind=4.,rows=7,cols=10,e=.6):
        """Rounded pod (super-ellipsoid)."""
        f=lambda a,p:math.copysign(abs(a)**p,a)
        g=[[(c[0]+rx*f(math.cos(v),e)*f(math.cos(u),e),c[1]+ry*f(math.sin(v),e),c[2]+rz*f(math.cos(v),e)*f(math.sin(u),e))
             for u in [k*math.tau/cols for k in range(cols+1)]] for v in [-math.pi/2+math.pi*i/rows for i in range(rows+1)]]
        s.grid(g,col,kind,lambda m:sub(m,c))
def lerp(profile,z):
    if z<=profile[0][0]:return profile[0][1]
    for (a,ya),(b,yb) in zip(profile,profile[1:]):
        if z<=b:
            t=(z-a)/(b-a);return ya+(yb-ya)*t
    return profile[-1][1]
class Body:
    """belt: (z, height) from tail to nose. The shell is a loft of rounded cross sections."""
    def __init__(s,belt,floor,half=1.04,crown=.05,round_=.34,pinch=.17):
        s.belt,s.floor,s.half,s.crown,s.round,s.pinch=belt,floor,half,crown,round_,pinch
        s.z0,s.z1=belt[0][0],belt[-1][0]
    def end(s,z):
        d=min(z-s.z0,s.z1-z)
        if d>=s.round:return 0.
        u=1-max(d,0)/s.round;return 1-math.sqrt(max(0,1-u*u))
    def arch(s,z):
        y=s.floor
        for w in (FZ,RZ):
            d=abs(z-w)
            if d<ARCH:y=max(y,WY+math.sqrt(ARCH*ARCH-d*d))
        return y
    def width(s,z):
        flare=sum(.016*max(0,1-((z-w)/.62)**2) for w in (FZ,RZ))
        return s.half+flare-s.pinch*s.end(z)-.035*((z-(s.z0+s.z1)/2)/((s.z1-s.z0)/2))**2
    def top(s,z):
        # average the profile over a short span so creases in it read as curves
        return sum(lerp(s.belt,z+d) for d in (-.12,-.06,0,.06,.12))/5-.075*s.end(z)
    def section(s,z):
        """Right-hand side, sill to belt edge."""
        w=s.width(z);h=s.top(z);lo=max(s.arch(z)+.02*s.end(z),s.floor+.10*s.end(z))
        ys=[lo,lo+.012,max(lo+.024,s.floor+.24),max(lo+.034,h-.27),max(lo+.044,h-.12),max(lo+.052,h-.045),max(lo+.062,h)]
        xs=[w-.075,w-.020,w,w-.004,w-.026,w-.055,w-.115]
        return [(x,y) for x,y in zip(xs,ys)]
    def stations(s):
        cuts={s.z0,s.z1}|{p[0] for p in s.belt}
        for w in (FZ,RZ):cuts|={w+ARCH*math.cos(i*math.pi/14) for i in range(15)}
        for k in (.015,.05,.11,.2,s.round):cuts|={s.z0+k,s.z1-k}
        k=s.z0
        while k<s.z1:cuts.add(k);k+=.22
        out=[]
        for q in sorted(c for c in cuts if s.z0<=c<=s.z1):
            if not out or q-out[-1]>.012 or q==s.z1:out.append(q)
        return out
    def x(s,z,y):
        """Surface half width at height y."""
        p=s.section(z)
        for (xa,ya),(xb,yb) in zip(p,p[1:]):
            if y<=yb:return xa+(xb-xa)*max(0,min(1,(y-ya)/max(yb-ya,1e-6)))
        return p[-1][0]
    def build(s,c,cab=(0,0),deck=PAINT):
        zs=s.stations();sec=[s.section(z) for z in zs]
        for sg in (-1,1):
            c.grid([[(sg*x,y,z) for x,y in p] for z,p in zip(zs,sec)],PAINT,4.,lambda m,sg=sg:(sg,.25,0))
        # hood, deck and cabin floor, crowned
        def toprow(z,p):
            x,y=p[-1];cr=s.crown*(1-.6*s.end(z))
            return [(x*k,y+cr*(1-k*k),z) for k in (-1,-.82,-.55,-.2,.2,.55,.82,1)]
        rows=[toprow(z,p) for z,p in zip(zs,sec)]
        for i in range(len(zs)-1):
            inside=cab[0]<(zs[i]+zs[i+1])/2<cab[1]
            if inside:
                c.quad(rows[i][0],rows[i][-1],rows[i+1][-1],rows[i+1][0],DARK,7.,(0,1,0))
            else:
                first=len(c.v);c.grid(rows[i:i+2],deck,4.,lambda m:(0,1,0))
                if zs[i]>=cab[1]+.02 and zs[i+1]<=s.z1-.04:c.v[first:]=[q[:4]+(8,)+q[5:] for q in c.v[first:]]   # the hood comes off in the game
        # rounded end faces
        for i,sg in ((0,-1),(len(zs)-1,1)):
            z=zs[i];ring=[(x,y,z) for x,y in sec[i]]+rows[i][::-1][1:-1]+[(-x,y,z) for x,y in sec[i][::-1]]
            mid=(0,(sec[i][0][1]+sec[i][-1][1])/2,z+sg*.035)
            for a,b in zip(ring,ring[1:]+ring[:1]):
                na=norm((a[0]*.35,(a[1]-mid[1])*.5,sg));nb=norm((b[0]*.35,(b[1]-mid[1])*.5,sg))
                c.tri([mid,a,b],[(0,0,sg),na,nb],PAINT,4.)
        inner=len(c.v);c.box(-.70,.24,s.z0+.16,.70,s.floor+.12,s.z1-.16,TRIM)
        for w in (FZ,RZ):
            for sg in (-1,1):   # inner arch wall, so the wheel well is not a hole
                pts=[(sg*.70,WY+ARCH*.99*math.sin(i*math.pi/12),w+ARCH*.99*math.cos(i*math.pi/12)) for i in range(13)]
                for a,b in zip(pts,pts[1:]):c.tri([(sg*.70,WY,w),a,b],[(sg,0,0)]*3,TRIM,7.)
        c.v[inner:]=[q[:3]+(6,)+q[4:] for q in c.v[inner:]]   # inner layer: dents leave it alone
    def archlips(s,c,col,depth=.035,thick=.045,kind=7.):
        for w in (FZ,RZ):
            for sg in (-1,1):
                a=[];b=[];d=[]
                for i in range(19):
                    t=math.pi*i/18;z=w+ARCH*math.cos(t);y=WY+ARCH*math.sin(t);y=max(y,s.floor)
                    z2=w+(ARCH+thick)*math.cos(t);y2=max(WY+(ARCH+thick)*math.sin(t),s.floor)
                    x=max(s.x(min(max(z,s.z0),s.z1),y+.03),s.half-.03)
                    a.append((sg*(x-.06),y,z));b.append((sg*(x+depth),y,z));d.append((sg*(x+depth*.4),y2,z2))
                c.grid([a,b],col,kind,lambda m,w=w:(0,WY-m[1],w-m[2]))
                c.grid([b,d],col,kind,lambda m,sg=sg:(sg,.4,0))
    def stripe(s,c,pts,width,col,kind=7.,lift=.006):
        """A thin line lying on the side of the body; pts are (z,y)."""
        for sg in (-1,1):
            fine=[]
            for (za,ya),(zb,yb) in zip(pts,pts[1:]):
                n=max(1,int(max(abs(zb-za),abs(yb-ya))/.07))
                fine+=[(za+(zb-za)*i/n,ya+(yb-ya)*i/n) for i in range(n)]
            fine.append(pts[-1])
            for (za,ya),(zb,yb) in zip(fine,fine[1:]):
                L=math.hypot(zb-za,yb-ya)
                if L<1e-5:continue
                oz,oy=-(yb-ya)/L*width/2,(zb-za)/L*width/2
                q=lambda z,y:(sg*(s.x(z,y)+lift),y,z)
                c.quad(q(za+oz,ya+oy),q(zb+oz,yb+oy),q(zb-oz,yb-oy),q(za-oz,ya-oy),col,kind,(sg,0,0))
    def face(s,c,sg,outline,col,kind,lift):
        """A convex panel on the nose (sg=1) or tail; outline is (x,y)."""
        z=(s.z1 if sg>0 else s.z0)+sg*lift
        def p(x,y):return (x,y,z+sg*.025*max(0,1-(x/(s.half-.1))**2)-sg*.05*max(0,abs(x)-(s.half-.36)))
        m=(sum(a for a,b in outline)/len(outline),sum(b for a,b in outline)/len(outline))
        for a,b in zip(outline,outline[1:]+outline[:1]):
            for k in range(3):
                e,f=mix(a,b,k/3),mix(a,b,(k+1)/3)
                c.tri([p(*m),p(*e),p(*f)],[(0,0,sg)]*3,col,kind)
def grow(o,d):
    m=(sum(a for a,b in o)/len(o),sum(b for a,b in o)/len(o))
    return [(a+math.copysign(d,a-m[0]),b+math.copysign(d,b-m[1])) for a,b in o]
def front(c,b,lampw=.40,lamph=.13,grille=.46,gh=.17,bumper=PAINT,style='slats',drop=.20):
    z=b.z1;top=b.top(z)
    bh=bumper_height(b,1)
    ly=min(top-lamph*.55-.012,max(top-drop,b.floor+bh+lamph*.5+.025));gh=min(gh,(top-b.floor-bh)*.95);x1=b.width(z)-.085;x0=x1-lampw
    for sg in (-1,1):
        o=[(sg*x0,ly-lamph*.38),(sg*(x0+.04),ly+lamph*.42),(sg*x1,ly+lamph*.55),(sg*x1,ly-lamph*.30),(sg*(x1-.06),ly-lamph*.5)]
        b.face(c,1,grow(o,.022),CHROME,7.,.022);b.face(c,1,grow(o,.008),DARK,7.,.027);b.face(c,1,grow(o,-.014),LAMP,14.,.032)
        for k in (.36,.70):
            cx=x0+(x1-x0)*k
            b.face(c,1,[(sg*(cx+.045*math.cos(i*math.tau/10)),ly+.038*math.sin(i*math.tau/10)) for i in range(10)],CHROME,7.,.037)
            b.face(c,1,[(sg*(cx+.027*math.cos(i*math.tau/10)),ly+.023*math.sin(i*math.tau/10)) for i in range(10)],LAMP,14.,.040)
    g=min(grille,x0-.05)
    o=[(-g,ly+gh*.45),(g,ly+gh*.45),(g*.82,ly-gh*.62),(-g*.82,ly-gh*.62)]
    b.face(c,1,grow(o,.022),CHROME,7.,.022);b.face(c,1,o,TRIM,7.,.028)
    if style=='slats':
        for k in range(1,4):
            y=ly+gh*.45-k*gh*.27
            b.face(c,1,[(-g*.92,y),(g*.92,y),(g*.92,y-.014),(-g*.92,y-.014)],CHROME,7.,.033)
    else:
        for k in range(-3,4):
            x=k*g/4
            b.face(c,1,[(x-.016,ly+gh*.40),(x+.016,ly+gh*.40),(x+.016,ly-gh*.55),(x-.016,ly-gh*.55)],CHROME,7.,.033)
    bumper_bar(c,b,1,bumper)
def bumper_height(b,sg):
    return max(.13,min(.26,b.top(b.z1 if sg>0 else b.z0)-b.floor-.21))
def bumper_bar(c,b,sg,col):
    k_=bumper_height(b,sg)/.26
    z=b.z1 if sg>0 else b.z0;f=b.floor;w=b.width(z)
    # plan-view path wrapping the corners back to the wheel arch
    wz=(FZ+ARCH+.02) if sg>0 else (RZ-ARCH-.02)
    path=[(b.width(wz)+.004,wz)]
    for k in (.7,.45,.25,.1,.02):
        zz=z-sg*b.round*k
        if (zz-wz)*sg>0:path.append((b.width(zz)+.012,zz))
    path+=[(w-.02,z+sg*.045),(w-.14,z+sg*.072),(w*.5,z+sg*.094),(0,z+sg*.100)]
    path=path+[(-x,zz) for x,zz in path[::-1][1:]]
    prof=[(-.06,f-.01,DARK,7.),(0,f+.03,DARK,7.),(.006,f+.11,col,4.),(.012,f+.19,col,4.),(-.02,f+.245,col,4.),(-.10,f+.26,col,4.)]
    prof=[(o,f+(y-f)*k_ if y>f else y,cc,kk) for o,y,cc,kk in prof]
    def pt(x,zz,o,y):
        r=abs(x)/w
        dx=0 if abs(x)<1e-6 else math.copysign(o*min(1,r*1.2),x)
        return (x+dx,y,zz+sg*o*max(0,1-r*r*.8))
    for (o0,y0,c0,k0),(o1,y1,c1,k1) in zip(prof,prof[1:]):
        g=[[pt(x,zz,o0,y0) for x,zz in path],[pt(x,zz,o1,y1) for x,zz in path]]
        c.grid(g,c1,k1,lambda m,y0=y0:(m[0]*.6,m[1]-(f+.12),(m[2]-(b.z0+b.z1)/2)*.8))
    b.face(c,sg,[(-.34,f+.035),(.34,f+.035),(.40,f+.115*k_),(-.40,f+.115*k_)],TRIM,7.,.108)
    if sg>0:
        for s2 in (-1,1):
            b.face(c,sg,[(s2*(w-.40),f+.06),(s2*(w-.22),f+.06),(s2*(w-.22),f+.12),(s2*(w-.40),f+.12)],LAMP,7.,.085)
    plate(c,b,sg,f+.20*k_ if sg>0 else b.top(z)-.36,.11)
def plate(c,b,sg,y,lift):
    b.face(c,sg,[(-.245,y-.062),(.245,y-.062),(.245,y+.062),(-.245,y+.062)],CHROME,7.,lift)
    b.face(c,sg,[(-.23,y-.050),(.23,y-.050),(.23,y+.050),(-.23,y+.050)],PLATE,7.,lift+.004)
    for i,x in enumerate((-.185,-.135,-.085,-.020,.035,.090,.140,.180)):
        h=.030 if i%3 else .026
        b.face(c,sg,[(x,y-h),(x+.024,y-h),(x+.024,y+h),(x,y+h)],TRIM,7.,lift+.008)
def rear(c,b,lampw=.34,lamph=.17,bumper=PAINT,tall=False,drop=.18):
    z=b.z0;top=b.top(z);y=top-drop;x1=b.width(z)-.06;x0=x1-lampw
    for sg in (-1,1):
        o=[(sg*x0,y-lamph*.45),(sg*x0,y+lamph*.40),(sg*x1,y+lamph*.55),(sg*x1,y-lamph*.55)]
        b.face(c,-1,grow(o,.016),DARK,7.,.022);b.face(c,-1,o,RED,15.,.028)
        b.face(c,-1,[(sg*(x0+.03),y-lamph*.33),(sg*(x0+.03),y-lamph*.10),(sg*(x1-.03),y-lamph*.10),(sg*(x1-.03),y-lamph*.33)],(.72,.72,.70),7.,.033)
        for k in (.18,):
            b.face(c,-1,[(sg*(x0+.03),y+lamph*k),(sg*(x0+.03),y+lamph*k+.012),(sg*(x1-.03),y+lamph*k+.012),(sg*(x1-.03),y+lamph*k)],DARK,7.,.035)
        c.tube([(sg*.52,b.floor-.02,z+.20),(sg*.52,b.floor-.02,z-.13)],.048,CHROME)
        c.tube([(sg*.52,b.floor-.02,z-.128),(sg*.52,b.floor-.02,z-.135)],.030,TRIM)
    bumper_bar(c,b,-1,bumper)
def sides(c,b,doors,handles=True,molding=True):
    """doors: z positions of the shut lines, rear to front."""
    zf=lambda z:b.top(z)-.035
    low_=b.floor+.11
    for z in doors:
        lo=max(low_,b.arch(z)+.09)
        b.stripe(c,[(z,lo),(z,(lo+zf(z))/2),(z,zf(z))],.013,TRIM)
    b.stripe(c,[(RZ+ARCH+.07,low_),(FZ-ARCH-.07,low_)],.014,TRIM)
    if molding:
        b.stripe(c,[(RZ+ARCH+.04,b.floor+.29),(FZ-ARCH-.04,b.floor+.29)],.035,DARK,7.,.010)
    b.stripe(c,[(b.z0+b.round*.6,b.top(b.z0+b.round*.6)-.13),((b.z0+b.z1)/2,b.top(0)-.14),(b.z1-b.round*.7,b.top(b.z1-b.round*.7)-.13)],.010,(.35,.35,.36))
    if handles:
        for za,zb in zip(doors,doors[1:]):
            z=za+.11;y=b.top(z)-.19
            for sg in (-1,1):c.tube([(sg*(b.x(z,y)+.016),y,z),(sg*(b.x(z+.17,y)+.016),y,z+.17)],.017,CHROME,7.,6)
    for sg in (-1,1):
        for z,col in ((b.z1-.30,AMBER),(b.z0+.30,RED)):
            y=b.top(z)-.19
            c.blob((sg*(b.x(z,y)+.002),y,z),.016,.030,.075,col,7.,4,8)
    # filler cap
    z,y=RZ-.22,b.top(RZ-.22)-.14
    c.blob((b.x(z,y)-.004,y,z),.014,.055,.062,(.55,.56,.57),7.,4,10,1.)
def mirrors(c,b,z,y,out=.17):
    for sg in (-1,1):
        x=b.width(z)-.08
        c.tube([(sg*x,y-.02,z),(sg*(x+out),y+.05,z-.03)],.026,TRIM,7.,6)
        c.blob((sg*(x+out+.04),y+.085,z-.04),.085,.072,.105,PAINT,4.)
        c.box(sg*(x+out+.04)-.062,y+.04,z-.146,sg*(x+out+.04)+.062,y+.13,z-.134,CHROME)
def cabin(c,base,roof,zb0,zb1,zr0,zr1,pillars=(),wb=.95,wr=.82,roofpaint=True):
    """Greenhouse: curved glass, rounded crowned roof, framed pillars."""
    col,kind=(PAINT,4.) if roofpaint else ((.80,.78,.70),4.)
    def side(sg,t,u,lift=0):  # t up the glass 0..1, u rear to front 0..1
        za=zb0+(zr0-zb0)*t-.0;zz=zb1+(zr1-zb1)*t
        z=za+(zz-za)*u;x=wb+(wr-wb)*t+.028*math.sin(math.pi*t)+.022*math.sin(math.pi*u)
        y=base+(roof-base)*t+.035*math.sin(math.pi*u)*t
        return (sg*(x+lift),y,z)
    us=[i/14 for i in range(15)];ts=[i/6 for i in range(7)]
    for sg in (-1,1):
        out=lambda m,sg=sg:(sg,.3,0)
        c.grid([[side(sg,t,u) for u in us] for t in ts],GLASS,5.,out)
        def band(u0,u1,t0,t1,colr,knd,lift=.009):
            c.grid([[side(sg,t0+(t1-t0)*i/5,u0+(u1-u0)*j/3,lift) for j in range(4)] for i in range(6)],colr,knd,out)
        band(0,.045+(.04 if not pillars or pillars[0]>.4 else 0),0,1,PAINT,4.)       # rear pillar
        band(.962,1,0,1,PAINT,4.)                                                   # front pillar
        for f in pillars:band(f-.022,f+.022,0,.94,TRIM,7.)
        c.grid([[side(sg,t,i/14,.012) for i in range(15)] for t in (.90,1.0)],PAINT,4.,out)
        c.grid([[side(sg,t,i/14,.014) for i in range(15)] for t in (.872,.90)],CHROME,7.,out)
        c.grid([[side(sg,t,i/14,.016) for i in range(15)] for t in (0,.05)],TRIM,7.,out)
    def screen(end,t,k,lift=0):  # k -1..1 across
        a=side(-1,t,end);b_=side(1,t,end);sg=1 if end else -1
        p=mix(a,b_,(k+1)/2)
        return (p[0],p[1]+.012*(1-k*k),p[2]+sg*((.085 if end else .06)*(1-k*k)+lift))
    ks=[-1,-.93,-.7,-.35,0,.35,.7,.93,1]
    for end in (0,1):
        out=lambda m,end=end:(0,.6,1 if end else -1)
        c.grid([[screen(end,t,k) for k in ks] for t in ts],GLASS,5.,out)
        c.grid([[screen(end,t,k,.008) for k in ks] for t in (0,.055)],TRIM,7.,out)
        c.grid([[screen(end,t,k,.008) for k in ks] for t in (.91,1.0)],PAINT,4.,out)
        for k0,k1 in ((-1,-.93),(.93,1)):c.grid([[screen(end,t,k,.010) for k in (k0,k1)] for t in ts],PAINT,4.,out)
    if zr1-zr0>0:
        rows=[]
        for i in range(9):
            u=i/8
            rows.append([mix(screen(0,1,k),screen(1,1,k),u) for k in ks])
            rows[-1]=[(x,y+.065*(1-k*k)*(.55+.45*math.sin(math.pi*u))+.0,z) for (x,y,z),k in zip(rows[-1],ks)]
        c.grid(rows,col,kind,lambda m:(0,1,0))
        c.grid([[(x*.97,roof-.012,z) for x,y,z in r] for r in (rows[0],rows[-1])],DARK,7.,lambda m:(0,-1,0))
    # wiper arms resting on the screen
    for k0,k1 in ((-.62,-.05),(.08,.66)):
        c.tube([screen(1,.035,k0,.022),screen(1,.12,k1,.022)],.010,TRIM,7.,5)
    seat=min(base+.28,roof-.12)
    for x in (-.60,.16):
        c.blob((x+.22,(base+seat)/2+.03,-.39),.21,(seat-base)/2+.02,.07,(.10,.10,.11),7.,6,10,.5)
        c.blob((x+.22,seat+.07,-.41),.09,.065,.04,(.09,.09,.10),7.,4,8,.6)
    c.blob((0,base-.01,zb1-.16),.86,.07,.17,TRIM,7.,4,12,.4)          # dashboard
def spare(c,z,y,flat=False):
    def p(r,a,d):return (r*math.cos(a),y+d,z+r*math.sin(a)) if flat else (r*math.cos(a),y+r*math.sin(a),z-d)
    prof=[(.40,0,TRIM),(.43,.06,TRIM),(.42,.16,TRIM),(.36,.22,TRIM),(.27,.20,TRIM),(.22,.14,DARK),(.20,.19,CHROME),(.09,.16,CHROME),(.05,.20,DARK),(0,.20,DARK)]
    for (r0,d0,_),(r1,d1,col) in zip(prof,prof[1:]):
        c.grid([[p(r,i*math.tau/28,d) for i in range(29)] for r,d in ((r0,d0),(r1,d1))],col,7.,
               lambda m,flat=flat:(0,1,0) if flat else (m[0]*.2,(m[1]-y)*.2,-1))
def pickup():
    c=Car();b=Body([(-2.45,.80),(-.46,.80),(-.40,1.07),(1.05,1.08),(1.28,1.00),(2.35,.90)],.43,1.03,.05,.28,.12)
    b.top=lambda z,b=b:lerp(b.belt,z)-.075*b.end(z)
    b.build(c,cab=(-.40,1.10))
    cabin(c,1.08,1.80,-.40,1.10,-.36,.66,pillars=(.55,),wb=.97,wr=.86)
    front(c,b,.36,.14,.46,.20,drop=.19);rear(c,b,.16,.20,bumper=DARK,drop=.16)
    sides(c,b,(-.30,.80),molding=True);mirrors(c,b,1.02,1.11,.17);b.archlips(c,DARK,.05,.06)
    # rounded bed walls and tailgate
    for sg in (-1,1):
        zs=[-2.42+i*(2.0/12) for i in range(13)]
        prof=lambda z:[(sg*(b.x(z,.76)),.74),(sg*(b.width(z)-.004),.90),(sg*(b.width(z)-.02),1.06),(sg*(b.width(z)-.06),1.115),(sg*(b.width(z)-.12),1.09),(sg*(b.width(z)-.14),.80)]
        g=[[(x,y,z) for x,y in prof(z)] for z in zs]
        c.grid([r[:4] for r in g],PAINT,4.,lambda m,sg=sg:(sg,.3,0))
        c.grid([r[3:5] for r in g],TRIM,7.,lambda m:(0,1,0))
        c.grid([r[4:] for r in g],PAINT,4.,lambda m,sg=sg:(-sg,0,0))
        for z in (zs[0],zs[-1]):
            p=[(x,y,z) for x,y in prof(z)]
            for i in range(1,5):c.tri([p[0],p[i],p[i+1]],[(0,0,-1 if z<-1 else 1)]*3,PAINT,4.)
    c.box(-.92,.78,-2.43,.92,1.09,-2.35,PAINT,4.);c.tube([(-.92,1.095,-2.39),(.92,1.095,-2.39)],.026,TRIM)
    c.box(-.14,.98,-2.445,.14,1.02,-2.43,CHROME)
    for k in range(-4,5):c.box(k*.19-.04,.845,-2.32,k*.19+.04,.86,-.46,DARK)
    c.box(-.55,.86,-1.9,.1,1.14,-1.3,(.42,.30,.17))                 # a crate in the bed
    for y in (.93,1.04):c.box(-.565,y,-1.915,.115,y+.025,-1.285,(.28,.19,.10))
    return c
def coupe():
    c=Car();b=Body([(-2.25,.93),(-1.95,.99),(-1.35,1.00),(-.55,.93),(.80,.93),(1.40,.93),(1.90,.85),(2.35,.72)],.31,1.05,.055,.34,.20)
    b.build(c,cab=(-1.60,.90))
    cabin(c,.93,1.37,-1.60,.90,-.82,.05,pillars=(.56,),wb=.93,wr=.72)
    front(c,b,.40,.085,.36,.09,style='slats',drop=.12);rear(c,b,.48,.11,drop=.17)
    sides(c,b,(-.62,.78),molding=False);mirrors(c,b,.80,.97,.16);b.archlips(c,TRIM,.02,.03)
    c.tube([(-.92,1.09,-2.08),(-.70,1.115,-2.12),(.70,1.115,-2.12),(.92,1.09,-2.08)],.040,TRIM)
    for sg in (-1,1):
        c.tube([(sg*.70,.96,-2.08),(sg*.70,1.11,-2.12)],.030,TRIM,7.,6)
        c.tube([(sg*1.01,.33,-.82),(sg*1.03,.33,.82)],.055,TRIM)
    c.box(-.78,.23,2.20,.78,.30,2.44,TRIM)
    return c
def rover():
    c=Car();b=Body([(-2.08,1.19),(1.00,1.19),(1.20,1.11),(2.15,1.07)],.48,1.00,.04,.22,.09)
    b.build(c,cab=(-2.04,1.04))
    cabin(c,1.20,1.92,-2.04,1.04,-2.00,.90,pillars=(.30,.62),wb=.95,wr=.89,roofpaint=False)
    front(c,b,.30,.22,.50,.24,bumper=DARK,style='bars',drop=.25);rear(c,b,.18,.30,bumper=DARK,drop=.28)
    sides(c,b,(-1.40,-.45,.82),molding=False);mirrors(c,b,1.00,1.22,.17);b.archlips(c,DARK,.075,.08)
    first=len(c.v);spare(c,1.55,1.11,flat=True);c.v[first:]=[q[:4]+(8,)+q[5:] for q in c.v[first:]]   # the spare rides on the hood
    for sg in (-1,1):
        c.tube([(sg*1.02,.40,-.78),(sg*1.02,.40,.78)],.055,CHROME)
    return c
FONT={'T':(31,4,4,4,4,4,4),'A':(14,17,17,31,17,17,17),'X':(17,17,10,4,10,17,17),'I':(14,4,4,4,4,4,14)}
def taxi():
    c=Car();b=Body([(-2.30,.95),(-1.95,1.00),(-1.35,1.00),(.95,.99),(1.35,.96),(2.00,.90),(2.32,.81)],.35,1.03,.055,.28,.15)
    b.build(c,cab=(-1.55,1.05))
    cabin(c,.98,1.50,-1.55,1.05,-1.05,.42,pillars=(.50,),wb=.95,wr=.80)
    front(c,b,.38,.12,.42,.15,drop=.17);rear(c,b,.36,.15,drop=.17)
    sides(c,b,(-1.00,-.14,.84),molding=False);mirrors(c,b,.92,1.02,.16);b.archlips(c,TRIM,.018,.028)
    c.blob((0,1.66,-.31),.40,.115,.17,(.93,.92,.86),7.,6,16,.25)
    c.box(-.34,1.52,-.44,.34,1.57,-.18,TRIM)
    for z,sg in ((-.142,1),(-.478,-1)):
        for i,ch in enumerate("TAXI"):
            for r,row in enumerate(FONT[ch]):
                for k in range(5):
                    if row&(16>>k):
                        u=(-.345+(i*6+k)*.030)*sg;y=1.750-r*.026
                        c.box(min(u,u+sg*.030),y-.026,z+min(0,sg*.012),max(u,u+sg*.030),y,z+max(0,sg*.012),TRIM)
    for i in range(20):
        z=-1.0+i*.095;y=.66+(.055 if i%2 else 0)
        b.stripe(c,[(z,y),(z+.095,y)],.055,TRIM,7.,.012)
    return c
SHAPES=(('pickup',pickup),('coupe',coupe),('rover',rover),('taxi',taxi))
if __name__=='__main__':
    root=Path(sys.argv[1])
    for name,make in SHAPES:
        v=make().v
        d=bytearray(struct.pack('<IIII',0x32574752,1,0,len(v)))
        for q in v:d+=struct.pack('<12f',*q)
        (root/('sedan_shape_%s.rwg'%name)).write_bytes(d)
        print(name,len(v)//3,'triangles')

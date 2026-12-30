#!/usr/bin/env python3
"""Stage 2 of island one: the red-line highway cut through today's city (East Hills, Harbor Hill, docks bridge),
whole buildings cleared out of its way, retaining walls, new houses either side, and the old beach road made an
ordinary street with the inland sand gone. Run after bake_island.py. Originals are kept in world/pre_cut so it can
be re-run."""
import glob,hashlib,json,math,random,re,shutil,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here));import trees as treegen
tree_places=[]
src=(here/'bake_islands.py').read_text();east=(here/'bake_east.py').read_text()
A=Path(sys.argv[1]);root=A/'world'
def part(text,a,b):exec(text[text.index(a):text.index(b)],globals())
part(src,'def load(p):','# ---- the Corniche no longer')
part(src,'rng=random.Random(2029)',"# ---- the islands' coasts")
def H(z):return .012
part(east,'def ribbon(pts,o0,o1','for n,r in enumerate(ROADS):')
# ---- originals: a file another baker has rewritten since counts as a new original
pre=root/'pre_cut';pre.mkdir(exist_ok=True)
STATE=pre/'state.json';state=json.loads(STATE.read_text()) if STATE.exists() else {}
def md5(p):return hashlib.md5(p.read_bytes()).hexdigest()
def original(name):
    p=root/name
    if state.get(name)!=md5(p):shutil.copy(p,pre/name)
    return pre/name
TXT=['seafront.txt','alleys.txt','hills.txt','southhill.txt','terrace_ridge.txt','dense.txt','east.txt','port.txt','south.txt']
MESH=['seafront.rwg','dense.rwg','east.rwg','hills.rwg','port.rwg','south.rwg','backlots.rwg','southhill.rwg','alleys.rwg']
MESH=[m for m in MESH if (root/m).exists()]
text={n:original(n).read_text().split('\n') for n in TXT}
# ---- heights of the city as it stood
surf={'ramp_x':[],'ramps':[],'flat':[]}
for lines in [(root/'layout.txt').read_text().split('\n')]+[text[n] for n in TXT]:
    for l in lines:
        s=l.split()
        if s and s[0] in surf:surf[s[0]].append([float(v) for v in s[1:]])
def height(x,z):
    for k in ('ramp_x','ramps','flat'):
        for r in reversed(surf[k]):
            x0,z0,x1,z1=r[:4]
            if x0<=x<=x1 and z0<=z<=z1:
                if k=='flat':return r[4]
                t=(x-x0)/(x1-x0) if k=='ramp_x' else (z-z0)/(z1-z0)
                return r[4]+(r[5]-r[4])*t
    return .012
# ---- the corridor
G=json.loads((here/'island_geom.json').read_text())
CITY=(-56.,-182.,197.,186.);W=13.
def in_city(x,z,m=0.):return CITY[0]-m<x<CITY[2]+m and CITY[1]-m<z<CITY[3]+m
ring=[tuple(p) for p in G['ring']]
def resample(p,step):
    o=[p[0]]
    for a,b in zip(p,p[1:]):
        while math.dist(o[-1],b)>step:
            d=math.dist(o[-1],b);s=o[-1];o.append((s[0]+(b[0]-s[0])*step/d,s[1]+(b[1]-s[1])*step/d))
    o.append(p[-1]);return o
R=resample(ring,5.)
runs=[];cur=[]
for i,p in enumerate(R):
    if in_city(*p,m=7.):
        if not cur and i:cur.append(R[i-1])
        cur.append(p)
    elif cur:cur.append(p);runs.append(cur);cur=[]
if cur:runs.append(cur)
def normal2(a,b):
    l=math.dist(a,b) or 1;return (-(b[1]-a[1])/l,(b[0]-a[0])/l)
quads=[]
for run in runs:
    for a,b in zip(run,run[1:]):
        nx,nz=normal2(a,b);l=math.dist(a,b) or 1;tx,tz=(b[0]-a[0])/l*.8,(b[1]-a[1])/l*.8
        quads.append([(a[0]-tx+nx*W,a[1]-tz+nz*W),(b[0]+tx+nx*W,b[1]+tz+nz*W),(b[0]+tx-nx*W,b[1]+tz-nz*W),(a[0]-tx-nx*W,a[1]-tz-nz*W)])
RAMP=(-22.,70.,-12.,100.)      # the new way up Harbor Hill; the old one is under the highway
quads.append([(RAMP[0],RAMP[1]),(RAMP[2],RAMP[1]),(RAMP[2],RAMP[3]),(RAMP[0],RAMP[3])])
segs=[s for run in runs for s in zip(run,run[1:])]
def near(x,z):
    best=1e9
    for a,b in segs:
        dx,dz=b[0]-a[0],b[1]-a[1];L=dx*dx+dz*dz or 1
        t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/L));best=min(best,math.hypot(x-a[0]-dx*t,z-a[1]-dz*t))
    return best
PLOTS=[(70.,-16.,9.),(54.,-54.,9.),(30.,-28.,8.),(4.,10.,5.)]      # towers: glass, stone, twisting, needle
# ---- the three 2+2 roads he drew in red (Dec 29): B from the north-west spur into town, C from the end of the old
# beach lane to the south road, and A, a climb from the docks road up to Terrace Ridge.
def spline(p,n=16):
    q=[p[0]]+p+[p[-1]];o=[]
    for a,b,c,d in zip(q,q[1:],q[2:],q[3:]):
        for i in range(n):
            t=i/n
            o.append(tuple(.5*(2*b[k]+(c[k]-a[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(3*b[k]-a[k]-3*c[k]+d[k])*t**3) for k in (0,1)))
    o.append(p[-1]);return o
def every(p,step):
    o=[p[0]]
    for b in p[1:]:
        while math.dist(o[-1],b)>step:
            d=math.dist(o[-1],b);s_=o[-1];o.append((s_[0]+(b[0]-s_[0])*step/d,s_[1]+(b[1]-s_[1])*step/d))
    o.append(p[-1]);return o
MED=[every(spline(p),3.) for p in (
    [(209.,73.),(201.,62.),(189.,55.),(170.,51.5),(148.,51.)],
    [(-36.4+1.6*math.sin(-177./17.),-177.),(-34.,-192.),(-27.,-222.),(-15.,-249.),(11.,-264.),(42.,-273.),(68.5,-283.)])]
def dmed(x,z,lim=30.):
    best=lim
    for p in MED:
        for a,b in zip(p,p[1:]):
            if abs(a[0]-x)>lim+4 or abs(a[1]-z)>lim+4:continue
            dx,dz=b[0]-a[0],b[1]-a[1];L=dx*dx+dz*dz or 1
            t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/L));best=min(best,math.hypot(x-a[0]-dx*t,z-a[1]-dz*t))
    return best
CLIMB=(43.5,111.5,92.7,126.5)      # A: x from the ridge to the docks road
def hit(x0,z0,x1,z1,m=0.):
    "does this rectangle reach into the corridor, the new ramp or a tower's plot"
    if any(x0<a+h and x1>a-h and z0<b+h and z1>b-h for a,b,h in PLOTS):return True
    if x0<CLIMB[2] and x1>CLIMB[0] and z0<CLIMB[3] and z1>CLIMB[1]:return True
    if min(dmed(x0+(x1-x0)*i/4,z0+(z1-z0)*j/4) for i in range(5) for j in range(5))<8.6+m:return True
    if x0<RAMP[2] and x1>RAMP[0] and z0<RAMP[3]+1 and z1>RAMP[1]:return True
    nx=max(1,int((x1-x0)/1.5)+1);nz=max(1,int((z1-z0)/1.5)+1)
    return any(near(x0+(x1-x0)*i/nx,z0+(z1-z0)*j/nz)<W+m for i in range(nx+1) for j in range(nz+1))
def LANE(z):return -36.4+1.6*math.sin(z/17.)
def shift(z):return LANE(z)-4.+50.64
# ---- records that stood in the way; whole buildings come down, never half of one
loaded={m:load(original(m)) for m in MESH}
gone=[]
for m,(mg,b) in loaded.items():
    par={}
    def find(k):
        while par.setdefault(k,k)!=k:par[k]=par[par[k]];k=par[k]
        return k
    tris=[v[i:i+3] for v in b.values() for i in range(0,len(v),3)]
    keys=[[(round(p[0]*20),round(p[1]*20),round(p[2]*20)) for p in tr] for tr in tris]
    for a_,b_,c_ in keys:
        par[find(a_)]=find(b_);par[find(c_)]=find(b_)
    comp={}
    for tr,k in zip(tris,keys):comp.setdefault(find(k[0]),[]).extend(tr)
    for v in comp.values():
        xs=[p[0] for p in v];ys=[p[1] for p in v];zs=[p[2] for p in v]
        x0,x1,z0,z1=min(xs),max(xs),min(zs),max(zs)
        if max(ys)-min(ys)>2. and 2.5<max(x1-x0,z1-z0)<16 and min(x1-x0,z1-z0)>2. and hit(x0,z0,x1,z1,-.5):
            gone.append((x0-.6,min(ys),z0-.6,x1+.6,z1+.6))
# Road audit (Dec 30): old promenade posts and rails still stood on the highway outside the city, and one
# old block reached into a side street.
def path_dist(x,z,p):
    best=1e9
    for a,b in zip(p,p[1:]):
        if abs(a[0]-x)>30 or abs(a[1]-z)>30:continue
        dx,dz=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz or 1)));best=min(best,math.hypot(x-a[0]-dx*t,z-a[1]-dz*t))
    return best
STREET_P=json.loads((A/'street_paths.json').read_text())
def in_road(x0,z0,x1,z1):
    if max(x1-x0,z1-z0)>=4.:return False
    return path_dist((x0+x1)/2,(z0+z1)/2,ring)<9.4
for m,(mg,b) in loaded.items():
    par={}
    def find(k):
        while par.setdefault(k,k)!=k:par[k]=par[par[k]];k=par[k]
        return k
    tris=[v[i:i+3] for v in b.values() for i in range(0,len(v),3)]
    keys=[[(round(p[0]*20),round(p[1]*20),round(p[2]*20)) for p in tr] for tr in tris]
    for a_,b_,c_ in keys:par[find(a_)]=find(b_);par[find(c_)]=find(b_)
    comp={}
    for tr,k in zip(tris,keys):comp.setdefault(find(k[0]),[]).extend(tr)
    for v in comp.values():
        xs=[p[0] for p in v];ys=[p[1] for p in v];zs=[p[2] for p in v]
        if max(ys)>.2 and in_road(min(xs),min(zs),max(xs),max(zs)):gone.append((min(xs)-.05,min(ys)-.5,min(zs)-.05,max(xs)+.05,max(zs)+.05))
        # a palm or post left standing where the winding street swings out to the highway
        if max(ys)>2. and max(max(xs)-min(xs),max(zs)-min(zs))<8. and path_dist((min(xs)+max(xs))/2,(min(zs)+max(zs))/2,[(LANE(27),27.),(-37.2,30.),(-39.,36.),(-42.,41.),(-46.,46.)])<3.4:
            gone.append((min(xs)-.05,min(ys)-.5,min(zs)-.05,max(xs)+.05,max(zs)+.05))
gone.append((197.8,0.,-2.4,200.4,3.,.4))   # a stump of an old post left in a side-street corner
removed={'block':0,'lamp':0,'parked_sedan':0,'flat':0}
for n in TXT:
    keep=[]
    for l in text[n]:
        s=l.split();drop=False
        if s and s[0]=='block':
            x0,y0,z0,x1,y1,z1=map(float,s[1:7])
            if in_road(x0,z0,x1,z1) or hit(x0,z0,x1,z1) or any(g[0]<=(x0+x1)/2<=g[3] and g[2]<=(z0+z1)/2<=g[4] and y1>g[1]+.5 for g in gone):
                drop=True
        elif s and s[0]=='lamp':x,z=float(s[1]),float(s[3]);drop=hit(x,z,x,z)
        elif s and s[0]=='parked_sedan':x,z=float(s[2]),float(s[3]);drop=hit(x-2,z-2,x+2,z+2)
        elif s and s[0] in('ramps','walk') and s[1:5]==['-56','56','-28','100']:drop=True
        if drop:removed[s[0]]=removed.get(s[0],0)+1
        else:keep.append(l)
    if n=='seafront.txt':      # the sand, its rail and its slope are inland now
        keep=[l for l in keep if not (l.startswith(('block -56.3 ','ramp_x -68 ','ramp_x -56.6545 ','walk -66 ','district -68 ')))]
        keep+=['flat -68 -182 -56 56 0.012','walk -68 -182 -55.6 56']
        moved=[]
        for l in keep:
            q=l.split()
            if not q:moved.append(l);continue
            if l.startswith('drive -50 -182 -30 56'):continue
            if q[0]=='parked_sedan' and -52<float(q[2])<-29 and float(q[3])>22:continue
            if q[0]=='parked_sedan' and -52<float(q[2])<-29:
                q[2]='%g'%round(LANE(float(q[3]))+(2.1 if float(q[2])>-40 else -2.1),2);l=' '.join(q)
            elif q[0]=='lamp' and abs(float(q[1])+49.96)<.01:
                q[1]='%.3f'%(float(q[1])+shift(float(q[3])));l=' '.join(q)
            elif q[0]=='block' and abs(float(q[1])+50.8)<.01 and abs(float(q[4])+50.48)<.01:
                d=shift((float(q[3])+float(q[6]))/2);q[1]='%.3f'%(float(q[1])+d);q[4]='%.3f'%(float(q[4])+d);l=' '.join(q)
            moved.append(l)
        keep=moved
    text[n]=keep
def clip(poly,q):
    "parts of a polygon (12-float vertices) outside the convex quad q"
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(q,q[1:]+q[:1]));sg=1 if area>0 else -1
    out_=[];rest=poly
    for a,b in zip(q,q[1:]+q[:1]):
        def f(v):return sg*((b[0]-a[0])*(v[2]-a[1])-(b[1]-a[1])*(v[0]-a[0]))
        inside=[];outside=[]
        for i,v in enumerate(rest):
            w=rest[(i+1)%len(rest)];fv,fw=f(v),f(w)
            (inside if fv>=0 else outside).append(v)
            if (fv>=0)!=(fw>=0):
                t=fv/(fv-fw);m=[v[k]+(w[k]-v[k])*t for k in range(12)];m[11]=v[11];inside.append(m);outside.append(m)
        if len(outside)>2:out_.append(outside)
        rest=inside
        if len(rest)<3:return out_
    return out_
for a,b,h in PLOTS:quads.append([(a-h,b-h),(a+h,b-h),(a+h,b+h),(a-h,b+h)])
for p in MED:
    for a,b in zip(p,p[1:]):
        nx,nz=normal2(a,b);l=math.dist(a,b) or 1;tx,tz=(b[0]-a[0])/l*.5,(b[1]-a[1])/l*.5
        quads.append([(a[0]-tx+nx*8.6,a[1]-tz+nz*8.6),(b[0]+tx+nx*8.6,b[1]+tz+nz*8.6),(b[0]+tx-nx*8.6,b[1]+tz-nz*8.6),(a[0]-tx-nx*8.6,a[1]-tz-nz*8.6)])
quads.append([(CLIMB[0],CLIMB[1]),(CLIMB[2],CLIMB[1]),(CLIMB[2],CLIMB[3]),(CLIMB[0],CLIMB[3])])
boxes=[(min(p[0] for p in q),min(p[1] for p in q),max(p[0] for p in q),max(p[1] for p in q),q) for q in quads]
FOUNDRY=['foundry_street.rwg','foundry_east.rwg','foundry_life.rwg']
(root/'right').mkdir(exist_ok=True)
for m in FOUNDRY:
    loaded[m]=load(root/m)
    par={}
    def find(k):
        while par.setdefault(k,k)!=k:par[k]=par[par[k]];k=par[k]
        return k
    tris=[v[i:i+3] for v in loaded[m][1].values() for i in range(0,len(v),3)]
    keys=[[(round(p[0]*20),round(p[1]*20),round(p[2]*20)) for p in tr] for tr in tris]
    for a_,b_,c_ in keys:par[find(a_)]=find(b_);par[find(c_)]=find(b_)
    comp={}
    for tr,k in zip(tris,keys):comp.setdefault(find(k[0]),[]).extend(tr)
    for v in comp.values():
        xs=[p[0] for p in v];ys=[p[1] for p in v];zs=[p[2] for p in v]
        x0,x1,z0,z1=min(xs),max(xs),min(zs),max(zs)
        if max(ys)-min(ys)>2. and 2.5<max(x1-x0,z1-z0)<20 and min(x1-x0,z1-z0)>2. and min(dmed(x0+(x1-x0)*i/4,z0+(z1-z0)*j/4) for i in range(5) for j in range(5))<8.1:
            gone.append((x0-.6,min(ys),z0-.6,x1+.6,z1+.6))
drops=[]
for l in (root/'layout.txt').read_text().split('\n'):
    s_=l.split()
    if s_ and s_[0]=='block':
        x0,y0,z0,x1,y1,z1=map(float,s_[1:7])
        if y1>.5 and (any(path_dist(x0+(x1-x0)*i/6,z0+(z1-z0)*j/6,p)<2.6 for p in STREET_P for i in range(7) for j in range(7)) or min(dmed(x0+(x1-x0)*i/6,z0+(z1-z0)*j/6) for i in range(7) for j in range(7))<8.1 or any(g[0]<=(x0+x1)/2<=g[3] and g[2]<=(z0+z1)/2<=g[4] and y1>g[1]+.5 for g in gone)):
            drops.append('drop '+' '.join(s_[1:7]))
# A lamp standing in the new road goes whole; the others are never clipped, the game counts their faces.
poles=[]
for l in Path('/tmp/salt-android/app/src/street_lamp_sites.inc').read_text().split('\n'):
    m_=re.search(r'\{\s*"(foundry_\w+\.rwg)"\s*,\s*\{([^}]*)\}\s*,\s*\{[^}]*\}\s*,\s*([\d.]+)f?',l)
    if m_:
        x,y,z=[float(v.strip().rstrip('f')) for v in m_.group(2).split(',')]
        poles.append((m_.group(1),x,y,z,float(m_.group(3)),dmed(x,z)<8.1))
def pole_of(m,tr):
    for n,x,y,z,h,in_road in poles:
        if n==m and all(y-.003<=p[1]<=y+h+.003 and abs(p[2]-z)<=.195 and abs(p[0]-x)<=1.344 for p in tr):return in_road
    return None
meshes={}
for m in MESH+FOUNDRY:
    magic,b=loaded[m];new={}
    for t,v in b.items():
        o=[]
        for i in range(0,len(v),3):
            tr=v[i:i+3];xs=[p[0] for p in tr];ys=[p[1] for p in tr];zs=[p[2] for p in tr]
            if m in FOUNDRY:
                q_=pole_of(m,tr)
                if q_ is not None:
                    if not q_:o+=tr
                    continue
            cx,cz=sum(xs)/3,sum(zs)/3
            if max(ys)<-.3:o+=tr;continue
            if m=='seafront.rwg':
                if cx<-56.05 and -182<=cz<=56:continue                      # beach
                if -50.2<cx<-29.9 and max(ys)<.1:continue                    # the old road's surface and paint
                if -51.3<min(xs) and max(xs)<-48.4 and max(ys)>.2:           # its lamps follow the new lane
                    d=shift(cz);tr=[[p[0]+d]+p[1:] for p in tr];xs=[p[0] for p in tr];cx=sum(xs)/3
            # The hill store stood mostly in the north road and was left sliced: it is set down whole beside it.
            if m=='hills.rwg' and -55.<cx<-29.2 and 126.3<cz<136. and min(ys)>=5.4 and max(ys)>5.6:
                o+=[[p[0]-30.,p[1]-5.5,p[2]+10.]+p[3:] for p in tr];continue
            if any(g[0]<=cx<=g[3] and g[2]<=cz<=g[4] and max(ys)>g[1]+.12 for g in gone):continue
            polys=[tr]
            a0,a1,a2,a3=min(xs),min(zs),max(xs),max(zs)
            for x0,z0,x1,z1,q in boxes:
                if a2<x0 or a0>x1 or a3<z0 or a1>z1:continue
                polys=[r for p in polys for r in clip(p,q)]
                if not polys:break
            for p in polys:
                for k in range(1,len(p)-1):o+=[p[0],p[k],p[k+1]]
        if o:new[t]=o
    meshes[m]=(magic,new)
# ---- what goes back in (appended to the island's own mesh and records)
magic,isl=load(original('island.rwg'))
for t,v in isl.items():out.setdefault(t,[]).extend(v)
head=original('island.txt').read_text().rstrip('\n').split('\n')
rows.clear();rows.append('drive 88 -197 116 -188');rows.append('block -83.51 0 137.775 -60.49 7.325 144.225')
def tint(c):return tuple(v*rng.uniform(.93,1.07) for v in c)
YEL=(.92,.74,.20);WHITE=(.86,.86,.82);PAVE=(.60,.57,.50);WALL=(.54,.48,.39)
# ground under the cut, the highway and its paint
for run in runs:
    p=resample(run,3.)
    ribbon(p,-13,13,.014,PAVE)
    ribbon(p,-10,10,.026,ASPHALT,1.,1)
    for o in (-.2,.2):ribbon(p,o-.07,o+.07,.034,YEL)
    for o in (-9.5,9.5):ribbon(p,o-.06,o+.06,.034,WHITE)
    for o in (-6.6,-3.35,3.35,6.6):ribbon(p,o-.07,o+.07,.034,WHITE,dash=True)
for p in MED:
    ribbon(p,-8.6,8.6,.010,PAVE);ribbon(p,-6.6,6.6,.020,ASPHALT,1.,1)
    for o in (-.2,.2):ribbon(p,o-.07,o+.07,.030,YEL)
    for o in (-3.2,3.2):ribbon(p,o-.07,o+.07,.030,WHITE,dash=True)
# A: the climb
cx0,cz0,cx1,cz1=CLIMB;cm=(cz0+cz1)/2
def up(x):return .012+(12.-.012)*(cx1-x)/(cx1-cx0)
def slope(za,zb,lift,col,kind=2.,tex=0,x0=cx0,x1=cx1):
    face4((x0,up(x0)+lift,za),(x0,up(x0)+lift,zb),(x1,up(x1)+lift,zb),(x1,up(x1)+lift,za),col,kind,tex)
slope(cz0,cz1,0.,PAVE);slope(cm-5.6,cm+5.6,.02,ASPHALT,1.,1)
for o in (-.2,.2):slope(cm+o-.07,cm+o+.07,.04,YEL)
x=cx0+1
while x<cx1-4:
    for o in (-2.8,2.8):slope(cm+o-.07,cm+o+.07,.04,WHITE,x0=x,x1=x+3)
    x+=6
for z,sg in ((cz0,-1),(cz1,1)):
    face4((cx0,0,z),(cx0,up(cx0)+.6,z),(cx1,up(cx1)+.6,z),(cx1,0,z),tint(WALL),4.)
    x=cx0
    while x<cx1-.1:
        e=min(cx1,x+2.);block(x,0,z+sg*.05-.3,e,up(x)+1.1,z+sg*.05+.3);x=e
def both(a,b,c,d,col):   # two faces a hand apart, so neither fights the other
    n=normal(a,b,c,False);face4(a,b,c,d,col)
    face4(*(tuple(p[i]-n[i]*.12 for i in range(3)) for p in (d,c,b,a)),col)
def post(x,z,h):
    block(x-.55,0,z-.55,x+.55,h+1.1,z+.55)
walls=0.
for run in runs:
    p=resample(run,2.)
    for side in (-1,1):
        for a,b in zip(p,p[1:]):
            nx,nz=normal2(a,b)
            ea=(a[0]+nx*side*W,a[1]+nz*side*W);eb=(b[0]+nx*side*W,b[1]+nz*side*W)
            mx,mz=(ea[0]+eb[0])/2,(ea[1]+eb[1])/2
            if near(mx,mz)<W-.6 or (RAMP[0]<mx<RAMP[2] and RAMP[1]<mz<RAMP[3]):continue
            h=height(mx+nx*side*.3,mz+nz*side*.3)
            if h>.6:      # retaining wall where the hill was cut through
                both((ea[0],0,ea[1]),(eb[0],0,eb[1]),(eb[0],h+.55,eb[1]),(ea[0],h+.55,ea[1]),tint(WALL))
                post(mx+nx*side*.55,mz+nz*side*.55,h);walls+=math.dist(ea,eb)
            elif 56<mx<150 and mz>166:      # the bridge over the docks: deck edge and parapet
                both((ea[0],-1.,ea[1]),(eb[0],-1.,eb[1]),(eb[0],.62,eb[1]),(ea[0],.62,ea[1]),tint(STONE))
                post(mx+nx*side*.5,mz+nz*side*.5,0)
# the new ramp up Harbor Hill
x0,z0,x1,z1=RAMP
face4((x0,.012,z0),(x0,5.5,z1),(x1,5.5,z1),(x1,.012,z0),tint((.55,.52,.45)))
for x,sg in ((x0,-1),(x1,1)):
    both((x,0,z0),(x,0,z1),(x,6.05,z1),(x,.56,z0),tint(WALL))
    for k in range(int((z1-z0)/1.5)):
        za=z0+k*1.5;block(x+sg*.05-.12,0,za,x+sg*.05+.12,5.5*(za-z0)/(z1-z0)+1.3,za+1.5)
# ---- new houses along both sides of the cut and on the old sand
solid=[tuple(map(float,(s[1],s[3],s[4],s[6]))) for n in TXT for s in (l.split() for l in text[n]) if s and s[0]=='block']
drives=[tuple(map(float,s[1:5])) for n in TXT for s in (l.split() for l in text[n]+(root/'layout.txt').read_text().split('\n')) if s and s[0]=='drive']
PAINT=[(.82,.70,.50),(.76,.52,.38),(.70,.74,.72),(.84,.78,.66),(.62,.66,.52),(.78,.60,.46),(.60,.68,.76)]
placed=[];houses=0
OCC=[]   # solid cores of buildings: lets the game skip what stands wholly behind them
def on_ring(x,z,d):
    for a,b in zip(ring,ring[1:]):
        dx,dz=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz or 1)))
        if math.hypot(x-a[0]-dx*t,z-a[1]-dz*t)<d:return True
    return False
def clear(x,z,r):
    if on_ring(x,z,10.6+r):return False
    if near(x,z)<W+r+.6 or dmed(x,z)<9.+r:return False
    if cx0-r<x<cx1+r and cz0-r<z<cz1+r:return False
    if any(x+r>a and x-r<c and z+r>b and z-r<d for a,b,c,d in solid):return False
    if any(x+r*.8>a and x-r*.8<c and z+r*.8>b and z-r*.8<d for a,b,c,d in drives):return False
    if any(math.hypot(x-a,z-b)<r+c+.5 for a,b,c in placed):return False
    if x+r>RAMP[0]-1 and x-r<RAMP[2]+1 and z+r>RAMP[1]-2 and z-r<RAMP[3]+2:return False
    return True
def house(x,z,fx,fz,w,d,base):
    "w along the street, d deep, (fx,fz) points from the house to the street"
    global houses
    r=math.hypot(w,d)/2
    if not clear(x,z,r*.82):return
    if max(abs(height(x+a,z+b)-base) for a in (-r*.7,0,r*.7) for b in (-r*.7,0,r*.7))>.7:return
    tx,tz=-fz,fx;h=rng.choice((3.1,3.3,5.9,6.2,8.6));col=tint(rng.choice(PAINT))
    def P(u,v,y):return (x+tx*u+fx*v,base+y,z+tz*u+fz*v)
    c=[(-w/2,d/2),(w/2,d/2),(w/2,-d/2),(-w/2,-d/2)]
    # Dec 30, his order: no new houses along the big highway. The lot stays reserved so nothing else moves.
    if near(x,z)<33.:placed.append((x,z,r*.82));return
    for (u0,v0),(u1,v1) in zip(c,c[1:]+c[:1]):
        mu,mv=(u0+u1)/2,(v0+v1)/2;l=math.hypot(mu,mv) or 1
        quad(P(u0,v0,-.6),P(u1,v1,-.6),P(u1,v1,h),P(u0,v0,h),tint(col),((tx*mu+fx*mv)/l,0,(tz*mu+fz*mv)/l),4.)
    quad(P(-w/2,d/2,h),P(w/2,d/2,h),P(w/2,-d/2,h),P(-w/2,-d/2,h),(.42,.34,.29),(0,1,0),4.)
    for y in (h,):
        for (u0,v0),(u1,v1) in zip(c,c[1:]+c[:1]):
            mu,mv=(u0+u1)/2,(v0+v1)/2;l=math.hypot(mu,mv) or 1
            quad(P(u0*1.04,v0*1.04,y-.25),P(u1*1.04,v1*1.04,y-.25),P(u1*1.04,v1*1.04,y+.45),P(u0*1.04,v0*1.04,y+.45),tuple(q*.62 for q in col),((tx*mu+fx*mv)/l,0,(tz*mu+fz*mv)/l),4.)
    for y in range(int(h//2.8)):      # windows and a door on the street face
        for u in (-w*.27,w*.27):
            quad(P(u-.55,d/2+.05,y*2.8+1.1),P(u+.55,d/2+.05,y*2.8+1.1),P(u+.55,d/2+.05,y*2.8+2.3),P(u-.55,d/2+.05,y*2.8+2.3),(.16,.22,.27),(fx,0,fz),4.)
    quad(P(-.55,d/2+.07,0),P(.55,d/2+.07,0),P(.55,d/2+.07,2.1),P(-.55,d/2+.07,2.1),(.33,.22,.15),(fx,0,fz),4.)
    k=min(w,d)/2*.92
    block(x-k,base,z-k,x+k,base+h,z+k)
    s=min(w,d)*.35;OCC.append((x-s,base-.6,z-s,x+s,base+h,z+s))
    placed.append((x,z,r*.82));houses+=1
for run in runs:
    p=resample(run,9.)
    for row in (0,1):
        for side in (-1,1):
            for a,b in zip(p,p[1:]):
                nx,nz=normal2(a,b);off=W+4.6+row*9.5
                x=(a[0]+b[0])/2+nx*side*off;z=(a[1]+b[1])/2+nz*side*off
                if not in_city(x,z,m=-4):continue
                if 55<x<165 and z>145:continue
                house(x,z,-nx*side,-nz*side,rng.uniform(6,7.6),rng.uniform(5,6.4),height(x,z))
for z in range(-174,34,10):
    house(-65.8,z,1.,0.,rng.uniform(6.5,8),5.6,.012)
# ---- where the straight road ran: a small winding street, homes across it from the shops
flat(-50.2,-182,-29.9,36,.008,(.43,.39,.29))
lane=[(LANE(z),float(z)) for z in range(-177,27,3)]+[(-37.2,30.),(-39.,36.),(-42.,41.),(-46.,46.)]
ribbon(lane,-4.3,4.3,.001,PAVE)
ribbon(lane,-3.3,3.3,.006,ASPHALT,1.,1)
# The winding street widens into the north road instead of stepping sideways into it.
_a,_b=LANE(-168.),LANE(-177.)
for o0,o1,o2,o3,y_,c_,k_,t_ in ((-4.3,4.3,-8.6,8.6,.0105,PAVE,2.,0),(-3.3,3.3,-6.6,6.6,.0205,ASPHALT,1.,1)):
    face4((_a+o0,y_,-168.),(_a+o1,y_,-168.),(_b+o3,y_,-177.),(_b+o2,y_,-177.),c_,k_,t_)
# The south spur stopped short of the old city road: the two ends are now joined.
face4((87.6,.027,-193.1),(102.8,.027,-188.6),(115.9,.027,-188.6),(100.2,.027,-197.0),ASPHALT,1.,1)
# The cross street now reaches the winding street: the old mouth was left as bare ground.
flat(-33.6,-6.9,-29.8,1.1,.0125,ASPHALT,1.,1)
ribbon(lane,-.07,.07,.012,WHITE,dash=True)
lane_drive=['drive %.2f %g %.2f %g'%(min(a[0],b[0])-3.3,a[1],max(a[0],b[0])+3.3,b[1]+.2) for a,b in zip(lane,lane[1:])]
for z in range(-174,31,9):
    house(LANE(z)-8.2,z,1.,0.,rng.uniform(6.4,7.6),rng.uniform(5.2,6.2),height(LANE(z)-8.2,z))
for z in range(-169,30,9):
    x=LANE(z)-12.4
    if clear(x,z,.8):
        tint((.25,.42,.20));tint((.28,.46,.22));sapling=random.Random(int(x*97+z*89));tree_places.append((x,0.,z,treegen.pick(sapling),sapling.uniform(0,6.283)))
        block(x-.2,0,z-.2,x+.2,1.6,z+.2)
# ---- feet and wheels in the cut
C=3.;cells=set()
for a,b in segs:
    for i in range(int((min(a[0],b[0])-14)//C),int((max(a[0],b[0])+14)//C)+1):
        for j in range(int((min(a[1],b[1])-14)//C),int((max(a[1],b[1])+14)//C)+1):
            if (i,j) not in cells and near((i+.5)*C,(j+.5)*C)<12.6 and in_city((i+.5)*C,(j+.5)*C,m=8):cells.add((i,j))
runs_={}
for j in sorted({j for _,j in cells}):
    xs=sorted(i for i,k in cells if k==j);a=xs[0]
    for p,q in zip(xs,xs[1:]+[None]):
        if q!=p+1:runs_.setdefault((a,p+1),[]).append(j);a=q
cutrows=[]
for (a,b),js in runs_.items():
    s=js[0]
    for p,q in zip(js,js[1:]+[None]):
        if q!=p+1:cutrows.append('cut %g %g %g %g'%(a*C,s*C,b*C,(p+1)*C));s=q
for p in MED:
    for a,b in zip(p,p[1:]):
        for i in range(int((min(a[0],b[0])-9)//C),int((max(a[0],b[0])+9)//C)+1):
            for j in range(int((min(a[1],b[1])-9)//C),int((max(a[1],b[1])+9)//C)+1):
                x,z=(i+.5)*C,(j+.5)*C
                if in_city(x,z,m=8) and dmed(x,z)<8.:cutrows.append('cut %g %g %g %g'%(i*C,j*C,(i+1)*C,(j+1)*C))
        r_='%.2f %.2f %.2f %.2f'%(min(a[0],b[0])-6.,min(a[1],b[1])-6.,max(a[0],b[0])+6.,max(a[1],b[1])+6.)
        cutrows+=['walk '+r_,'drive '+r_]
cutrows=list(dict.fromkeys(cutrows))
(A/'med_paths.json').write_text(json.dumps(MED))
climb_=['walk %g %g %g %g'%(cx0-1,cz0,cx1+1,cz1),'drive %g %g %g %g'%(cx0-1,cz0+1,cx1+1,cz1-1),'ramp_x %g %g %g %g %g 0.012'%(cx0,cz0,cx1,cz1,12.)]
cutrows+=climb_
ramp=['walk -22 69 -12 101','drive -22 69 -12 101','ramps -22 70 -12 100 0.012 5.5']
exec((here/'bake_land.py').read_text())
# no tree in front of the moved hill store
for p in [p for p in tree_places if -87.<p[0]<-57. and 120.<p[2]<146.]:
    tree_places.remove(p);rows[:]=[r for r in rows if not (r.startswith('block ') and abs(float(r.split()[1])+.2-p[0])<.02 and abs(float(r.split()[3])+.2-p[2])<.02)]
# ---- pedestrians: any walking circuit that now runs over a new road moves to the nearest clear pavement-sized spot
_bend=[(LANE(27),27.),(-37.2,30.),(-39.,36.),(-42.,41.),(-46.,46.)]
def _onlane(x,z):return (-177.<=z<=27. and abs(x-LANE(z))<3.9) or (24.<z<50. and path_dist(x,z,_bend)<3.9)
def _onroad(x,z):return dring(x,z)<12.2 or dtwo(x,z)<7.8 or dstreet(x,z)<4.6 or _onlane(x,z)
def _edge(x0,z0,x1,z1,n=30):
    return [(x0+(x1-x0)*i/n,z) for i in range(n+1) for z in (z0,z1)]+[(x,z0+(z1-z0)*i/n) for i in range(n+1) for x in (x0,x1)]
_every=TXT+['layout.txt'] if 'layout.txt' not in TXT else TXT
_lines={n:(text[n] if n in TXT else (root/n).read_text().split('\n')) for n in _every}
_solid=[(float(s[1]),float(s[3]),float(s[4]),float(s[6])) for n in _every for s in (l.split() for l in _lines[n]) if s and s[0]=='block' and float(s[5])>.35]
_drive=[tuple(map(float,s[1:5])) for n in _every for s in (l.split() for l in _lines[n]) if s and s[0]=='drive']
_moved={};_kept=0
for n in TXT:
    for i,l in enumerate(text[n]):
        s=l.split()
        if not s or s[0]!='sidewalk_loop':continue
        box_=tuple(map(float,s[1:5]))
        if not any(_onroad(x,z) for x,z in _edge(*box_)):continue
        if box_ not in _moved:
            x0,z0,x1,z1=box_
            def clear(dx,dz):
                pts=_edge(x0+dx,z0+dz,x1+dx,z1+dz)
                for x,z in pts:
                    if _onroad(x,z) or rise(x,z) or dcoast(x,z)<3. or (x0>-68 and x+dx*0<-66):return False
                    if any(a-.55<x<c+.55 and b-.55<z<d+.55 for a,b,c,d in _solid):return False
                    if any(a<x<c and b<z<d for a,b,c,d in _drive):return False
                return not any(not(x1+dx<a or x0+dx>c or z1+dz<b or z0+dz>d) for a,b,c,d in _moved.values() if a is not None)
            found=None
            for dx,dz in sorted(((i_,j_) for i_ in range(-71,72,2) for j_ in range(-71,72,2)),key=lambda v:v[0]*v[0]+v[1]*v[1]):
                if clear(dx,dz):found=(x0+dx,z0+dz,x1+dx,z1+dz);break
            _moved[box_]=found or (None,)*4
        new=_moved[box_]
        if new[0] is None:_kept+=1;continue
        text[n][i]=' '.join(['sidewalk_loop']+['%g'%round(v,3) for v in new]+s[5:])
print('layout loops on road',[l.split()[1:5] for l in _lines['layout.txt'] if l.startswith('sidewalk_loop') and any(_onroad(x,z) for x,z in _edge(*map(float,l.split()[1:5])))] if 'layout.txt' not in TXT else []);print('pedestrian circuits moved off roads:',sum(1 for v in _moved.values() if v[0] is not None),'places; walkers with no clear spot:',_kept)
# ---- old planting that a new road now runs through: bushes by shape and colour, and two palms in a traffic lane
_road={}
for _b in [b for _,b in meshes.values()]+[out]:
    for v in _b.values():
        for i in range(0,len(v),3):
            tr=v[i:i+3]
            if tr[0][11]!=1. or max(p[1] for p in tr)>8.:continue
            for i_ in range(int(min(p[0] for p in tr)//4),int(max(p[0] for p in tr)//4)+1):
                for j_ in range(int(min(p[2] for p in tr)//4),int(max(p[2] for p in tr)//4)+1):_road.setdefault((i_,j_),[]).append(tr)
def _asphalt(x,z):
    for a,b,c in _road.get((int(x//4),int(z//4)),()):
        d=(b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2])
        if abs(d)<1e-6:continue
        u=((x-a[0])*(c[2]-a[2])-(c[0]-a[0])*(z-a[2]))/d;w=((b[0]-a[0])*(z-a[2])-(x-a[0])*(b[2]-a[2]))/d
        if u>=-1e-4 and w>=-1e-4 and u+w<=1.0001:return a[1]+u*(b[1]-a[1])+w*(c[1]-a[1])
    return None
PALMS=((-39.4,36.),(-39.7,-172.));bushes=0
for m in ('dense.rwg','east.rwg'):
    if m not in meshes:continue
    for t,v in meshes[m][1].items():
        n=len(v)//3;par=list(range(n));seen={}
        def find(k):
            while par[k]!=k:par[k]=par[par[k]];k=par[k]
            return k
        for i in range(n*3):
            j=seen.setdefault(tuple(round(q*40) for q in v[i][:3]),i//3)
            if j!=i//3:par[find(i//3)]=find(j)
        comp={}
        for i in range(n):comp.setdefault(find(i),[]).append(i)
        drop=set()
        for ids in comp.values():
            pts=[v[i*3+k] for i in ids for k in range(3)]
            lo_=[min(p[k] for p in pts) for k in range(3)];hi_=[max(p[k] for p in pts) for k in range(3)]
            r,g,b_=pts[0][5:8]
            if hi_[0]-lo_[0]>1.6 or hi_[2]-lo_[2]>1.6 or hi_[1]-lo_[1]>1.2 or not(r<.4 and .26<g<.42 and b_<.25):continue
            y=_asphalt((lo_[0]+hi_[0])/2,(lo_[2]+hi_[2])/2)
            if y is not None and lo_[1]<y+.4 and hi_[1]>y+.1:drop.update(ids);bushes+=1
        if drop:v[:]=[p for i in range(n) if i not in drop for p in v[i*3:i*3+3]]
if 'seafront.rwg' in meshes:
    for t,v in meshes['seafront.rwg'][1].items():
        o=[]
        for i in range(0,len(v),3):
            tr=v[i:i+3];cx=sum(p[0] for p in tr)/3;cz=sum(p[2] for p in tr)/3;top=max(p[1] for p in tr);r,g,b_=tr[0][5:8]
            if any((math.hypot(cx-x,cz-z)<.6 and top>.05) or (math.hypot(cx-x,cz-z)<3.6 and min(p[1] for p in tr)>3. and g>r and g>b_) for x,z in PALMS):continue
            o+=tr
        v[:]=o
for n in TXT:
    text[n]=[l for l in text[n] if not (l.startswith('block ') and any(abs((float(l.split()[1])+float(l.split()[4]))/2-x)<.6 and abs((float(l.split()[3])+float(l.split()[6]))/2-z)<.6 for x,z in PALMS))]
print('bushes off the road:',bushes)
# ---- shore rocks were single five-sided spikes; give each a broken, flattish crown so they read as boulders
def _boulders(v):
    o=[];i=0;n=0
    def key(p):return (round(p[0],3),round(p[1],3),round(p[2],3))
    while i<len(v):
        f=v[i:i+15]
        if (len(f)==15 and all(abs(f[k*3][1]+.6)<.002 and abs(f[k*3+1][1]+.6)<.002 and key(f[k*3+2])==key(f[2]) and key(f[k*3+1])==key(f[(k*3+3)%15]) for k in range(5))):
            ring=[f[k*3] for k in range(5)];top=f[2];r_=random.Random(int(top[0]*97)*7919+int(top[2]*89))
            cx=sum(p[0] for p in ring)/5;cz=sum(p[2] for p in ring)/5;h=top[1]+.6;lean=(top[0]-cx,top[2]-cz)
            mid=[]
            for k,p in enumerate(ring):
                t=r_.uniform(.62,.86)
                mid.append([cx+(p[0]-cx)*t+lean[0]*.5,-.6+h*r_.uniform(.48,.78),cz+(p[2]-cz)*t+lean[1]*.5]+p[3:])
            cap=[top[0],-.6+h*r_.uniform(.76,.9),top[2]]+top[3:]
            def face(a_,b_,c_):
                u=[b_[q]-a_[q] for q in range(3)];w=[c_[q]-a_[q] for q in range(3)]
                nn=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];l=math.sqrt(sum(q*q for q in nn)) or 1
                out_=[(a_[0]+b_[0]+c_[0])/3-cx,(a_[1]+b_[1]+c_[1])/3+.6,(a_[2]+b_[2]+c_[2])/3-cz]
                if sum(x*y for x,y in zip(nn,out_))<0:l=-l
                return [list(q[:8])+[x/l for x in nn]+[q[11]] for q in (a_,b_,c_)]
            for k in range(5):
                j=(k+1)%5
                o+=face(ring[k],ring[j],mid[j])+face(ring[k],mid[j],mid[k])+face(mid[k],mid[j],cap)
            i+=15;n+=1;continue
        o+=v[i:i+3];i+=3
    return o,n
rocks=0
for _d in [b for _,b in meshes.values()]+[out]:
    for t,v in _d.items():
        o,n=_boulders(v);rocks+=n
        if n:v[:]=o
print('boulders',rocks)
# ---- beaches: the land under a sand slope showed through it in dark teeth, so the sand now runs level
# most of the way out and only then drops into the water
def _lip(v):
    o=[];n=0
    for i in range(0,len(v),3):
        tr=v[i:i+3];ys=[p[1] for p in tr];r,g,b_=tr[0][5:8]
        top=[abs(y+.05)<.002 for y in ys];bot=[abs(y+.62)<.002 for y in ys]
        if not(r>.6 and g>.5 and b_<.62 and all(t or u for t,u in zip(top,bot)) and any(top) and any(bot)):o+=tr;continue
        k=top.index(True) if sum(top)==1 else bot.index(True)
        L,A,B=tr[k],tr[(k+1)%3],tr[(k+2)%3]
        def cut(p,q):
            hi_,lo_=(p,q) if p[1]>q[1] else (q,p)
            m=[hi_[j]+(lo_[j]-hi_[j])*.72 for j in range(8)]+hi_[8:];m[1]=-.056;return m
        pa,pb=cut(L,A),cut(L,B)
        o+=[L,pa,pb,pa,A,B,pa,B,pb];n+=1
    return o,n
lips=0
for t,v in out.items():
    o,n=_lip(v);lips+=n
    if n:v[:]=o
print('beach edge faces',lips)
# ---- the old planting was faceted lumps: ground shrubs get soft crowns and loose leaves, and the yard trees
# become the same natural olives as elsewhere
def _comps(v):
    n=len(v)//3;par=list(range(n));seen={}
    def find(k):
        while par[k]!=k:par[k]=par[par[k]];k=par[k]
        return k
    for i in range(n*3):
        j=seen.setdefault(tuple(round(q*40) for q in v[i][:3]),i//3)
        if j!=i//3:par[find(i//3)]=find(j)
    c={}
    for i in range(n):c.setdefault(find(i),[]).append(i)
    for ids in c.values():
        pts=[v[i*3+k] for i in ids for k in range(3)]
        yield ids,pts,[min(p[k] for p in pts) for k in range(3)],[max(p[k] for p in pts) for k in range(3)]
def _flat(pts):   # palm fronds are two-sided strips: every face has a back face on the same corners
    f=[frozenset(tuple(round(q*200) for q in p[:3]) for p in pts[i:i+3]) for i in range(0,len(pts),3)]
    return len(set(f))<=len(f)*.75
def _green(c):return c[1]>c[0]*1.02 and c[1]>c[2]*1.3 and c[1]<.5
def _mean(pts):return tuple(sum(p[k] for p in pts)/len(pts) for k in (5,6,7))
def _shrub(x,y,z,rx,h,col):
    r_=random.Random(int(x*131)*7919+int(z*113));m_=treegen._Mesh(True);centre=(x,y+h*.35,z)
    treegen._clump(m_,(x,y+h*.42,z),rx*.66,h*.46,col,r_,centre,y,y+h,.22);m_.far=False
    treegen._sprigs(m_,[((x,y+h*.45,z),rx*.84,h*.55)],16,min(.15,.06+rx*.09),col,r_,centre,y,y+h)
    return m_.rows
yard=shrubs=palmhearts=0
_trunks=[c for _d in [b for _,b in meshes.values()]+[out] for v in _d.values() for c in _comps(v) if c[3][1]-c[2][1]>2. and c[3][0]-c[2][0]<.9 and c[3][2]-c[2][2]<.9]
if 'backlots.rwg' in meshes:
    B=meshes['backlots.rwg'][1];trunks=[]
    for t,v in B.items():
        for ids,pts,lo_,hi_ in _comps(v):
            c=_mean(pts)
            if len(ids)==14 and hi_[0]-lo_[0]<.45 and 1.6<hi_[1]-lo_[1]<2.8 and c[0]>c[1]>c[2] and c[0]<.4:
                trunks.append(((lo_[0]+hi_[0])/2,(lo_[2]+hi_[2])/2,lo_[1],hi_[1]))
    for t,v in B.items():
        drop=set()
        for ids,pts,lo_,hi_ in _comps(v):
            cx=(lo_[0]+hi_[0])/2;cz=(lo_[2]+hi_[2])/2;c=_mean(pts)
            for x,z,y0,y1 in trunks:
                trunk=len(ids)==14 and math.hypot(cx-x,cz-z)<.1 and c[0]>c[1]>c[2]
                crown=len(ids)==20 and _green(c) and math.hypot(cx-x,cz-z)<.9 and y1-.8<lo_[1]<y1+1.4
                if trunk or crown:drop.update(ids);break
        # crowns whose trunk a road cut had already taken: they hung in the air
        for ids,pts,lo_,hi_ in _comps(v):
            if 14<=len(ids)<=30 and not _flat(pts) and _green(_mean(pts)) and lo_[1]>1.4 and hi_[0]-lo_[0]<3.:drop.update(ids)
        if drop:v[:]=[p for i in range(len(v)//3) if i not in drop for p in v[i*3:i*3+3]]
    for x,z,y0,y1 in trunks:
        r_=random.Random(int(x*97+z*89));tree_places.append((x,y0-.09,z,treegen.PER+r_.randrange(treegen.PER),r_.uniform(0,6.283)));yard+=1
for _d in [b for _,b in meshes.values()]+[out]:
    for t,v in _d.items():
        drop=set();new=[]
        parts=list(_comps(v))
        for ids,pts,lo_,hi_ in parts:
            w_=max(hi_[0]-lo_[0],hi_[2]-lo_[2]);h=hi_[1]-lo_[1];c=_mean(pts)
            if len(ids) not in (18,20) or _flat(pts) or pts[0][11]!=2. or not _green(c) or not(.5<w_<2.2 and .25<h<1.5):continue
            x=(lo_[0]+hi_[0])/2;z=(lo_[2]+hi_[2])/2
            # a green knot on top of a trunk is a palm's heart, not a bush
            if any(h_[1]-l_[1]>2. and abs((l_[0]+h_[0])/2-x)<1.3 and abs((l_[2]+h_[2])/2-z)<1.3 and abs(h_[1]-lo_[1])<1.4 and lo_[1]>l_[1]+1.8 for _,_,l_,h_ in _trunks):palmhearts+=1;continue
            drop.update(ids);new+=_shrub(x,lo_[1],z,w_/2,h,c);shrubs+=1
        if drop:v[:]=[p for i in range(len(v)//3) if i not in drop for p in v[i*3:i*3+3]]+new
print('yard trees',yard,'shrubs',shrubs,'palm hearts kept',palmhearts)
treegen.write(root,tree_places);print('trees placed',len(tree_places))
for m,(mg,b) in meshes.items():
    if m in FOUNDRY:save(root/'right'/m,mg,b)
    else:save(root/m,mg,b);state[m]=md5(root/m)
for n in TXT:(root/n).write_text('\n'.join(text[n]).rstrip('\n')+'\n');state[n]=md5(root/n)
save(root/'island.rwg',magic,out);(root/'occluders.txt').write_text(''.join(' '.join('%.2f'%v for v in o)+'\n' for o in OCC));(root/'island.txt').write_text('\n'.join(head+drops+tower_rows+cutrows+ramp+lane_drive+hrows+rows)+'\n')
for n in ('island.rwg','island.txt'):state[n]=md5(root/n)
STATE.write_text(json.dumps(state))
print('foundry blocks dropped',len(drops))
print('runs',len(runs),'cut rects',len(cutrows),'removed',removed,'buildings down',len(gone),'new houses',houses,'wall m %.0f'%walls,'island tris',sum(map(len,out.values()))//3)

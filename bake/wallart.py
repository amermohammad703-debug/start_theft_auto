# Finds bare stretches of building wall across the town and paints on them; never over windows, signs or doors.
import numpy as np,glob,collections,random
A='/tmp/salt-android/assets-next'
def town(load):
    names,drop=[],set()
    for t in ['layout.txt','seafront.txt','southhill.txt','alleys.txt']:
        for line in open(f'{A}/world/{t}'):
            p=line.split()
            if not p:continue
            if p[0]=='mesh':names.append(p[1])
            if p[0]=='replace':drop.add(p[1])
    names=[n for n in dict.fromkeys(names) if n not in drop and n!='backlots.rwg']
    tris,keys=[],[]
    for n in names:
        for tex,t in load(f'{A}/world/{n}'):
            v=t.reshape(-1,3,12);tris.append(v);keys+=[tex]*len(v)
    return np.concatenate(tris),np.array(keys),names
def spots(load,gap=13.,limit=80,avoid=()):
    V,tex,names=town(load);P=V[:,:,:3].astype(float)
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);area=np.linalg.norm(n,axis=1)/2;n=n/(2*area[:,None]+1e-12)
    vn=V[:,:,8:11].mean(1);flip=(n*vn).sum(1)<0;n[flip]*=-1
    lo,hi=P.min(1),P.max(1);col=V[:,:,5:8].mean(1);kind=V[:,0,11]
    grid=collections.defaultdict(list)
    for i in range(len(P)):
        for gx in range(int(lo[i,0]//4),int(hi[i,0]//4)+1):
            for gz in range(int(lo[i,2]//4),int(hi[i,2]//4)+1):
                if (hi[i,0]-lo[i,0])<120:grid[gx,gz].append(i)
    cand=np.nonzero((np.abs(n[:,1])<.05)&(area>2.)&(lo[:,1]<1.2)&(hi[:,1]>2.4))[0]
    rng=random.Random(41);order=list(cand);rng.shuffle(order)
    out=[];why=collections.Counter()
    for i in order:
        if len(out)>=limit:break
        nx,nz=n[i,0],n[i,2];l=np.hypot(nx,nz);nx,nz=nx/l,nz/l;rx,rz=nz,-nx
        off=P[i,0,0]*nx+P[i,0,2]*nz
        us=P[i][:,0]*rx+P[i][:,2]*rz
        if us.max()-us.min()<1.:continue
        u=rng.uniform(us.min(),us.max());cx,cz=nx*off+rx*u,nz*off+rz*u
        if any((cx-s[0])**2+(cz-s[1])**2<gap*gap for s in out) or any((cx-a[0])**2+(cz-a[1])**2<a[2]**2 for a in avoid):continue
        ids=set()
        for gx in range(int((cx-3)//4),int((cx+3)//4)+1):
            for gz in range(int((cz-3)//4),int((cz+3)//4)+1):ids.update(grid[gx,gz])
        ids=np.array(sorted(ids))
        U=P[ids][:,:,0]*rx+P[ids][:,:,2]*rz;D=P[ids][:,:,0]*nx+P[ids][:,:,2]*nz-off;Y=P[ids][:,:,1]
        W=2.5;y0,y1=.45,2.45
        near=(U.max(1)>u-W/2-.15)&(U.min(1)<u+W/2+.15)&(Y.max(1)>y0-.15)&(Y.min(1)<y1+.15)
        flat=np.abs(D).max(1)<.012
        front=near&~flat&(D.max(1)>.012)&(D.min(1)<1.6)
        if front.any():why['something in front']+=1;continue
        on=near&flat
        pts=np.array([(u-W/2+W*a/10,y0+(y1-y0)*b/8) for a in range(11) for b in range(9)])
        hit=np.zeros(len(pts),bool);looks=[]
        for k in np.nonzero(on)[0]:
            a=np.array((U[k,0],Y[k,0]));e0=np.array((U[k,1],Y[k,1]))-a;e1=np.array((U[k,2],Y[k,2]))-a
            den=e0[0]*e1[1]-e0[1]*e1[0]
            if abs(den)<1e-9:continue
            q=pts-a;s=(q[:,0]*e1[1]-q[:,1]*e1[0])/den;t=(e0[0]*q[:,1]-e0[1]*q[:,0])/den
            inside=(s>=-1e-4)&(t>=-1e-4)&(s+t<=1+1e-4)
            if inside.any():hit|=inside;j=ids[k];looks.append((tex[j],kind[j],*col[j]))
        if not hit.all():why['edge or opening']+=1;continue
        L=np.array(looks)
        if len(set(L[:,0]))>1 or len(set(L[:,1]))>1 or np.ptp(L[:,2:],axis=0).max()>.09:why['window or sign']+=1;continue
        out.append((cx,cz,nx,nz,float(L[:,2:].mean()),int(L[0,0]),float(L[0,1])))
    return out,names,why

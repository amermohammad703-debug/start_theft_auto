import numpy as np,struct,sys
from PIL import Image
from scipy import ndimage
b=open('access.bin','rb').read()
nx,nz=struct.unpack_from('ii',b,0);x0,z0,c=struct.unpack_from('fff',b,8)
code=np.frombuffer(b,np.uint8,nx*nz,20).reshape(nz,nx);fl=np.frombuffer(b,np.float32,nx*nz,20+nx*nz).reshape(nz,nx)
boxes=[];walks=[];meshes=[];passages=[];counts=None;spawn=None
for l in open('access.txt'):
    k,*v=l.split()
    if k=='box':boxes.append(tuple(map(float,v)))
    elif k=='walk':walks.append(tuple(map(float,v)))
    elif k=='mesh':meshes.append(v[0])
    elif k=='passage':passages.append(tuple(map(float,v)))
    elif k=='counts':counts=list(map(int,v))
    elif k=='spawn':spawn=tuple(map(float,v))
free=(code&1)>0
lab,n=ndimage.label(free)
si,sj=int((spawn[0]-x0)/c),int((spawn[1]-z0)/c)
reach=lab==lab[sj,si]
# visible geometry: solid between knee and head, and ground
solid=np.zeros((nz,nx),bool);ground=np.zeros((nz,nx),bool)
for m in meshes:
    d=open(m,'rb').read();magic,nb=struct.unpack_from('II',d,0);o=8
    for _ in range(nb):
        tex,cnt=struct.unpack_from('II',d,o);o+=8
        v=np.frombuffer(d,np.float32,cnt*12,o).reshape(-1,12)[:,:3].reshape(-1,3,3);o+=cnt*48
        if not len(v):continue
        e=np.maximum.reduce([np.linalg.norm(v[:,1]-v[:,0],axis=1),np.linalg.norm(v[:,2]-v[:,0],axis=1),np.linalg.norm(v[:,2]-v[:,1],axis=1)])
        k=np.clip(np.ceil(e/.12),1,1200).astype(int)
        for kk in np.unique(k):
            t=v[k==kk]
            if kk>200: step=1
            r=np.arange(kk+1)/kk;a,bb=np.meshgrid(r,r);m_=a+bb<=1.0001;a=a[m_];bb=bb[m_]
            for s in range(0,len(t),max(1,400000//len(a))):
                tt=t[s:s+max(1,400000//len(a))]
                p=(tt[:,0,None,:]+a[None,:,None]*(tt[:,1]-tt[:,0])[:,None,:]+bb[None,:,None]*(tt[:,2]-tt[:,0])[:,None,:]).reshape(-1,3)
                i=((p[:,0]-x0)/c).astype(int);j=((p[:,2]-z0)/c).astype(int);ok=(i>=0)&(i<nx)&(j>=0)&(j<nz)
                i,j,y=i[ok],j[ok],p[ok,1];h=y-fl[j,i]
                s_=(h>.25)&(h<1.7);solid[j[s_],i[s_]]=True
                g_=np.abs(h)<.14;ground[j[g_],i[g_]]=True
np.savez_compressed('ras.npz',solid=solid,ground=ground,reach=reach)

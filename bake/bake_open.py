# Bake world/open.bin from an audit dump (access.bin + access.txt, made WITHOUT the file loaded).
import sys,struct
import numpy as np
from scipy import ndimage
exec(open('an.py').read().split("# visible geometry")[0])
z=np.load('ras.npz');solid=z['solid'];ground=z['ground']
parkFirst=counts[2]
def sol(x,zz):
    i=int((x-x0)/c);j=int((zz-z0)/c);return 0<=i<nx and 0<=j<nz and solid[j,i]
# 1. pull box faces back to the walls they stand for (awnings were solid down to the pavement)
trims=[];new=list(boxes)
for k in range(parkFirst):
    old=boxes[k];b=list(old)
    lx,ly,lz,hx,hy,hz=old
    if hx-lx<1.5 or hz-lz<1.5 or hy<1.2:continue
    for fix,a,e,axis,sg,idx in [(lx,lz,hz,0,1,0),(hx,lz,hz,0,-1,3),(lz,lx,hx,1,1,2),(hz,lx,hx,1,-1,5)]:
        d=[]
        for t in np.arange(a+.35,e-.35,.15):
            for off in np.arange(-.15,2.41,.15):
                p=(fix+sg*off,t) if axis==0 else (t,fix+sg*off)
                if sol(*p):d.append(off);break
            else:d.append(9)
        d=np.array(d)
        if len(d)<4 or (d<9).mean()<.7:continue
        inset=np.percentile(d[d<9],8)
        if inset>=.45:b[idx]=fix+sg*(inset-.05)
    if b!=list(old) and b[3]-b[0]>.2 and b[5]-b[2]>.2:trims.append((old,b));new[k]=tuple(b)
print('trimmed boxes',len(trims))
# 2. ground you can see with nothing standing on it, a body width from anything that does
gr=ndimage.binary_closing(ground,iterations=2)
r=2;yy,xx=np.mgrid[-r:r+1,-r:r+1];disk=(xx*xx+yy*yy)<=r*r+1
cliff=(ndimage.maximum_filter(fl,3)-ndimage.minimum_filter(fl,3))>.45
mask=gr&~ndimage.binary_dilation(solid,disk)&~cliff&((code&8)==0)
# 3. keep only what joins up with where he can already walk
blocked=np.zeros((nz,nx),bool);under=np.zeros((nz,nx),bool)
for bx in new:
    lx,ly,lz,hx,hy,hz=bx
    sj=slice(max(0,int((lz-.26-z0)/c)),max(0,int((hz+.26-z0)/c)+1));si_=slice(max(0,int((lx-.26-x0)/c)),max(0,int((hx+.26-x0)/c)+1))
    f=fl[sj,si_];blocked[sj,si_]|=~((hy<f+.15)|(ly>f+1.9))
walk=np.zeros((nz,nx),bool)
for a,b_,d,e in walks:
    walk[max(0,int((b_+.26-z0)/c)):max(0,int((e-.26-z0)/c)),max(0,int((a+.26-x0)/c)):max(0,int((d-.26-x0)/c))]=True
allow=(walk|mask|((code&1)>0))&~blocked&~cliff
lab,_=ndimage.label(allow)
si,sj=int((spawn[0]-x0)/c),int((spawn[1]-z0)/c)
mask&=ndimage.binary_dilation(lab==lab[sj,si],iterations=1)
with open(sys.argv[1],'wb') as o:
    o.write(b'OPN1'+struct.pack('iiifff',nx,nz,len(trims),x0,z0,c))
    for a,b_ in trims:o.write(struct.pack('12f',*a,*b_))
    o.write(np.packbits(mask.ravel(),bitorder='little').tobytes())
print('open m2',round(mask.sum()*c*c),'bytes',open(sys.argv[1],'rb').seek(0,2))

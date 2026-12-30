"""Marks where the ground underfoot is grass or bare earth, from the colours of the world meshes.
Writes ground_soft.hpp: one bit per half metre. usage: bake_ground.py ASSETS OUT"""
import sys,struct,glob,collections,numpy as np
A=sys.argv[1];CELL=.5;X0,Z0,X1,Z1=-68.,-182.,170.,150.
W,H=int((X1-X0)/CELL),int((Z1-Z0)/CELL)
ramps_x=[];ramps=[];flats=[]
for f in sorted(glob.glob(A+'/world/*.txt')):
    for l in open(f):
        p=l.split()
        if p and p[0] in('flat','ramp','ramp_x'):
            v=list(map(float,p[1:]))
            {'flat':flats,'ramp':ramps,'ramp_x':ramps_x}[p[0]].append(v)
gx=X0+(np.arange(W)+.5)*CELL;gz=Z0+(np.arange(H)+.5)*CELL
X,Z=np.meshgrid(gx,gz);G=np.full(X.shape,.088)
def inside(v):return (X>=v[0])&(X<=v[2])&(Z>=v[1])&(Z<=v[3])
for v in flats:G[inside(v)]=v[4]
for v in ramps:m=inside(v);G[m]=(v[4]+(v[5]-v[4])*(Z-v[1])/(v[3]-v[1]))[m]
for v in ramps_x:m=inside(v);G[m]=(v[4]+(v[5]-v[4])*(X-v[0])/(v[2]-v[0]))[m]
top=np.full(X.shape,-1e9);soft=np.zeros(X.shape,bool)
def kind(r,g,b):
    if g>r*1.08 and g>b*1.35:return 'grass'
    if r>g*1.11 and r>b*1.45 and r<.55 and g>r*.76:return 'earth'
    return None
tally=collections.Counter()
files=sorted(glob.glob(A+'/world/*.rwg'))+sorted(glob.glob(A+'/world/right/*.rwg'))
for f in files:
    d=open(f,'rb').read();magic,n=struct.unpack_from('<II',d);o=8
    for _ in range(n):
        tex,c=struct.unpack_from('<II',d,o);o+=8
        v=np.frombuffer(d,np.float32,c*12,o).reshape(c,12);o+=c*48
        T=v[:c//3*3].reshape(-1,3,12)
        T=T[(T[:,:,9].mean(1)>.9)]
        for t in T:
            x,y,z=t[:,0],t[:,1],t[:,2]
            i0=max(0,int((x.min()-X0)/CELL));i1=min(W,int((x.max()-X0)/CELL)+1)
            j0=max(0,int((z.min()-Z0)/CELL));j1=min(H,int((z.max()-Z0)/CELL)+1)
            if i1<=i0 or j1<=j0:continue
            px=X[j0:j1,i0:i1];pz=Z[j0:j1,i0:i1]
            den=(z[1]-z[2])*(x[0]-x[2])+(x[2]-x[1])*(z[0]-z[2])
            if abs(den)<1e-9:continue
            a=((z[1]-z[2])*(px-x[2])+(x[2]-x[1])*(pz-z[2]))/den
            b=((z[2]-z[0])*(px-x[2])+(x[0]-x[2])*(pz-z[2]))/den
            w=1-a-b;yy=a*y[0]+b*y[1]+w*y[2];g=G[j0:j1,i0:i1]
            hit=(a>=-1e-6)&(b>=-1e-6)&(w>=-1e-6)&(yy>g-.25)&(yy<g+.14)&(yy>=top[j0:j1,i0:i1]-1e-4)
            if not hit.any():continue
            col=t[:,5:8].mean(0);k=None if tex else kind(*col)
            sub=top[j0:j1,i0:i1];sub[hit]=yy[hit];s=soft[j0:j1,i0:i1];s[hit]=k is not None
            if k:tally[(f.split('/world/')[1],k,tuple(np.round(col,2)))]+=int(hit.sum())
bits=np.packbits(soft.reshape(-1),bitorder='little')
with open(sys.argv[2],'w') as o:
    o.write('// Baked by bake_ground.py: where grass or bare earth is underfoot, one bit per half metre.\n#pragma once\n#include <cstdint>\n')
    o.write(f'inline constexpr float softX0={X0}f,softZ0={Z0}f;inline constexpr int softW={W},softH={H};\n')
    o.write('inline constexpr uint8_t softGround[]={'+','.join(map(str,bits))+'};\n')
    o.write('inline bool onSoftGround(float x,float z){\n    const int i=int((x-softX0)*2.f),j=int((z-softZ0)*2.f);\n    if(x<softX0||z<softZ0||i>=softW||j>=softH)return false;\n    const int n=j*softW+i;return (softGround[n>>3]>>(n&7))&1;\n}\n')
by=collections.Counter()
for (f,k,c),n_ in tally.items():by[(f,k)]+=n_
print(soft.sum(),'cells');print(sorted(by.items(),key=lambda t:-t[1])[:25])
from PIL import Image
img=np.zeros((H,W,3),np.uint8);img[top>-1e8]=(110,110,110);img[soft]=(90,200,60);img[(X<-47.2)&(Z<56)]=(220,200,120)
Image.fromarray(img[::-1]).save('/tmp/surf/map.png')

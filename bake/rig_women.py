#!/usr/bin/env python3
"""Mark the arms in world/women.bin (kind 8.0..8.4 = arm weight) and write world/women.anim
(per woman: facing, free arm). Usage: rig_women.py ASSETS. Safe to re-run."""
import sys,struct,math
import numpy as np
from scipy.spatial import cKDTree
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent),'/tmp/bl']
import gen_women as g
path=sys.argv[1]+'/world/women.bin';d=bytearray(open(path,'rb').read())
styles=[0,1,2, 3,4, 5,6, 2,3,4, 7,8]
n=struct.unpack_from('I',d)[0];assert n==len(styles)
o=4;anim=bytearray(struct.pack('I',n))
body=np.unique(g.F)
for i,style in enumerate(styles):
    x,z=struct.unpack_from('ff',d,o);o+=8;lods=[]
    for lod in range(2):
        cnt=struct.unpack_from('I',d,o)[0];o+=4;parts=[]
        for k in range(cnt):
            tex,m=struct.unpack_from('II',d,o);o+=8
            parts.append((tex,o,np.frombuffer(d,np.float32,m*12,o).reshape(-1,12)));o+=m*48
        lods.append(parts)
    P,hip=g.pose(g.V,style);P=g.sway(P,hip)
    tree=cKDTree(P[body]);armw=g.armw[body]
    skin=np.concatenate([v[:,:3] for _,_,v in lods[0]])
    sample=skin[(skin[:,1]<1.55)&(skin[:,1]>.2)][::17].astype(float)
    def local(p,a):
        c,s=math.cos(a),math.sin(a);dx,dz=p[:,0]-x,p[:,2]-z
        return np.stack([dx*c-dz*s,p[:,1]-.09,dx*s+dz*c],1)
    score=lambda a:float(np.minimum(tree.query(local(sample,a))[0],.08).mean())
    best=min(np.arange(0,2*math.pi,math.radians(3)),key=score)
    best=min(best+np.radians(np.arange(-3,3.1,.25)),key=score)
    side=-hip      # the arm that is not on her hip
    for parts in lods:
        for tex,off,view in parts:
            v=view.copy();q=local(v[:,:3].astype(float),best)
            dist,j=tree.query(q)
            a=np.clip((armw[j]-.25)/.5,0,1)*(dist<.045)
            a*=(q[:,1]<1.50)&((np.abs(q[:,0])>.13)|(q[:,1]<1.2))&(tex==g.FACE)   # arms are bare skin; never drag cloth along
            old=v[:,11];body_=(np.abs(old-8)<.45)
            v[body_,11]=8+.4*a[body_]
            d[off:off+v.nbytes]=v.tobytes()
    anim+=struct.pack('ff',best,side)
    print(i,'style',style,'facing',round(float(best),2),'fit',round(score(best),4),'arm verts',int((np.concatenate([v[:,11] for _,_,v in [(t,o_,np.frombuffer(d,np.float32,len(vv)*12,o_).reshape(-1,12)) for t,o_,vv in lods[0]]])>8.2).sum()),'side',side)
assert o==len(d)
open(path,'wb').write(d);open(sys.argv[1]+'/world/women.anim','wb').write(anim)

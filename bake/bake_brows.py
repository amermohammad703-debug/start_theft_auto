# Paints each character's eyebrow hairs softly into its skin texture; the flat brow cards are then not drawn
# (the renderer has no alpha blending for them, so they showed as solid black strips).
import struct,os,shutil,numpy as np
from PIL import Image
A='/tmp/salt-android/assets-next'
def load(f):
    d=open(f'{A}/{f}.rwg','rb').read();_,nb=struct.unpack_from('II',d,0);o=8;out=[]
    for _ in range(nb):
        t,c=struct.unpack_from('II',d,o);o+=8;out.append((t,np.frombuffer(d,np.float32,c*12,o).reshape(-1,3,12)));o+=c*48
    return out
for name in ['peter_idle','market_walker']+['market_walker_'+s for s in 'foundry freight lantern north second west'.split()]:
    m=load(name);skin,brow=m[0],m[5];sn,bn=skin[0],brow[0];src=f'browsrc/tex_{sn}.png'
    if not os.path.exists(src):shutil.copy(f'{A}/tex_{sn}.png',src)
    S=Image.open(src);mode=S.mode;S=np.array(S.convert('RGB')).astype(np.float32);H,W,_=S.shape
    B=np.array(Image.open(f'{A}/tex_{bn}.png').convert('RGBA')).astype(np.float32)/255;bh,bw,_=B.shape
    # soften: average the hair coverage over a small neighbourhood so single strands do not alias
    al=np.array(Image.fromarray((B[...,3]*255).astype(np.uint8)).resize((bw//4,bh//4),Image.BOX).resize((bw,bh),Image.BILINEAR)).astype(np.float32)/255
    bt=brow[1];lo=bt[:,:,:3].reshape(-1,3).min(0)-.01;hi=bt[:,:,:3].reshape(-1,3).max(0)+.01
    cover=np.zeros((H,W),np.float32)
    for tri in skin[1]:
        p=tri[:,:3]
        if (p.max(0)<lo).any() or (p.min(0)>hi).any():continue
        uv=tri[:,3:5]*(W,H);x0,y0=np.floor(uv.min(0)).astype(int)-1;x1,y1=np.ceil(uv.max(0)).astype(int)+1
        xs,ys=np.meshgrid(np.arange(max(x0,0),min(x1,W)),np.arange(max(y0,0),min(y1,H)))
        a,b,c=uv;T=np.array([b-a,c-a]).T
        if abs(np.linalg.det(T))<1e-9:continue
        l=np.linalg.inv(T)@np.stack([xs.ravel()+.5-a[0],ys.ravel()+.5-a[1]])
        ok=(l[0]>-.03)&(l[1]>-.03)&(l.sum(0)<1.03)
        if not ok.any():continue
        l=l[:,ok];tx,ty=xs.ravel()[ok],ys.ravel()[ok];P=p[0]+l[0][:,None]*(p[1]-p[0])+l[1][:,None]*(p[2]-p[0])
        for q in bt:
            a3,b3,c3=q[:,:2];M=np.array([b3-a3,c3-a3]).T
            if abs(np.linalg.det(M))<1e-12:continue
            k=np.linalg.inv(M)@(P[:,:2]-a3).T
            hit=(k[0]>=-.01)&(k[1]>=-.01)&(k.sum(0)<=1.01)&(np.abs(P[:,2]-q[:,2].mean())<.03)
            if not hit.any():continue
            u=q[0,3:5]+k[0,hit][:,None]*(q[1,3:5]-q[0,3:5])+k[1,hit][:,None]*(q[2,3:5]-q[0,3:5])
            v=al[np.clip((u[:,1]*bh).astype(int),0,bh-1),np.clip((u[:,0]*bw).astype(int),0,bw-1)]
            np.maximum.at(cover,(ty[hit],tx[hit]),v)
    k=np.clip(cover*1.25,0,.72)[...,None]
    out=S*(1-k)+S*np.array((.30,.24,.21),np.float32)*k
    Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(f'{A}/tex_{sn}.png')
    print(name,sn,bn,W,int((cover>.1).sum()))

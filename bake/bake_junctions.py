#!/usr/bin/env python3
"""Run after bake_cut.py: tidy every junction on the outer island (see the rule below). Edits world/island.rwg in place
and records its new hash, so a later bake_cut still starts from the untouched original."""
import hashlib,json,math,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
A=Path(sys.argv[1]);root=A/'world'
cut=(here/'bake_cut.py').read_text();src=(here/'bake_islands.py').read_text()
def part(text,a,b):exec(text[text.index(a):text.index(b)],globals())
part(src,'def load(p):','# ---- the Corniche no longer')
G=json.loads((here/'island_geom.json').read_text())
part(cut,'def spline(p,n=16):','def dmed')
paths=json.loads((A/'street_paths.json').read_text())
YEL=(.92,.74,.20);WHITE=(.86,.86,.82);PAVE=(.60,.57,.50)
magic,out=load(root/'island.rwg')
# ---- junctions, one rule for every road on the outer island: the lesser road's paint and pavement stop where
# the bigger road's asphalt begins (side street < 2+2 < highway; of two equals, the one that ends there)
_R=[([tuple(q) for q in r],6.6,2,(.2,3.2)) for r in list(G['roads'])+MED]+[([tuple(q) for q in r],3.,1,(0.,)) for r in paths]
_R+=[([tuple(q) for q in G['ring']],10.,3,(.2,3.35,6.6,9.5))]
_cells={}
for k,r in enumerate(_R):
    for a_,b_ in zip(r[0],r[0][1:]):
        for i in range(int((min(a_[0],b_[0])-15)//8),int((max(a_[0],b_[0])+15)//8)+1):
            for j in range(int((min(a_[1],b_[1])-15)//8),int((max(a_[1],b_[1])+15)//8)+1):_cells.setdefault((i,j),[]).append((k,a_,b_))
def _near(x,z):   # {road: (distance, distance to that road's nearer end)} for roads within reach
    best={}
    for k,a_,b_ in _cells.get((int(x//8),int(z//8)),()):
        dx,dz=b_[0]-a_[0],b_[1]-a_[1];t=((x-a_[0])*dx+(z-a_[1])*dz)/(dx*dx+dz*dz or 1.);t=0. if t<0 else 1. if t>1 else t
        d=math.hypot(x-a_[0]-dx*t,z-a_[1]-dz*t)
        if d<best.get(k,99.):best[k]=d
    return best
def _end(k,x,z):p=_R[k][0];return min(math.dist((x,z),p[0]),math.dist((x,z),p[-1]))
def _cull(tr,gone,step=.5):
    """the parts of a face that stay: cut finely only along the boundary, so triangle counts stay low.
    Returns (vertices, whether anything was taken away)."""
    e=max(range(3),key=lambda i:math.dist((tr[i][0],tr[i][2]),(tr[(i+1)%3][0],tr[(i+1)%3][2])))
    a_,b_,c_=tr[e],tr[(e+1)%3],tr[(e+2)%3];l=math.dist((a_[0],a_[2]),(b_[0],b_[2]))
    flags=[gone(p[0],p[2]) for p in tr]+[gone(sum(p[0] for p in tr)/3,sum(p[2] for p in tr)/3)]
    if l<=step:return ([],True) if flags[3] else (list(tr),False)
    if l<=2.5 and all(flags):return [],True
    if l<=2.5 and not any(flags):return list(tr),False
    m_=[(u+v)/2 for u,v in zip(a_,b_)];m_[11]=a_[11]
    p,cp=_cull([a_,m_,c_],gone,step);q,cq=_cull([m_,b_,c_],gone,step)
    return (p+q,True) if cp or cq else (list(tr),False)
def _is(col,ref):return max(abs(u-v) for u,v in zip(col,ref))<.006
_cut=0
for _t,v in out.items():
    o=[]
    for i in range(0,len(v),3):
        tr=v[i:i+3];col=tr[0][5:8];flat=max(p[1] for p in tr)<.05 and tr[0][11]==2. and max(math.dist(tr[k],tr[k-1]) for k in range(3))<32.
        pave=flat and _is(col,PAVE);paint=flat and (_is(col,YEL) or _is(col,WHITE))
        if not(pave or paint):o+=tr;continue
        cx=sum(p[0] for p in tr)/3;cz=sum(p[2] for p in tr)/3
        ds=_near(cx,cz)
        if sum(d<_R[k][1]+4 for k,d in ds.items())<(2 if paint else 1):o+=tr;continue
        pown=None
        if pave:   # the road this pavement belongs to: its corners sit on that road's pavement edges
            vs=[_near(p[0],p[2]) for p in tr]
            pown=min(ds,key=lambda k:sum(min(abs(w.get(k,99.)-f) for f in {3:(13.,),2:(8.6,),1:(3.,4.4)}[_R[k][2]]) for w in vs))
        if paint:   # the road this paint belongs to: the one it sits on at one of its own line offsets
            own=min(ds,key=lambda k:min(abs(ds[k]-f) for f in _R[k][3]));rank=_R[own][2]
            def gone(x,z):
                return any(k!=own and d<_R[k][1]-.05 and (_R[k][2]>rank or (_R[k][2]==rank and _end(k,x,z)>_end(own,x,z))) for k,d in _near(x,z).items())
        else:
            def gone(x,z):return any(k!=pown and d<_R[k][1]-.05 for k,d in _near(x,z).items())
        kept,changed=_cull(tr,gone)
        if changed:_cut+=1
        o+=kept
    v[:]=o
print('junction paint and pavement cleared',_cut)
save(root/'island.rwg',magic,out)
STATE=root/'pre_cut'/'state.json';state=json.loads(STATE.read_text());state['island.rwg']=hashlib.md5((root/'island.rwg').read_bytes()).hexdigest();STATE.write_text(json.dumps(state))

#!/usr/bin/env python3
"""The 2+2 main road to Foundry East (the south-shore highway of the earlier plan is replaced by bake_island.py).
bake_south.py ASSETS writes world/south.rwg and south.txt, and opens the old south barrier of the shore
road in seafront.rwg/txt. Run after bake_highway.py, bake_east.py and bake_dense.py. Safe to run again."""
import math,random,struct,sys
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here/'bake_islands.py').read_text();east=(here/'bake_east.py').read_text()
A=Path(sys.argv[1]);root=A/'world'
def part(text,a,b):exec(text[text.index(a):text.index(b)],globals())
part(src,'def load(p):','# ---- the Corniche no longer')
part(src,'rng=random.Random(2029)',"# ---- the islands' coasts")
def H(z):return .012
part(east,'def ribbon(pts,o0,o1','for n,r in enumerate(ROADS):')
part(east,'def palm(px,pz,s,rot):','def clear(x,z,r):')
# the shore road's old south barrier goes
magic,sea=load(root/'seafront.rwg')
def barrier(f):return all(-56.5<=v[0]<=-29 and -182.3<=v[2]<=-181.7 and -.05<=v[1]<=.9 for v in f)
for t,vs in list(sea.items()):sea[t]=[v for i in range(0,len(vs),3) if not barrier(vs[i:i+3]) for v in vs[i:i+3]]
save(root/'seafront.rwg',magic,sea)
keep=[l for l in (root/'seafront.txt').read_text().split('\n') if not (l.startswith('block') and l.split()[3]=='-182.3' and l.split()[6]=='-181.7')]
(root/'seafront.txt').write_text('\n'.join(keep))
# ---- the older sheds and buildings standing where the main road goes (approved removals)
import shutil
pre=root/'pre_south';pre.mkdir(exist_ok=True)
def in_way(x0,x1,z0,z1):return 102.9<(x0+x1)/2<115.9 and z0<-14 and z1>-188 and x1-x0<25 and z1-z0<25
if '# south' not in (root/'layout.txt').read_text():
    for n in ('layout.txt','backlots.rwg','freight_road.rwg'):shutil.copy(root/n,pre/n)
for name in ('backlots.rwg','freight_road.rwg'):
    m_,batches=load(pre/name);tris=[(t,v[i:i+3]) for t,v in batches.items() for i in range(0,len(v),3)]
    parent=list(range(len(tris)));at={}
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,(t,f) in enumerate(tris):
        for q in f:
            k=(round(q[0]*50),round(q[1]*50),round(q[2]*50))
            if k in at:parent[find(i)]=find(at[k])
            else:at[k]=i
    groups={}
    for i in range(len(tris)):groups.setdefault(find(i),[]).append(i)
    gone=set()
    for g in groups.values():
        q=[v for i in g for v in tris[i][1]]
        if max(v[1] for v in q)>.1 and in_way(min(v[0] for v in q),max(v[0] for v in q),min(v[2] for v in q),max(v[2] for v in q)):gone.update(g)
    kept={}
    for i,(t,f) in enumerate(tris):
        if i not in gone:kept.setdefault(t,[]).extend(f)
    save(root/name,m_,kept);print(name,'removed triangles',len(gone))
def blocked(l):
    p=l.split()
    if not p or p[0]!='block':return False
    x0,y0,z0,x1,y1,z1=map(float,p[1:7]);return y0<1.5 and in_way(x0,x1,z0,z1)
for n,source in (('layout.txt',pre/'layout.txt'),('seafront.txt',root/'seafront.txt')):
    lines_=source.read_text().rstrip('\n').split('\n')
    keep_=[l for l in lines_ if not blocked(l) and l!='# south'];print(n,'blocks removed',sum(map(blocked,lines_)))
    (root/n).write_text('\n'.join(keep_+(['# south'] if n=='layout.txt' else []))+'\n')
# ---- the three women waiting where the road now runs step back to the cafe side
if not (pre/'women.bin').exists():shutil.copy(root/'women.bin',pre/'women.bin')
d=bytearray((pre/'women.bin').read_bytes());o=4;moved=[]
for i in range(struct.unpack_from('<I',d,0)[0]):
    x,z=struct.unpack_from('<ff',d,o);at_=o;o+=8
    shift=None
    if in_way(x-.2,x+.2,z-.2,z+.2):shift=(117.4-x,-45.+1.15*len(moved)-z);moved.append((x+shift[0],z+shift[1]));struct.pack_into('<ff',d,at_,*moved[-1])
    for lod in range(2):
        n_=struct.unpack_from('<I',d,o)[0];o+=4
        for k in range(n_):
            c=struct.unpack_from('<II',d,o)[1];o+=8
            if shift:
                for j in range(c):
                    vx,vy,vz=struct.unpack_from('<3f',d,o+48*j);struct.pack_into('<3f',d,o+48*j,vx+shift[0],vy,vz+shift[1])
            o+=48*c
(root/'women.bin').write_bytes(d);print('women moved off the road',len(moved))
with open(root/'layout.txt','a') as f:
    for x,z in moved:f.write('block %g 0 %g %g 1.8 %g\n'%(x-.2,z-.2,x+.2,z+.2))
YEL=(.92,.74,.20);WHITE=(.86,.86,.82);PAVE=(.60,.57,.50)
# ---- the 2+2 main road
X=109.4
main=[(X,-189.+i*5) for i in range(36)]   # to z=-14
ribbon(main,-6.6,6.6,.018,ASPHALT,1.,1)
for o in (-.2,.2):ribbon(main,o-.07,o+.07,.026,YEL)
for o in (-6.2,6.2):ribbon(main,o-.06,o+.06,.026,WHITE)
for o in (-3.2,3.2):ribbon(main,o-.07,o+.07,.026,WHITE,dash=True)
# ---- the barrier at its Foundry East end
for k in range(7):
    x=103.0+k*1.9
    box(x,0,-13.6,x+1.7,.85,-13.1,(.80,.78,.72) if k%2 else (.62,.20,.15),4.)
block(102.9,0,-13.7,116.2,1.2,-13.0)
head=['mesh south.rwg','walk 102.8 -188 116.2 -13.6','drive 102.9 -190 115.9 -14','flat 102.9 -188 115.9 -14 0.012']
save(root/'south.rwg',load(root/'seafront.rwg')[0],out)
(root/'south.txt').write_text('\n'.join(head+rows+lamps)+'\n')
print('south triangles',sum(map(len,out.values()))//3,'blocks',sum(r.startswith('block') for r in rows),'lamps',len(lamps))

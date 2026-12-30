#!/usr/bin/env python3
"""The shore road becomes the approved highway: three lanes each way (two moving, the kerb lane for stopping),
flat, no raised divider. The promenade moves ten metres seaward and the sand narrows; the sea and every
building stay put. bake_highway.py ASSETS rewrites world/seafront.rwg and seafront.txt, keeping the
untouched pair in world/pre_highway/. Run after the other seafront bakes. Safe to run again."""
import shutil,struct,sys
from pathlib import Path
root=Path(sys.argv[1])/'world';pre=root/'pre_highway';pre.mkdir(exist_ok=True)
if '# highway' not in (root/'seafront.txt').read_text():
    for n in ('seafront.rwg','seafront.txt'):shutil.copy(root/n,pre/n)
b=(pre/'seafront.rwg').read_bytes();magic,n=struct.unpack_from('<II',b);o=8;batches={}
for _ in range(n):
    t,c=struct.unpack_from('<II',b,o);o+=8
    batches.setdefault(t,[]).extend(list(struct.unpack_from('<12f',b,o+48*k)) for k in range(c));o+=48*c
Z0,Z1=-182.,56.
def beach(x):return -68+(x+68)*12/22 if -68<x<-46.25 else x-10 if -46.25<=x else x
tris=[(t,v[i:i+3]) for t,v in batches.items() for i in range(0,len(v),3)]
todo=[];out={}
def inz(z):return Z0-4<z<Z1+4
for t,f in tris:
    xs=[q[0] for q in f];zs=[q[2] for q in f];ys=[q[1] for q in f];kind=f[0][11];cz=sum(zs)/3
    if inz(cz) and max(ys)<=.02 and min(xs)>-35.2 and max(xs)<-34.8:continue   # the old dashed centre line
    if kind==31:   # sand narrows along its whole length
        for q in f:
            if q[0]>-68:q[0]=beach(q[0])
    elif not inz(cz) or min(xs)>-35.5 or kind==30:pass
    elif max(ys)<=.02 and min(ys)>=0:
        # road surface and paint: stretch
        for q in f:
            if q[0]<=-39.3:q[0]-=10
    else:todo.append(f)
    out.setdefault(t,[]).extend(f)
# whole objects move together, so an umbrella or a palm keeps its shape
parent=list(range(len(todo)));at={}
def find(i):
    while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
    return i
for i,f in enumerate(todo):
    for q in f:
        k=(round(q[0]*50),round(q[1]*50),round(q[2]*50))
        if k in at:parent[find(i)]=find(at[k])
        else:at[k]=i
groups={}
for i in range(len(todo)):groups.setdefault(find(i),[]).extend(todo[i])
def move(cx):return beach(cx)-cx if -68<cx<-46.5 else -10. if -46.5<=cx<-37.5 else 0.
for g in groups.values():
    cx=(min(q[0] for q in g)+max(q[0] for q in g))/2;d=move(cx)
    for q in g:q[0]+=d
def quad(x0,z0,x1,z1,y,col,kind=2.,tex=0):
    p=[(x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)]
    for i in (0,1,2,0,2,3):out.setdefault(tex,[]).append([*p[i],p[i][0]*.29,p[i][2]*.29,*col,0,1,0,kind])
def box(x0,y0,z0,x1,y1,z1,col):
    c=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    for ids,nm in (((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))):
        a,b_,d,e=(c[i] for i in ids)
        for q in (a,b_,d,a,d,e):out.setdefault(0,[]).append([*q,0,0,*col,*nm,4.])
# markings: flat double line in the middle, dashed lane lines
for dx in (-.2,.2):quad(-40+dx-.07,Z0,-40+dx+.07,Z1,.017,(.92,.74,.20))
for dx in (-6.6,-3.35,3.35,6.6):
    z=Z0+2
    while z<Z1-3:
        quad(-40+dx-.07,z,-40+dx+.07,z+2.4,.017,(.86,.86,.82));z+=7.
new=[]
for z in (Z0,):
    for x in range(-50,-40,2):box(x+.1,0,z-.25,x+1.9,.85,z+.25,(.80,.78,.72) if (x//2)%2 else (.62,.20,.15))
    new.append('block -50 0 %g -40 1.2 %g'%(z-.3,z+.3))
d=bytearray(struct.pack('<II',magic,len(out)))
for t,v in out.items():
    d+=struct.pack('<II',t,len(v))
    for q in v:d+=struct.pack('<12f',*q)
(root/'seafront.rwg').write_bytes(d)
rows=[]
for line in (pre/'seafront.txt').read_text().rstrip('\n').split('\n'):
    p=line.split()
    if p and p[0] in ('block','walk','drive','flat','ramp_x','district'):
        ix=(1,4) if p[0]=='block' else (1,3)
        x0,x1=float(p[ix[0]]),float(p[ix[1]]);zz=(float(p[3 if p[0]=='block' else 2]),float(p[6 if p[0]=='block' else 4]))
        if x0<-35.5 and inz(sum(zz)/2):
            if p[0]=='block':
                d_=move((x0+x1)/2);x0+=d_;x1+=d_
            elif p[0]=='district':x0=beach(x0);x1=beach(x1) if x1<-37.5 else x1
            elif p[0]=='walk' and x1<-45:x1=beach(x1)
            elif p[0]=='ramp_x' and x1<=-46:x0,x1=beach(x0) if x0>-68 else x0,beach(x1)
            elif p[0]=='flat' and x1<=-39.5:x0-=10;x1-=10
            else:
                if x0<=-39.3:x0-=10
            p[ix[0]],p[ix[1]]='%g'%x0,'%g'%x1
    elif p and p[0]=='sidewalk_loop' and float(p[3])<-37.5:
        d_=move((float(p[1])+float(p[3]))/2);p[1],p[3]='%g'%(float(p[1])+d_),'%g'%(float(p[3])+d_)
    elif p and p[0]=='lamp' and -46.5<=float(p[1])<-37.5:p[1]='%g'%(float(p[1])-10)
    elif p and p[0]=='parked_sedan' and float(p[2])<-37.5:p[2]='%g'%(float(p[2])-10)
    rows.append(' '.join(p))
(root/'seafront.txt').write_text('\n'.join(rows+['# highway']+new)+'\n')
print('triangles',sum(map(len,out.values()))//3,'objects',len(groups))

# ---- and on up Harbor Hill: the same width to the top of the climb
if '# highway' not in (root/'hills.txt').read_text():
    for n in ('hills.rwg','hills.txt'):shutil.copy(root/n,pre/n)
b=(pre/'hills.rwg').read_bytes();magic,n=struct.unpack_from('<II',b);o=8;out={};todo=[]
def height(z):return .012+(5.5-.012)*min(1,max(0,(z-56)/44))
for _ in range(n):
    t,c=struct.unpack_from('<II',b,o);o+=8
    for i in range(0,c,3):
        f=[list(struct.unpack_from('<12f',b,o+48*(i+k))) for k in range(3)]
        cz=sum(q[2] for q in f)/3;xs=[q[0] for q in f]
        if 55.9<cz<108 and min(xs)>-35.2 and max(xs)<-34.8 and f[0][11]==2 and max(q[1] for q in f)<=height(cz)+.1:continue
        if f[0][11]==31:
            for q in f:
                if q[0]>-68:q[0]=beach(q[0])
        elif 55.9<cz<140 and min(xs)<-35.5 and f[0][11]!=30:todo.append(f)
        out.setdefault(t,[]).extend(f)
    o+=48*c
parent=list(range(len(todo)));at={}
for i,f in enumerate(todo):
    for q in f:
        k=(round(q[0]*50),round(q[1]*50),round(q[2]*50))
        if k in at:parent[find(i)]=find(at[k])
        else:at[k]=i
groups={}
for i in range(len(todo)):groups.setdefault(find(i),[]).extend(todo[i])
for g in groups.values():
    whole=max(q[0] for q in g)<-35.5
    for q in g:
        if whole or q[0]<=-39.3:q[0]-=10
def slope(x,z0,z1,w,col):
    y0,y1=height(z0)+.025,height(z1)+.025
    p=[(x-w,y0,z0),(x-w,y1,z1),(x+w,y1,z1),(x+w,y0,z0)]
    for i in (0,1,2,0,2,3):out.setdefault(0,[]).append([*p[i],p[i][0]*.29,p[i][2]*.29,*col,0,1,0,2.])
z=56.
while z<106.5:
    for dx in (-.2,.2):slope(-40+dx,z,min(z+2,106.8),.07,(.92,.74,.20))
    z+=2.
for dx in (-6.6,-3.35,3.35,6.6):
    z=58.
    while z<104:slope(-40+dx,z,z+2.4,.07,(.86,.86,.82));z+=7.
d=bytearray(struct.pack('<II',magic,len(out)))
for t,v in out.items():
    d+=struct.pack('<II',t,len(v))
    for q in v:d+=struct.pack('<12f',*q)
(root/'hills.rwg').write_bytes(d)
rows=[]
for line in (pre/'hills.txt').read_text().rstrip('\n').split('\n'):
    p=line.split()
    if p and p[0] in ('block','walk','drive','flat','ramps','district'):
        ix=(1,4) if p[0]=='block' else (1,3)
        x0,x1=float(p[ix[0]]),float(p[ix[1]])
        if x1<-35.5:x0-=10;x1-=10
        elif x0<=-39.3:x0-=10
        p[ix[0]],p[ix[1]]='%g'%x0,'%g'%x1
    elif p and p[0]=='lamp' and float(p[1])<-35.5:p[1]='%g'%(float(p[1])-10)
    elif p and p[0]=='sidewalk_loop' and float(p[3])<-35.5:p[1],p[3]='%g'%(float(p[1])-10),'%g'%(float(p[3])-10)
    rows.append(' '.join(p))
(root/'hills.txt').write_text('\n'.join(rows+['# highway'])+'\n')
print('hill triangles',sum(map(len,out.values()))//3)

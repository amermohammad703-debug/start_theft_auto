#!/usr/bin/env python3
"""Move the two protruding interior door caps under the sedan's original window edges."""
from array import array
from pathlib import Path
from sys import argv
from rebuild_geometry import Mesh, read,write

src,dst=map(Path,argv[1:]);assert src.resolve()!=dst.resolve()
b=read(src);data=b[0];out=array('f'); counts={'lining':0,'molding':0,'duplicate_handle':0,'lower_frame':0,'pillars':0}; glass_rows=[]

def close(col,tgt):return all(abs(a-b)<.002 for a,b in zip(col,tgt))

def scale_lining(v):
    sg=-1 if v[0]<0 else 1
    v[0]=sg*(abs(v[0])-.068)
    v[1]=.929+(v[1]-1.002)*.44
    v[2]=-.475+(v[2]+.475)*.892
    return v

for i in range(0,len(data),36):
    rows=[data[j:j+12] for j in range(i,i+36,12)]
    kind=rows[0][11]; col=rows[0][5:8]
    ax=[abs(v[0]) for v in rows]; yy=[v[1] for v in rows]; zz=[v[2] for v in rows]
    if kind==7 and min(ax)>.763 and max(ax)<.867 and min(yy)>.998 and max(yy)<1.112 and min(zz)>-1.427 and max(zz)<.437 and close(col,(.071,.078,.075)):
        counts['lining']+=1;rows=list(map(scale_lining,rows))
    if kind==7 and min(ax)>.879 and max(ax)<.894 and min(yy)>.968 and max(yy)<1.0 and max(zz)-min(zz)>2.11 and close(col,(.529,.553,.553)):
        counts['molding']+=1;continue
    if kind==7 and min(ax)>.997 and min(yy)>.762 and max(yy)<.808 and close(col,(.44,.46,.445)) and all(abs(v[2]+.48)<.08 or abs(v[2]-.38)<.08 for v in rows):
        counts['duplicate_handle']+=1;continue
    if kind==5: glass_rows.extend(tuple(v[:3]) for v in rows)
    if kind==7 and min(yy)>.960 and max(yy)>1.400 and min(ax)>.615 and close(col,(.047,.051,.059)) and (abs(rows[0][8])>.88 or abs(rows[0][10])>.60):
        if (min(zz)> .335 and max(zz)>.763) or (max(zz)<-.845 and min(zz)<-1.32):
            counts['pillars']+=1
            for v in rows:v[5:8]=array('f',(.585,.502,.352));v[11]=4.
    if kind==7 and min(ax)>.857 and max(ax)<.894 and min(yy)>.959 and max(yy)<1.042 and close(col,(.047,.051,.059)) and max(zz)-min(zz)>1.88:
        counts['lower_frame']+=1
        # Keep the connected outer window perimeter but tone its broad face to the body-side satin.
        for v in rows:v[5:8]=array('f',(.160,.154,.133))
    for v in rows:out.extend(v)
assert counts=={'lining':24,'molding':4,'duplicate_handle':48,'lower_frame':4,'pillars':12},counts
b[0]=out;m=Mesh(b)
# A very narrow standing seam follows the lower sheet-metal rail. It has a dark rubber crown,
# but its outer edge ends at the car's original 0.89 m window perimeter, not outside it.
for s in (-1,1):
    sections=[(-1.346,.880,1.000),(-1.208,.876,1.009),(-.320,.873,1.003),(.437,.878,.995),(.771,.882,.989),(.908,.883,.982)]
    for a,z in zip(sections,sections[1:]):
        def v(p,inside,raised):return (s*(p[1]+inside),p[2]+raised,p[0])
        m.quad([v(a,-.008,.006),v(z,-.008,.006),v(z,.001,.002),v(a,.001,.002)],(.073,.078,.075),7,(0,1,0))
        m.quad([v(a,.001,.002),v(z,.001,.002),v(z,.002,-.004),v(a,.002,-.004)],(.083,.084,.079),7,(s,0,0))
# Fit matte rubber around the windshield and rear glass over the painted pillars.
# Boundary edge counts remove the internal diagonal in both triangulated panes.
assert len(glass_rows)==36
panes=[glass_rows[i:i+6] for i in range(0,len(glass_rows),6)]
screens=[s for s in panes if max(v[0] for v in s)-min(v[0] for v in s)>1.2]
assert len(screens)==2,screens
for screen in screens:
    points=tuple(set(screen)); assert len(points)==4
    center=tuple(sum(v[i] for v in points)/4 for i in range(3)); is_front=center[2]>0
    norm=(0,.758,.652 if is_front else -.652)
    edges={}
    for tri in (screen[:3],screen[3:]):
        for j in range(3):
            edge=tuple(sorted((tri[j],tri[(j+1)%3])));edges[edge]=edges.get(edge,0)+1
    # A fine border slightly overlaps the transparency seam, not the central view.
    def v(p,k): return tuple(p[i]+(center[i]-p[i])*k+norm[i]*.007 for i in range(3))
    for (a,z),n in edges.items():
        if n==1:m.quad([v(a,.009),v(z,.009),v(z,.049),v(a,.049)],(.105,.107,.101),6,norm)
print('Refit',counts,'sedan mesh triangles',write(dst,b))

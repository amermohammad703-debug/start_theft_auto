#!/usr/bin/env python3
"""Original librw-only mesh conversion. Reads the immutable lighting export; no Godot writes."""
from array import array
from collections import defaultdict
from itertools import product
from math import sin, cos, pi, exp, sqrt
from pathlib import Path
import argparse, struct, sys

MAGIC=0x32574752

def norm(q):
    d=sqrt(sum(a*a for a in q)) or 1
    return tuple(a/d for a in q)

def read(p):
    src=p.read_bytes(); magic,n=struct.unpack_from('<2I',src); assert magic==MAGIC
    out={}; offset=8
    for _ in range(n):
        k,c=struct.unpack_from('<2I',src,offset); offset+=8; a=array('f'); a.frombytes(src[offset:offset+c*48]); offset+=c*48
        if sys.byteorder!='little': a.byteswap()
        out[k]=a
    assert offset==len(src)
    return out

def write(p,batches):
    with p.open('wb') as f:
        f.write(struct.pack('<2I',MAGIC,len(batches)))
        for k,v in batches.items():
            assert len(v)%36==0
            f.write(struct.pack('<2I',k,len(v)//12)); a=array('f',v)
            if sys.byteorder!='little': a.byteswap()
            f.write(a.tobytes())
    return sum(len(a)//36 for a in batches.values())

class Mesh:
    def __init__(self,batches): self.b=batches;self.dst=batches.setdefault(0,array('f'))
    @staticmethod
    def rows(p,uv,c,n,k): return [*p,*uv,*c,*n,k]
    def quad(self,p,c,k=2,n=None,uv=((0,0),(1,0),(1,1),(0,1)),dst=None):
        if n is None:
            a,b=(tuple(p[i][j]-p[0][j] for j in range(3)) for i in (1,2)); n=norm((a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]))
        # GL draws both windings. Explicit outward normals are used for every authored face.
        dst=self.dst if dst is None else dst
        for i in (0,1,2,0,2,3): dst.extend(self.rows(p[i],uv[i],c,n,k))
    def box(self,p,size,c,k=2):
        pts=[tuple(a+b*d*.5 for a,b,d in zip(p,size,sign)) for sign in product((-1,1),repeat=3)]
        for ids,n in [((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))]: self.quad([pts[i] for i in ids],c,k,n)

SAND=(.64,.55,.43); STONE=(.62,.57,.49); SLATE=(.19,.225,.22); DARK=(.235,.23,.195); IRON=(.28,.31,.30); BRICK=(.40,.285,.224); PAPER=(.61,.55,.418)

# In UV pixel space preserve the existing fictional names and glazing graphics. The original
# painted shop panel is split, and windows and doors are moved inward relative to stone
# jambs (jambs advance on the solid existing wall so collision need not move).
def facade(m,dst,raw,idx):
    lo,hi=min(raw[2:72:12]),max(raw[2:72:12]); bot,top=min(raw[1:72:12]),max(raw[1:72:12]); x=raw[0]; s=1 if x<16 else -1
    h=top-bot; wide=hi-lo; fx=x-.016*s; zmid=(lo+hi)*.5
    v=int(round((10.40-zmid-(1.15 if s<0 else 0.))/13.3)); typ=(v+(2 if s<0 else 0))%4
    wall=[(1.0,.89,.77),(.93,1.01,1.04),(.91,.84,.80),(1.04,1.02,.91)][typ]
    trim=[(.53,.39,.291),(.52,.53,.47),(.57,.45,.35),(.68,.615,.51)][typ]
    def z(u): return hi-u/768*wide if s>0 else lo+u/768*wide
    def y(v): return top-v/512*h
    def face(u0,v0,u1,v1,depth,tint,kind=3):
        pos=[(x+s*depth,y(v),z(u)) for u,v in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]]
        m.quad(pos,tint,kind,(s,0,0),[(u/768,v/512) for u,v in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]],dst)
    # Main elevation steps outward; signs keep their own flat panels. Recesses stay near the original plane.
    rows=[]
    for base in (50,137): rows.append((base,base+61,[(u,u+107) for u in (65,247,427,605)],'upper'))
    rows.append((339,478,[(35,271),(295,444),(471,725)],'shop'))
    prior=0
    def cell(u0,v0,u1,v1,dep,col):
        if u1>u0 and v1>v0: face(u0,v0,u1,v1,dep,col)
    def rail(u0,v0,u1,v1,dep,t,c,k=2):
        m.box((x+s*dep,(y(v0)+y(v1))*.5,(z(u0)+z(u1))*.5),(t,abs(y(v0)-y(v1)),abs(z(u0)-z(u1))),c,k)
    for v0,v1,gaps,role in rows:
        cell(0,prior,768,v0,.065,wall); u=0
        for j,(u0,u1) in enumerate(gaps):
            cell(u,v0,u0,v1,.065,wall); cell(u0,v0,u1,v1,.022,(.88,.94,.96)); u=u1
            jamb=IRON if role=='shop' else trim
            edge=3.25 if role=='shop' else 4.3
            for xx in (u0,u1): rail(xx-edge,v0,xx+edge,v1,.088,.137,jamb,7 if role=='shop' else 2)
            rail(u0-edge,v0-edge,u1+edge,v0+edge,.09,.15,jamb,7 if role=='shop' else 2)
            rail(u0-7,v1-1,u1+7,v1+6,.125,.25,jamb)
            if role=='upper':
                cx=(u0+u1)*.5; rail(cx-1.6,v0,cx+1.6,v1,.060,.038,SLATE,7)
                if (v+j+typ)%3!=0: rail(u0,v0+24,u1,v0+26.6,.056,.028,SLATE,7)
                if typ%2==0: rail(cx-5,v0-10,cx+5,v0-1,.153,.24,trim)
                if (v*7+j*3+typ+v0)%5==1:
                    rail(u1-38,v1-17,u1-2,v1-2,.247,.46,STONE,7)
                    for k in range(4): rail(u1-36,v1-16+k*3,u1-4,v1-15+k*3,.482,.016,DARK,7)
                    for ubar in (u1-31,u1-10): rail(ubar-1,v1-1,ubar+1,v1+13,.204,.26,DARK,7)
            else:
                if j!=1:
                    for f in (.31,.68):
                        cx=u0+(u1-u0)*f;rail(cx-2,v0,cx+2,v1,.08,.075,SLATE,7)
                    rail(u0,v0+26,u1,v0+29,.08,.071,SLATE,7)
                else:
                    rail(u0+6,v1-18,u1-6,v1-1,.071,.057,DARK,7)
                    rail(u1-36,v0+68,u1-24,v0+74,.107,.046,STONE,7)
        cell(u,v0,768,v1,.065,wall); prior=v1
    cell(0,prior,768,512,.065,wall)
    rail(6,480,762,511,.129,.212,tuple(t*.85 for t in trim))
    # Cap courses and an original side pilaster rhythm, without covering the signs.
    for v0,v1,d,t in [(5,15,.19,.40),(20,25,.15,.30),(91,94,.114,.18),(206,212,.13,.25),(306,310,.124,.20)]:
        rail(2,v0,766,v1,d,t,trim)
    for u in (14,278,456,749):
        rail(u-4,331,u+4,481,.13,.244,trim)
        rail(u-7,466,u+7,481,.16,.29,STONE)
    depth=4.4+typ*.28; rx=fx-s*depth*.51
    if typ in (0,3):
        # Setback masonry attic units with vent hoods, three-dimensional roof caps and chimneys.
        offset=-wide*.15 if typ==0 else wide*.20
        hh=1.57 if typ==0 else 1.07; w=wide*(.50 if typ==0 else .42)
        m.box((rx,top+hh*.5-.05,zmid+offset),(depth*.64,hh,w),trim,9)
        m.box((rx,top+hh-.015,zmid+offset),(depth*.69,.19,w+.24),STONE,2)
        for j in (-1,0,1): m.box((rx+s*(depth*.32+.022),top+hh*.49,zmid+offset+j*w*.24),(.053,hh*.48,.72),DARK,7)
        for j in (-1,1): m.box((rx-s*.39,top+hh+.30,zmid+offset+j*w*.32),(.49,.64,.59),BRICK,9)
    else:
        for j in (-1,1):
            m.box((rx-s*.24,top+.38,zmid+j*wide*.28),(1.01,.82,.65),BRICK,9)
            m.box((rx-s*.24,top+.81,zmid+j*wide*.28),(1.13,.13,.78),STONE,2)
    if typ==2:
        # Compact escape landing and rails high enough to stay out of the walk path.
        u0,u1=482,701; rail(u0,199,u1,207,.33,.64,IRON,7)
        rail(u0,157,u1,161,.59,.049,IRON,7)
        for u in range(u0,u1+1,17): rail(u-1.2,158,u+1.2,201,.59,.049,IRON,7)
        for u in (u0,u1): rail(u-2,134,u+2,205,.59,.064,IRON,7)

def streets(src,dst):
    batches=read(src); m=Mesh(batches); fac=0
    for tex,data in list(batches.items()):
        if not tex or not data or data[11]!=3: continue
        n=array('f'); assert len(data)%72==0
        for i in range(0,len(data),72): facade(m,n,data[i:i+72],fac);fac+=1
        batches[tex]=n
    assert fac==14,fac
    # Distinct warehouse story bands and stepped rooftop silhouettes beyond the barrier.
    for i in range(6):
        x=-12.8+i*11.; z=-100.-cos(i*1.1)*8.; h=9.3+((i*7)%5)*4.6
        stone=(.56,.51,.455); wall=[(.58,.41,.32),(.51,.365,.29),(.48,.40,.346)][i%3]
        for f in range(int((h-1.8)/2.93)):
            y=1.74+f*2.93
            for at in (-3.38,-1.13,1.13,3.38):
                ax=x+at; front=z+5.58
                m.box((ax,y,front),(1.55,1.61,.155),wall,9)
                m.box((ax,y,front+.107),(1.29,1.34,.067),SLATE,7)
                m.box((ax,y-.76,front+.16),(1.51,.12,.19),stone,2)
                m.box((ax,y,front+.16),(.055,1.29,.037),IRON,7)
            m.box((x,y+1.06,z+5.61),(9.48,.15,.27),wall,9)
        m.box((x,h+.10,z),(9.76,.31,11.17),wall,9)
        m.box((x-.62,h+.77,z-1.42),(5.4,1.49,5.38),wall,9)
        m.box((x-.62,h+1.53,z-1.42),(5.54,.15,5.48),stone)
        for j in (-1,1): m.box((x+j*3.22,h+.49,z+2.72),(.74,.93,.83),stone)
    # Replace the sky gap beneath distant models with a street apron outside collision limits.
    m.box((16.,-.071,35.),(70.,.135,27.),(.32,.310,.279),1)
    m.box((16.,-.070,-104.),(78.,.135,40.),(.31,.294,.262),1)
    m.box((16.3,4.11,-114.5),(9.8,8.28,7.46),(.417,.338,.274),9)
    m.box((16.3,8.30,-114.5),(10.1,.25,7.64),STONE)
    # Close the opposite view, beyond the existing north limit. No new walkable area.
    for x,y,z,w,facade_color in [(5.2,9.7,32.5,9.5,(.42,.343,.297)),(17.75,11.6,33.0,13.5,(.52,.414,.315)),(31.3,15.1,35.2,11.6,(.51,.38,.31))]:
        front=z-4.70
        m.box((x,y*.5,z),(w,y,9.4),facade_color,9)
        m.box((x,y+.06,z),(w+.25,.29,9.65),STONE)
        m.box((x-w*.20,y+.83,z+.91),(w*.46,1.42,6.28),facade_color,9)
        for f in range(int((y-1.)/2.78)):
            hy=1.48+f*2.78
            for j in (-1.5,-.5,.5,1.5):
                u=x+j*w*.227
                m.box((u,hy,front-.07),(1.40,1.50,.17),STONE)
                m.box((u,hy,front-.165),(1.17,1.25,.041),SLATE,7)
                m.box((u,hy-.70,front-.21),(1.48,.105,.225),STONE)
            m.box((x,hy+1.13,front-.115),(w,.115,.24),facade_color,9)
    print('market:',fac,'shop buildings plus 9 background warehouse elevations;',write(dst,batches),'triangles')

# k 4: paint; 5: glass; 6: tire; 7: trim. Original floor pan, glazing, axle positions
# and tire radius stay in place. Deform around the outer body rather than widening the hitbox.
def warped(x,y,z):
    a=abs(x); body=max(0,min(1,(y-.47)/.36)); tall=max(0,min(1,(y-.93)/.43)); end=max(0,min(1,(abs(z)-1.48)/.83));
    a3=a*(1-.088*tall-.06*end*body)
    ridge=exp(-((a-.46)/.47)**2)
    y3=y-.033*body*end+.052*body*end*ridge-.025*tall+.021*body*sin(min(1.,a)*pi)
    z3=z-.028*end*body*(1 if z>0 else -1)*(a**1.7)
    return ((-1 if x<0 else 1)*a3,y3,z3)

def remap(p,n):
    q=warped(*p); dx=.002
    grad=[]
    for i in range(3):
        t=list(p);t[i]+=dx;r=warped(*t);grad.append(tuple((b-a)/dx for a,b in zip(q,r)))
    def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    co=(cross(grad[1],grad[2]),cross(grad[2],grad[0]),cross(grad[0],grad[1]))
    return q,norm(tuple(sum(co[i][j]*n[i] for i in range(3)) for j in range(3)))

def sedan(src,dst):
    batches=read(src); data=batches[0]; keep=array('f'); trim=(.085,.090,.088); steel=(.44,.46,.445)
    paint=(.56,.48,.337); shade=(.44,.37,.285); lower=(.195,.183,.160)
    for i in range(0,len(data),36):
        q=[data[j:j+12] for j in range(i,i+36,12)]; k=q[0][11]; z=sum(p[2] for p in q)/3.; y=sum(p[1] for p in q)/3.
        # Release old surface-mounted lamps, bumper bars and plate grille parts on both ends.
        if k==7 and y<.84 and abs(z)>2.27: continue
        for p in q:
            x0,y0,z0=p[:3]
            if k==4 or k==5 or (k==7 and y0>.82):
                a,n=remap((x0,y0,z0),p[8:11]);p[0:3]=array('f',a);p[8:11]=array('f',n)
            if k==4:
                scale=max(.8,min(1.16,p[5]/.71)); mul=.90+.10*max(0,min(1,(y0-.3)/.6))
                p[5:8]=array('f',(k2*scale*mul for k2 in paint))
            keep.extend(p)
    batches[0]=keep;m=Mesh(batches)
    # Sample the actual deformed deck, then trace thin shut lines on the panel surface.
    deck=[]
    for i in range(0,len(keep),36):
        t=[keep[j:j+12] for j in range(i,i+36,12)]
        if t[0][11]==4 and min(v[9] for v in t)>.76: deck.append(t)
    def height(x,z):
        result=None
        for a,b,c in deck:
            denom=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
            if abs(denom)<1e-8: continue
            u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/denom
            v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/denom
            if min(u,v,1.-u-v)>=-1.e-5:
                hh=a[1]*u+b[1]*v+c[1]*(1.-u-v)
                result=hh if result is None else max(result,hh)
        return result
    def shut(points):
        for a,b in zip(points,points[1:]):
            direction=norm((b[1]-a[1],a[0]-b[0])); pp=[]
            for t,k in [(a,-1),(b,-1),(b,1),(a,1)]:
                x=t[0]+direction[0]*k*.006; z=t[1]+direction[1]*k*.006; h=height(x,z)
                if h is None: break
                pp.append((x,h+.003,z))
            if len(pp)==4:m.quad(pp,(.25,.213,.156),4,(0,1,0))
    for end in (-1,1):
        seam=2.09 if end>0 else 2.07
        shut([(i*.077,end*(seam-.072*(i/9.)**2)) for i in range(-9,10)])
        for side in (-1,1): shut([(side*(.69+.085*j/20),end*(seam-.070-j*.042)) for j in range(21)])
        # Wraparound bumper loft, from centre reinforcement to turned-in quarter panels.
        sections=[(-.99,2.10),(-.944,2.20),(-.826,2.321),(-.61,2.362),(.61,2.362),(.826,2.321),(.944,2.20),(.99,2.10)]
        for a,b in zip(sections,sections[1:]):
            outer=norm(((a[1]-b[1])*.65,0,end*(b[0]-a[0])))
            for lo,hi,d,d2,c,k in [(.31,.397,-.04,-.008,lower,7),(.397,.495,-.008,.0,paint,4),(.495,.520,.0,-.04,shade,4),(.520,.528,-.04,-.13,shade,4)]:
                pts=[(a[0],lo,end*(a[1]+d)),(b[0],lo,end*(b[1]+d)),(b[0],hi,end*(b[1]+d2)),(a[0],hi,end*(a[1]+d2))]; m.quad(pts,c,k,(0,.8,end*.6) if hi>=.52 else outer)
        m.box((0,.594,end*2.301),(.44,.176,.054),trim,7)
        m.box((0,.598,end*2.337),(.357,.132,.023),(.68,.65,.537),7)
        for i in range(6): m.box(((i-2.5)*.042,.598,end*2.351),(.025,.043 if i%2 else .055,.007),trim,7)
        for s in (-1,1):
            def lamp(a,b,lo,hi,z,c):
                xx=[(s*t,y,end*(z-(t-.39)*.215)) for t,y in [(a,lo),(b,lo),(b,hi),(a,hi)]]
                m.quad(xx,c,7,norm((s*.215,0,end)))
            lamp(.372,.837,.627,.774,2.368,trim)
            # Bent outer ferrule and capped top edges keep the lamp attached to the sheet metal.
            for u in (.372,.837):
                border=2.368-(u-.39)*.215
                inner=2.287 if u<.40 else 2.242
                m.quad([(s*u,.638,end*inner),(s*u,.638,end*border),(s*u,.76,end*border),(s*u,.76,end*inner)],trim,7,(-s if u<.40 else s,0,0))
            for j in range(3):
                colour=[(.62,.099,.058),(.495,.056,.050),(.667,.20,.064)][j] if end<0 else [(.77,.79,.69),(.663,.686,.605),(.71,.35,.06)][j]
                u=.395+j*.144;lamp(u,u+.134,.650,.748,2.375,colour)
                for t in (-1,1):lamp(u+.006,u+.128,.705+t*.018,.713+t*.018,2.377,tuple(v*.80 for v in colour))
            m.box((s*.68,.542,end*2.335),(.139,.042,.034),(.456,.079,.032) if end<0 else (.575,.23,.05),7)
        if end>0:
            m.box((0,.716,2.309),(.671,.122,.041),trim,7)
            for i in range(11): m.box(((i-5)*.054,.710,2.335),(.023,.078,.019),steel,7)
        else:
            m.box((0,.805,-2.311),(.164,.039,.018),steel,7)
            m.box((.59,.326,-2.31),(.142,.086,.172),trim,7)
            m.box((.59,.326,-2.39),(.123,.063,.019),steel,7)
    for s in (-1,1):
        m.box((s*1.014,.568,-.08),(.037,.059,1.28),lower,7)
        m.box((s*1.035,.786,-.48),(.029,.036,.145),steel,7)
        m.box((s*1.029,.786,.38),(.030,.036,.145),steel,7)
    print('sedan:',write(dst,batches),'triangles; reshaped body, matched original axles, rebuilt both ends')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('out',type=Path);args=p.parse_args()
    assert args.baseline.resolve()!=args.out.resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    streets(args.baseline/'market.rwg',args.out/'market.rwg');sedan(args.baseline/'sedan.rwg',args.out/'sedan.rwg')

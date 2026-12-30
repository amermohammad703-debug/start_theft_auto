#!/usr/bin/env python3
"""Build the runtime manifest, district geometry and matching collision from reviewed map data."""
from array import array
from math import ceil,isfinite,cos,sin,pi
from pathlib import Path
import argparse,json,re
from rebuild_geometry import read,write,Mesh
SAFE=re.compile(r'[a-z][a-z0-9_]{0,31}')
# Authored 5x7 uppercase lettering; no dependency on an installed typeface or image exporter.
GLYPH=dict(zip('ABDGHILNORSTU ',('0E11111F111111','1E11111E11111E','1E11111111111E','0F10101711110F','1111111F111111','0E04040404040E','1010101010101F','11191513111111','0E11111111110E','1E11111E141211','0F10100E01011E','1F040404040404','1111111111110E','00000000000000')))

GLYPH.update({'C':'0F10101010100F','K':'11121418141211','E':'1F10101E10101F','V':'11111111110A04','M':'111B1515111111','F':'1F10101E101010','Y':'11110A04040404','P':'1E11111E101010','W':'1111111515150A','X':'11110A040A1111'})

def finite(v,n):
    if not isinstance(v,list) or len(v)!=n or any(type(x) not in (float,int) or not isfinite(x) or abs(x)>100000 for x in v): raise ValueError(f'Bad numeric tuple: {v!r}')
    return v

def rect(v,n=4):
    v=finite(v,n)
    if v[0]>=v[2] or v[1]>=v[3]:raise ValueError(f'Inverted rectangle: {v!r}')
    return v

def put(rows,k,v,n):rows.append(k+' '+' '.join(f'{x:.7g}' for x in rect(v,n)))

COL={'asphalt':(.348,.337,.305),'concrete':(.525,.485,.399),'link':(.305,.292,.267)}

def walkway_paving(m,spec):
    # Near-flush slabs and an edge stripe, with a sloped face at the existing walk.
    x0,z0,x1,z1=rect(spec['rect']);h0,h1=finite(spec['end_heights'],2)
    axis=spec['axis'];edge=spec['edge']
    if axis not in ('x','z') or edge not in ('west','east','north'):raise ValueError('Invalid walkway paving')
    def plane(x,z):
        u=(x-x0)/(x1-x0) if axis=='x' else (z-z0)/(z1-z0)
        return h0+(h1-h0)*u
    def slab(a,b,c,d,tint,raised=0.):
        p=[(x,plane(x,z)+raised,z) for x,z in ((a,b),(a,d),(c,d),(c,b))]
        m.quad(p,tint,1,uv=((a,b),(a,d),(c,d),(c,b)),n=(0,1,0))
    count=ceil(((x1-x0) if axis=='x' else (z1-z0))/1.85)
    for i in range(count):
        a,b=i/count,(i+1)/count
        r=(x0+(x1-x0)*a,z0,x0+(x1-x0)*b,z1) if axis=='x' else (x0,z0+(z1-z0)*a,x1,z0+(z1-z0)*b)
        shift=(i%3-1)*.013
        slab(*r,(.584+shift,.555+shift,.482+shift))
        if i:
            a,b,c,d=r
            seam=(a,b,a+.028,d) if axis=='x' else (a,b,c,b+.028)
            slab(*seam,(.383,.36,.317),.0017)
    edge_box={'east':(x1-.11,z0,x1,z1),'west':(x0,z0,x0+.11,z1),'north':(x0,z1-.11,x1,z1)}[edge]
    slab(*edge_box,(.70,.662,.56),.002)

def make(m,o,rows,lit=False):
    typ=o['type']; x,y,z=finite(o['at'],3); w,h,d=finite(o['size'],3)
    if not all(t>0 for t in (w,h,d)):raise ValueError('Nonpositive object size')
    if typ=='arrival_marker':
        # Mounted to existing street furniture; the plaque upgrade reuses the earlier sign and post.
        ax,az=finite(o['anchor'],2)
        facing=o.get('facing','south')
        if facing=='west':
            # Build in the south-facing fixture coordinates, then rotate vertices and normals as one assembly.
            blade=Mesh({})
            make(blade,{**o,'at':[0,y,0],'anchor':[z-az,ax-x],'facing':'south'},[])
            a=blade.dst
            for i in range(0,len(a),12):
                ix,iz,nx,nz=a[i],a[i+2],a[i+8],a[i+10]
                a[i],a[i+2],a[i+8],a[i+10]=x+iz,z-ix,nz,-nx
            m.dst.extend(a);return
        if facing!='south':raise ValueError('Unsupported arrival marker facing')
        tone=finite(o['accent'],3);shell=(.119,.174,.167);metal=(.30,.336,.31)
        if o['mount'] not in ('lamp','plaque') or o['arrow'] not in ('left','right'):raise ValueError('Invalid arrival marker fixture')
        if o['mount']=='lamp':
            m.box((ax,y-.34,az),(.31,.17,.31),metal,7)
            if 'sleeve_base' in o:
                base=finite([o['sleeve_base']],1)[0]; cap=y-.27
                if not 0<cap-base<1.4:raise ValueError('Invalid sign sleeve height')
                m.box((ax,(base+cap)*.5,az),(.19,cap-base,.19),metal,7)
        m.box((ax,y-.34,(az+z)*.5),(.11,.10,abs(az-z)+.13),metal,7)
        m.box(((x+ax)*.5,y-.34,z),(abs(x-ax)+.16,.10,.14),metal,7)
        m.box((x,y,z),(w,h,d),shell,7)
        front=z-d*.5
        m.box((x,y+h*.5-.055,front-.013),(w-.10,.057,.026),tone,10)
        m.box((x,y-h*.5+.055,front-.013),(w-.10,.057,.026),tone,10)
        left=o['arrow']=='left';side=1 if left else -1
        tip=x+side*(w*.5-.17);base=tip-side*.23;stem=tip-side*.47; plane=front-.030
        t=(tip,y,plane); up=(base,y+.17,plane); down=(base,y-.17,plane)
        m.quad([t,down,up,up] if left else [t,up,down,down],tone,2,(0,0,-1))
        m.box(((stem+base)*.5,y,front-.020),(abs(base-stem)+.045,.093,.024),tone,10)
        bx=x+w*.5-(.98 if left else .43)
        make(m,{'type':'sign','at':[bx,y,front-.030],'size':[.54,.54,.024],'text':o['letter'],'color':tone,'facing':'south'},[])
        make(m,{'type':'sign','at':[x-(.54 if left else .055),y,front-.018],'size':[w-1.62,.74,.018],'text':o['text'],'color':list(shell),'facing':'south'},[])
        return
    if typ in ('paving','line'):
        m.box((x,y,z),(w,h,d),COL[o['tone']] if typ=='paving' else (.65,.54,.32),1 if typ=='paving' else 10); return
    if typ=='arrow':
        ang=o['heading']*pi/180; c,s=cos(ang),sin(ang)
        def point(a,b):return x+a*c+b*s,y,z-a*s+b*c
        color=(.82,.68,.41)
        m.quad([point(-w*.15,-d*.45),point(w*.15,-d*.45),point(w*.15,d*.10),point(-w*.15,d*.10)],color,10,(0,1,0))
        m.quad([point(-w*.48,d*.05),point(w*.48,d*.05),point(0,d*.46),point(0,d*.46)],color,10,(0,1,0));return
    if typ=='sign':
        text=o['text']; col=(.86,.79,.55)
        if not text or len(text)>30 or any(c not in GLYPH for c in text):raise ValueError('Sign alphabet unsupported')
        face=o.get('facing','north')
        if face in ('east','west'):
            local=Mesh({});make(local,{**o,'facing':'north','at':[0,y,0]},[])
            s=1 if face=='east' else -1
            a=local.dst
            for i in range(0,len(a),12):
                ix,iz,nx,nz=a[i],a[i+2],a[i+8],a[i+10]
                a[i],a[i+2],a[i+8],a[i+10]=x+s*iz,z-s*ix,s*nz,-s*nx
            m.dst.extend(a);return
        m.box((x,y,z),(w,h,d),finite(o.get('color',[.095,.175,.152]),3),7)
        unit=min(w/(len(text)*6+3),h/10)
        if face not in ('north','south'):raise ValueError('Unsupported sign facing')
        sign=1 if face=='north' else -1
        x0=x-sign*unit*len(text)*3
        for j,c in enumerate(text):
            for row in range(7):
                bits=int(GLYPH[c][row*2:row*2+2],16)
                for k in range(5):
                    if bits & (16>>k):
                        s=x0+sign*(j*6+k)*unit;h0=y+(3-row)*unit; f=z+sign*(d/2+.003);r=s+sign*unit*.92
                        m.quad([(s,h0,f),(r,h0,f),(r,h0+unit*.92,f),(s,h0+unit*.92,f)],col,2,(0,0,sign))
        return
    if typ=='lot':
        m.box((x,y,z),(w,h,d),finite(o['color'],3),2);return
    if typ=='rear_wall':
        col=finite(o['color'],3);face=o['facing'];m.box((x,y+h*.5,z),(w,h,d),col,9)
        m.box((x,y+h,z),(w+.17,.17,d+.17),(.56,.52,.44),2)
        if face in ('east','west'):
            sign=1 if face=='east' else -1;end=x+sign*(w*.5+.015)
            for a in (-1,0,1):m.box((end,y+h*.61,z+a*d*.29),(.035,.74,d*.19),(.31,.335,.297),7)
        elif face in ('south','north'):
            for a in range(-3,4):m.box((x+a*w*.13,y+h*.50,z+(-1 if face=='south' else 1)*(d*.5+.015)),(w*.092,.82,.035),(.34,.36,.32),7)
        else:raise ValueError('Bad rear wall facing')
        rows.append('block '+' '.join(f'{v:.7g}' for v in [x-w*.5,y,z-d*.5,x+w*.5,y+h,z+d*.5]));return
    if typ=='canopy':
        face=o['facing']; colors=[finite(o['color'],3),(.63,.56,.44)]
        if face in ('north','south'):
            # Make the unchanged awning recipe in local space and rotate positions and normals.
            local=Mesh({});make(local,{**o,'facing':'east','at':[0,y,0]},[])
            a=local.dst; sign=1 if face=='north' else -1
            for i in range(0,len(a),12):
                ix,iz=a[i],a[i+2]; nx,nz=a[i+8],a[i+10]
                a[i],a[i+2]=x-sign*iz,z+sign*ix;a[i+8],a[i+10]=-sign*nz,sign*nx
            m.dst.extend(a);return
        if face not in ('east','west'):raise ValueError('Bad awning facing')
        sign=1 if face=='east' else -1;rear=x-sign*w*.52;front=x+sign*w*.48;N=19
        for i in range(N):
            a=z+d*(i/N-.5);b=z+d*((i+1)/N-.5);c=colors[(i//2)%2]
            m.quad([(rear,y+h*.55,a),(rear,y+h*.55,b),(front,y,b),(front,y,a)],c,2)
            m.quad([(front,y,a),(front,y,b),(front,y-.115,b),(front,y-.115,a)],c,2,(sign,0,0))
        return
    if typ=='streetlamp':
        side=o['heading']
        if side not in (-1,1):raise ValueError('Bad lamp pitch')
        m.box((x,y+h*.5,z),(w*.53,h,d*.53),(.33,.36,.33),7)
        m.box((x,y+.17,z),(w*1.4,.34,d*1.4),(.36,.34,.29),2)
        m.box((x+side*.50,y+h-.06,z),(1.1,.095,.12),(.35,.38,.34),7)
        m.box((x+side*1.02,y+h-.15,z),(.64,.18,.31),(.32,.35,.32),7)
        m.box((x+side*1.02,y+h-.25,z),(.5,.04,.22),(.83,.73,.51),13 if lit else 10)
        if lit:rows.append('lamp '+' '.join(f'{v:.7g}' for v in [x+side*1.02,y+h-.271,z]))
        rows.append('block '+' '.join(f'{v:.7g}' for v in [x-.16,y,z-.16,x+.16,y+h,z+.16]));return
    if typ=='planter':
        m.box((x,y+h*.46,z),(w,h*.92,d),(.39,.365,.30),9)
        m.box((x,y+h*.89,z),(w+.10,.11,d+.10),(.59,.54,.42),2)
        for i in range(7):
            t=i/6-.5;cx=x+t*(w-.58);cz=z+(i%3-1)*.17;cy=y+h+.30+(i%3)*.12
            pts=[(cx+.47*cos(j*pi/3),cy-.22,cz+.45*sin(j*pi/3)) for j in range(6)]
            for j,a in enumerate(pts):
                b=pts[(j+1)%6];m.quad([a,b,(cx,cy+.33,cz),(cx,cy+.33,cz)],(.24+i*.01,.37+i*.009,.20),2)
        rows.append('block '+' '.join(f'{v:.7g}' for v in [x-w*.5,y,z-d*.5,x+w*.5,y+h,z+d*.5]));return
    if typ not in ('crate','dock','fence','bollard'):raise ValueError(f'Unsupported object type {typ}')
    rows.append('block '+' '.join(f'{v:.7g}' for v in [x-w/2,y,z-d/2,x+w/2,y+h,z+d/2]))
    if typ=='crate':
        m.box((x,y+h/2,z),(w,h,d),(.42,.322,.225),2)
        for s in (-1,1):
            for level in (.13,.87):m.box((x,y+level*h,z+s*d*.50),(w*.94,h*.13,.035),(.56,.457,.325),7)
            for off in (-.35,.35):m.box((x+w*off,y+h/2,z+s*d*.506),(w*.12,h*.82,.04),(.50,.412,.28),7)
            for j in range(1,5): m.box((x,y+h*j/5,z+s*d*.503),(w*.89,.018,.012),(.23,.18,.14),7)
        return
    if typ=='bollard':
        m.box((x,y+h*.46,z),(w,h*.92,d),(.72,.535,.15),10);m.box((x,y+h*.79,z),(w*1.04,.11,d*1.04),(.19,.168,.118),7)
        m.box((x,y+h*.925,z),(w*.81,h*.09,d*.81),(.69,.51,.16),10);return
    if typ=='fence':
        along_x=w>d; length=max(w,d); n=max(2,ceil(length/1.7));
        def offset(t):return (x+t,z) if along_x else (x,z+t)
        for i in range(n+1):
            q,r=offset((i/n-.5)*max(.1,length-.20));m.box((q,y+h/2,r),(.13,h,.13),(.35,.38,.35),7)
        for ht in (.12,.31,.64,.94):
            m.box((x,y+h*ht,z),(length,.064,.065) if along_x else (.065,.064,length),(.32,.36,.32),7)
        for i in range(1,ceil(length/.19)):
            t=i*.19-length/2;q,r=offset(t);m.box((q,y+h*.52,r),(.027,h*.82,.027),(.27,.32,.28),7)
        return
    m.box((x,y+h*.49,z),(w,h*.98,d),(.48,.376,.284),9)
    m.box((x,y+h,z),(w+.28,.17,d+.24),(.51,.467,.366),2)
    front=z+d*.50
    m.box((x,y+.40,front+.015),(w,.69,.042),(.27,.30,.27),7)
    for i in (-.30,.30):
        cx=x+w*i;m.box((cx,y+1.24,front+.045),(w*.31,2.49,.075),(.267,.31,.292),7)
        for j in range(14):m.box((cx,y+.14+j*.162,front+.097),(w*.296,.035,.025),(.405,.442,.391),7)
        m.box((cx,y+2.6,front+.092),(w*.34,.15,.17),(.55,.465,.341),2)
        m.box((cx,y+2.82,front+.138),(.31,.17,.25),(.70,.64,.41),10)
    for i in (-.48,-.126,.126,.48):m.box((x+w*i,y+h*.43,front+.066),(.16,h*.82,.16),(.43,.343,.275),2)


def split_polygon(a,cut,lower,axis):
    if not a:return []
    out=[]
    take=lambda v:v[axis]<=cut+1e-7 if lower else v[axis]>=cut-1e-7
    for p,q in zip(a[-1:]+a[:-1],a):
        if take(p)!=take(q):
            k=(cut-p[axis])/(q[axis]-p[axis]);out.append([u+(v-u)*k for u,v in zip(p,q)])
        if take(q):out.append(q)
    return out

def triangulate(q):return [a for i in range(1,len(q)-1) for v in (q[0],q[i],q[i+1]) for a in v]

def trim(face,cut,lower):
    return triangulate(split_polygon([face[i:i+12] for i in (0,12,24)],cut,lower,2))

def outside_rectangle(face,rect):
    working=[face[i:i+12] for i in (0,12,24)];out=[]
    for axis,cut,lower in ((0,rect[0],True),(0,rect[2],False),(2,rect[1],True),(2,rect[3],False)):
        out.extend(triangulate(split_polygon(working,cut,lower,axis)))
        working=split_polygon(working,cut,not lower,axis)
    return out

def parked_vehicle(rows,obj,assets):
    x,z=finite(obj['at'],2); heading=obj['heading']; paint=obj['paint']
    if obj['model']!='sedan' or type(heading)!=int or heading not in (0,90,180,270) or paint not in ('slate','sage','ochre','original'):raise ValueError('Unsupported parked vehicle')
    files=['sedan_rolling_frame','sedan_left','sedan_right','sedan_rolling_fl','sedan_rolling_fr','sedan_rolling_rl','sedan_rolling_rr']
    pts=[(data[i],data[i+1],data[i+2]) for f in files for data in read(assets/(f+'.rwg')).values() for i in range(0,len(data),12)]
    angles=[(1,0),(0,1),(-1,0),(0,-1)]
    c,s=angles[heading//90]; coords=[(a*c+b*s,h,-a*s+b*c) for a,h,b in pts]
    lo=[min(v[i] for v in coords) for i in range(3)];hi=[max(v[i] for v in coords) for i in range(3)]
    rows.append('parked_sedan '+' '.join([paint,*[f'{n:.7g}' for n in (x,z,heading,*lo,*hi)]]))

def northern_corridor(m,o,rows,branch=None):
    a,l,r,b=finite(o['x'],4);n,f,h,j=finite(o['z'],4);u,v=finite(o['flare'],2); y,w=finite([o['road_height'],o['walk_height']],2)
    if not a<u<l<r<v<b or not n<f<h<j or w<=y:raise ValueError('Invalid north street corridor')
    # Three docked profiles: the original two-lane section, the wider turning bay and the terminal pavement.
    for x0,z0,x1,z1 in [(a,n,b,j)]:put(rows,'walk',[x0,z0,x1,z1],4)
    parts=[(n,f,l,r),(f,h,u,v),(h,j,b,b)]
    edges=[(u,l,f),(r,v,f),(u,v,h)]
    pocket=o.get('parking_pocket')
    if pocket is not None:
        px0,pz0,px1,pz1=rect(pocket)
        if not (a<px0<l<r and px1==l and n<pz0<pz1<f and pz1-pz0>7):raise ValueError('Invalid inset parking pocket')
        parts[:1]=[(n,pz0,l,r),(pz0,pz1,px0,r),(pz1,f,l,r)]
        edges += [(px0,l,pz0),(px0,l,pz1)]
        # Cream paint encloses a usable single curbside parking bay, separate from the through lane.
        for cz in (pz0+.51,pz1-.5):m.box(((px0+px1)*.5,y+.01,cz),(px1-px0-.4,.003,.08),(.76,.70,.53),10)
        m.box((px1-.085,y+.01,(pz0+pz1)*.5),(.064,.003,pz1-pz0-1.),(.76,.70,.53),10)
    for start,end,left,right in parts:
        if start<h:put(rows,'drive',[left,start,right,end],4)
    road=m.b.setdefault(1,array('f'))
    cut=None
    if branch:
        seam,z0,z1=finite(branch['connect'],3)
        if abs(v-seam)>.00001 or abs(branch['host_walk_edge']-b)>.00001 or not f<z0<z1<h or branch['road_height']!=y or branch['walk_height']!=w:
            raise ValueError('Branch does not align to source corridor')
        cut=(z0,z1)
    def spans(start,end,openSide):
        if not cut or not openSide or end<=cut[0] or start>=cut[1]:return [(start,end)]
        return [(a,b) for a,b in ((start,min(end,cut[0])),(max(start,cut[1]),end)) if b-a>.00001]
    for start,end,left,right in parts:
        for x0,x1,ht in [(a,left,w),(left,right,y),(right,b,w)]:
            if x0==x1:continue
            for aa,bb in spans(start,end,start==f and x0==right and ht==w):
                put(rows,'flat',[x0,aa,x1,bb,ht],5)
                if ht==y:
                    uv=lambda x,z:((x+8.5)*(3.2/49),(z+85)*(31/108))
                    m.quad([(x0,ht,aa),(x0,ht,bb),(x1,ht,bb),(x1,ht,aa)],(.6039216,.5764706,.5254902),1,(0,1,0),[uv(x0,aa),uv(x0,bb),uv(x1,bb),uv(x1,aa)],road)
                else:
                    for i in range(ceil((bb-aa)/2.38)):
                        t=aa+i*2.38;t1=min(bb,t+2.38);tint=.011*((i*7)%5-2)
                        m.box(((x0+x1)*.5,ht-.044,t+(t1-t)*.5),(x1-x0,.088,t1-t),(.60+tint,.553+tint,.47+tint),2)
                        if i:m.box(((x0+x1)*.5,ht+.0005,t),(x1-x0,.001,.017),(.40,.37,.31),2)
        if start!=h:
            for x in [left,right]:
                for aa,bb in spans(start,end,start==f and x==right):m.box((x,(w+y)*.5,(aa+bb)*.5),(.16,w-y+.04,bb-aa),(.67,.60,.49),2)
    for x0,x1,z in edges:
        m.box(((x0+x1)*.5,(w+y)*.5,z),(x1-x0,w-y+.04,.16),(.67,.60,.49),2)
    for z in range(22,44,6):
        for x in (16.03,16.29):m.box((x,y+.008,z),(.078,.003,3.32),(.66,.54,.30),10)
    # Close the plaza with visible raised pavement rather than an invisible gate across the road.
    m.box(((a+b)*.5,-.042,(n+j)*.5),(b-a,.083,j-n),(.40,.36,.30),2)

def cross_corridor(m,o,rows,connector=None,portal=None):
    x,a,b=finite(o['connect'],3);f,e,t=finite(o['end'],3);s,n=finite(o['outer'],2);v,w=finite(o['flare'],2)
    y,h,hostWalk=finite([o['road_height'],o['walk_height'],o['host_walk_edge']],3)
    if not x<hostWalk<f<e<t or not s<v<a<b<w<n or h<=y:raise ValueError('Invalid cross street corridor')
    if connector and connector['north']!=[f,v,e]:raise ValueError('Loop connector must align to the south edge of the branch turnaround')
    asphalt=m.b.setdefault(1,array('f'))
    def u(px,pz):return ((px+8.5)*(3.2/49),(pz+85)*(31/108))
    put(rows,'walk',[x,s,t,n],4)
    profiles=[(x,f,a,b),(f,e,v,w),(e,t,n,n)]
    for x0,x1,lo,hi in profiles:
        if x0<e:
            put(rows,'drive',[x0,lo,x1,hi],4)
            pp=[(x0,y,lo),(x0,y,hi),(x1,y,hi),(x1,y,lo)]
            m.quad(pp,(.6039216,.5764706,.5254902),1,(0,1,0),[u(px,pz) for px,_,pz in pp],asphalt)
        bands=[(s,lo,h),(lo,hi,y),(hi,n,h)]
        if portal and x0==e:bands=[(s,portal[1],h),(portal[2],n,h)]
        for z0,z1,ht in bands:
            if z0==z1 or (connector and x0==f and z0==s):continue
            put(rows,'flat',[x0,z0,x1,z1,ht],5)
            if ht==y:continue
            for i in range(ceil((x1-x0)/2.38)):
                p=x0+i*2.38;r=min(x1,p+2.38);tint=.009*((i*7)%5-2)
                # The host already owns these sidewalk triangles up to its outer edge outside the corridor mouth.
                start=max(p,hostWalk) if x0==x else p
                if start>=r:continue
                m.box(((start+r)*.5,h-.044,(z0+z1)*.5),(r-start,.088,z1-z0),(.60+tint,.553+tint,.47+tint),2)
                if p>=hostWalk or x0!=x:m.box((p,h+.0005,(z0+z1)*.5),(.017,.001,z1-z0),(.40,.37,.31),2)
        if x0<e:
            for zz in ((hi,) if connector and x0==f else (lo,hi)):m.box(((x0+x1)*.5,(h+y)*.5,zz),(x1-x0,h-y+.04,.16),(.67,.60,.49),2)
    ends=[(f,v,a),(f,b,w),(e,v,w)]
    if portal:ends[-1:]=[(e,v,portal[1]),(e,portal[2],w)]
    for xx,lo,hi in ends:
        m.box((xx,(h+y)*.5,(lo+hi)*.5),(.16,h-y+.04,hi-lo),(.67,.60,.49),2)
    for cx in range(32,53,5):
        for z in ((a+b)*.5-.12,(a+b)*.5+.12):m.box((cx,y+.009,z),(2.62,.003,.056),(.66,.54,.30),10)
    # One cream give-way line on the branch, before the main road; no signal or new pedestrian route.
    for k in range(5):m.box((x+5.05,y+.012,b-.70-.77*k),(.23,.004,.45),(.79,.76,.65),10)

def loop_street(m,o,rows,portal=None):
    a,n,b=finite(o['north'],3);x,s,t=finite(o['west'],3); w,y,h,host=finite([o['walk_width'],o['road_height'],o['walk_height'],o['base_walk_edge']],4)
    if not x<host<a-w<a<b or not 0<w<5 or not s<t<n or not 0<y<h:raise ValueError('Invalid loop connector')
    # The union of the two legs is the drivable elbow. Walk strips wrap each corner.
    roadMesh=m.b.setdefault(1,array('f'))
    join=o['base_cut'][0]
    put(rows,'flat',[join,s,x,t,y],5)
    pp=[(join,y,s),(join,y,t),(x,y,t),(x,y,s)]
    uv=lambda px,pz:((px+8.5)*(3.2/49),(pz+85)*(31/108))
    m.quad(pp,(.6039216,.5764706,.5254902),1,(0,1,0),[uv(i,k) for i,_,k in pp],roadMesh)
    roads=[(x,s,b,t),(a,t,b,n)];walks=[(x,s-w,b+w,t+w),(a-w,t,b+w,n)]
    for v in roads:put(rows,'drive',list(v),4)
    for v in walks:put(rows,'walk',list(v),4)
    pocket=o.get('east_parking_bay')
    if pocket:
        q0,q1,edge,outer=finite(pocket,4)
        if not t+.8<q0<q1<n-1 or q1-q0<7.4 or not b+2.2<edge<b+w or outer-edge<.78 or outer>b+w+.8:raise ValueError('Invalid Lantern Lane parking bay')
        extraRoad=(b,q0,edge,q1);extraWalk=(b+w,q0,outer,q1)
        roads.append(extraRoad);walks.append(extraWalk)
        put(rows,'drive',list(extraRoad),4);put(rows,'walk',list(extraWalk),4)
        tint=(.78,.71,.55)
        m.box((b+.086,y+.009,(q0+q1)*.5),(.067,.003,q1-q0-1.16),tint,10)
        for z in (q0+.58,q1-.58):m.box(((b+edge)*.5,y+.009,z),(edge-b-.36,.003,.07),tint,10)
    xs=sorted({host,*(v[k] for v in roads+walks for k in (0,2))});zs=sorted({v[k] for v in roads+walks for k in (1,3)})
    def contains(parts,l,z):return any(p<l<q and r<z<u for p,r,q,u in parts)
    def open_east(px,pz):return portal and px>=b and portal[1]<pz<portal[2]
    def curb(px,pz,dx,dz):m.box((px,(y+h)*.5,pz),(dx,h-y+.04,dz),(.67,.60,.49),2)
    for l,r in zip(xs,xs[1:]):
        for s0,t0 in zip(zs,zs[1:]):
            px=(l+r)*.5;pz=(s0+t0)*.5
            if contains(roads,px,pz):
                put(rows,'flat',[l,s0,r,t0,y],5)
                pp=[(l,y,s0),(l,y,t0),(r,y,t0),(r,y,s0)]
                m.quad(pp,(.6039216,.5764706,.5254902),1,(0,1,0),[uv(i,k) for i,_,k in pp],roadMesh)
                for zz in (s0,t0):
                    adj=zz+(.005 if zz==t0 else -.005)
                    if contains(walks,px,adj) and not contains(roads,px,adj):curb(px,zz,r-l,.16)
                for xx in (l,r):
                    adj=xx+(.005 if xx==r else -.005)
                    if contains(walks,adj,pz) and not contains(roads,adj,pz) and not open_east(adj,pz):curb(xx,pz,.16,t0-s0)
            elif contains(walks,px,pz) and l>=host and not open_east(px,pz):
                put(rows,'flat',[l,s0,r,t0,h],5)
                nx=ceil((r-l)/2.33);nz=ceil((t0-s0)/2.33)
                for i in range(nx):
                    for j in range(nz):
                        dx=(r-l)/nx;dz=(t0-s0)/nz;tint=.005*((i*3+j*7)%5-2)
                        m.box((l+(i+.5)*dx,h-.046,s0+(j+.5)*dz),(dx,.092,dz),(.60+tint,.553+tint,.47+tint),2)
                        if i:m.box((l+i*dx,h+.0004,s0+(j+.5)*dz),(.012,.001,dz),(.4,.37,.31),2)
                        if j:m.box((l+(i+.5)*dx,h+.0004,s0+j*dz),(dx,.001,.012),(.4,.37,.31),2)
    for pos in range(33,int(a)-1,5):
        for z in ((s+t)*.5-.11,(s+t)*.5+.11):m.box((pos,y+.009,z),(2.65,.003,.056),(.66,.54,.30),10)
    for pos in range(int(t)+6,int(n)-1,6):
        for xv in ((a+b)*.5-.11,(a+b)*.5+.11):m.box((xv,y+.009,pos),(.056,.003,3.26),(.66,.54,.30),10)
    for k in range(5):m.box((x+5.15,y+.011,t-.87-.72*k),(.24,.004,.43),(.79,.76,.65),10)

def east_grid(m,o,rows,freight=None,extension=None,wing=False):
    (_,x,s,t),(_,xx,n,f)=(o['south'],o['north']); a,b=finite(o['east'],2)
    w,y,h=finite([o['walk_width'],o['road_height'],o['walk_height']],3)
    sn,nn=finite(o['host_walk_end'],2)
    if not (x==xx and (x==sn==nn if wing else x<sn<=nn) and nn<a<b and s<t<n<f and 1.7<w<4 and 0<y<h):raise ValueError('Invalid east grid')
    roads=[(x,s,b,t),(x,n,b,f),(a,t,b,n)]
    walks=[(x,s-w,b+w,t+w),(x,n-w,b+w,f+w),(a-w,t,b+w,n)]
    caps=[] if wing else [(x,s-w,sn,t+w),(x,n-w,nn,f+w)]
    for v in roads:put(rows,'drive',list(v),4)
    for v in walks:put(rows,'walk',list(v),4)
    throat=[] if not freight else [(freight['grid'][2],s-w,freight['grid'][3],s)]
    if extension:throat.extend([(b,s,b+w,t),(b,n,b+w,f)])
    xs=sorted({*(v[k] for v in roads+walks+caps+throat for k in (0,2))});zs=sorted({*(v[k] for v in roads+walks+caps for k in (1,3))})
    def inside(regions,px,pz):return any(x0<px<x1 and z0<pz<z1 for x0,z0,x1,z1 in regions)
    road=m.b.setdefault(1,array('f'))
    for left,right in zip(xs,xs[1:]):
        for lo,hi in zip(zs,zs[1:]):
            px,pz=(left+right)*.5,(lo+hi)*.5
            if inside(roads,px,pz):
                put(rows,'flat',[left,lo,right,hi,y],5)
                pp=[(left,y,lo),(left,y,hi),(right,y,hi),(right,y,lo)]
                m.quad(pp,(.6039216,.5764706,.5254902),1,(0,1,0),[((i+8.5)*(3.2/49),(j+85)*(31/108)) for i,_,j in pp],road)
                for ax,key,adj in ((0,left,-.005),(0,right,.005),(1,lo,-.005),(1,hi,.005)):
                    adjx,adjz=(key+adj,pz) if ax==0 else (px,key+adj)
                    # The two west seams are already open road in the inherited host meshes.
                    if inside(walks,adjx,adjz) and not inside(roads,adjx,adjz) and not inside(throat,adjx,adjz):
                        m.box(((key if ax==0 else px),(h+y)*.5,(pz if ax==0 else key)),(.16 if ax==0 else right-left,h-y+.04,hi-lo if ax==0 else .16),(.67,.60,.49),2)
            elif inside(walks,px,pz) and not inside(caps,px,pz) and not inside(throat,px,pz):
                put(rows,'flat',[left,lo,right,hi,h],5)
                nx,nz=ceil((right-left)/2.25),ceil((hi-lo)/2.23)
                for i in range(nx):
                    for j in range(nz):
                        dx,dz=(right-left)/nx,(hi-lo)/nz
                        cx,cz=left+(i+.5)*dx,lo+(j+.5)*dz
                        tint=.007*((i*2+j*3)%5-2)
                        m.box((cx,h-.046,cz),(dx,.092,dz),(.602+tint,.551+tint,.472+tint),2)
                        if i:m.box((left+i*dx,h+.0004,cz),(.013,.001,dz),(.40,.37,.31),2)
                        if j:m.box((cx,h+.0004,lo+j*dz),(dx,.001,.013),(.40,.37,.31),2)
    for z in ((s+t)*.5,(n+f)*.5):
        for pos in range(int(x)+7 if wing else 72,int(a)-2,6):
            for dz in (-.11,.11):m.box((pos,y+.009,z+dz),(3.10,.003,.064),(.66,.54,.30),10)
    for pos in range(22,49,6):
        for dx in (-.11,.11):m.box(((a+b)*.5+dx,y+.009,pos),(.064,.003,3.10),(.66,.54,.30),10)

def freight_road(m,o,rows):
    _,west,south,north=o['dock'];_,end,left,right=o['grid']
    w=finite([o['walk_width']],1)[0];y0,y1=finite(o['heights'],2);g0,g1=finite(o['blend'],2)
    if not west+18<left<right or not south<north<g0<g1<end or not 1.9<w<3.2 or not 0<=y1<=y0<.04:raise ValueError('Bad Freight Road profile')
    def grade(z):return y0+(y1-y0)*max(0,min(1,(z-g0)/(g1-g0)))
    road=[(west,south,right,north),(left,north,right,end)]
    walk=[(west,south-w,right+w,north+w),(left-w,north,right+w,end-w)]
    def inside(reg,x,z):return any(a<x<c and b<z<d for a,b,c,d in reg)
    for v in road:put(rows,'drive',list(v),4)
    for v in walk+road:put(rows,'walk',list(v),4)
    xvals=sorted({*(v[k] for v in road+walk for k in (0,2))})
    zvals=sorted({g0,g1,*(v[k] for v in road+walk for k in (1,3))})
    def ribbon(pp,col,tex,normal,uv=None):
        a=m.b.setdefault(tex,array('f'));m.quad(pp,col,tex,normal,uv or [(0,0),(0,1),(1,1),(1,0)],a)
    for a,b in zip(xvals,xvals[1:]):
        for c,d in zip(zvals,zvals[1:]):
            x,z=(a+b)*.5,(c+d)*.5
            if inside(road,x,z):
                lo,hi=grade(c),grade(d)
                put(rows,'flat' if lo==hi else 'ramps',[a,c,b,d,lo]+([] if lo==hi else [hi]),5 if lo==hi else 6)
                pp=[(a,lo,c),(a,hi,d),(b,hi,d),(b,lo,c)]
                ribbon(pp,(.6039216,.5764706,.5254902),1,(0,1,0),[((px+8.5)*(3.2/49),(pz+85)*(31/108)) for px,_,pz in pp])
                for ax,edge,adj in ((0,a,-.005),(0,b,.005),(1,c,-.005),(1,d,.005)):
                    vx,vz=(edge+adj,z) if ax==0 else (x,edge+adj)
                    if inside(walk,vx,vz) and not inside(road,vx,vz):
                        m.box(((edge if ax==0 else x),.05,(z if ax==0 else edge)),(.155 if ax==0 else b-a,.12,d-c if ax==0 else .155),(.67,.60,.49),2)
            elif inside(walk,x,z):
                # The dock returns already have a sidewalk until x=42.2; trim only the road opening.
                put(rows,'flat',[a,c,b,d,.088],5)
                nx,nz=ceil((b-a)/2.3),ceil((d-c)/2.25);dx,dz=(b-a)/nx,(d-c)/nz
                for i in range(nx):
                    for j in range(nz):
                        xx,zz=a+(i+.5)*dx,c+(j+.5)*dz;t=.006*((i+j*3)%5-2)
                        m.box((xx,.042,zz),(dx,.092,dz),(.602+t,.551+t,.472+t),2)
                        if i:m.box((a+i*dx,.0886,zz),(.012,.001,dz),(.4,.37,.31),2)
                        if j:m.box((xx,.0886,c+j*dz),(dx,.001,.012),(.4,.37,.31),2)
    for a in range(47,int(left)-2,6):
        for delta in (-.12,.12):m.box((a,y0+.009,(south+north)*.5+delta),(2.72,.004,.064),(.67,.56,.32),10)
    for z in range(-60,1,6):
        for delta in (-.12,.12):m.box(((left+right)*.5+delta,grade(z)+.009,z),(.064,.004,2.72),(.67,.56,.32),10)
    # Visual give-way bars on the two approach mouths; these do not touch the routes.
    for i in range(5):m.box((left+.52+i*.83,y1+.011,3.66),(.48,.004,.22),(.84,.76,.58),10)
    for i in range(4):m.box((43.08,y0+.011,south+.52+i*.79),(.22,.004,.45),(.84,.76,.58),10)

def north_grid(m,o,rows):
    a,b=finite(o['west'],2);c,d=finite(o['east'],2);n,f=finite(o['top'],2)
    start,w=finite([o['mouth'],o['walk_width']],2)
    if not a<b<c<d or not 58<start<n<f<96 or not 2<w<3 or min(b-a,d-c,f-n)<9:raise ValueError('Invalid north grid')
    roads=[(a,start,b,n),(c,start,d,n),(a,n,d,f)]
    walks=[(a-w,65.2,b+w,n),(c-w,64.6,d+w,n),(a-w,n,d+w,f+w),(a-w,n-w,d+w,n)]
    for v in roads:put(rows,'drive',list(v),4)
    for v in walks+roads:put(rows,'walk',list(v),4)
    xs=sorted({v[i] for v in walks+roads for i in (0,2)});zs=sorted({v[i] for v in walks+roads for i in (1,3)})
    def inside(reg,x,z):return any(l<x<r and s<z<t for l,s,r,t in reg)
    y,h=.004,.088
    rd=m.b.setdefault(1,array('f'))
    for l,r in zip(xs,xs[1:]):
        for s,t in zip(zs,zs[1:]):
            x,z=(l+r)*.5,(s+t)*.5
            if inside(roads,x,z):
                put(rows,'flat',[l,s,r,t,y],5)
                pp=[(l,y,s),(l,y,t),(r,y,t),(r,y,s)]
                m.quad(pp,(.6039216,.5764706,.5254902),1,(0,1,0),[((u+8.5)*(3.2/49),(v+85)*(31/108)) for u,_,v in pp],rd)
                for axis,at,delta in ((0,l,-.003),(0,r,.003),(1,s,-.003),(1,t,.003)):
                    vx,vz=(at+delta,z) if axis==0 else (x,at+delta)
                    if vz>start+.12 and not inside(roads,vx,vz):
                        m.box(((at if axis==0 else x),(y+h)*.5,(z if axis==0 else at)),(.154 if axis==0 else r-l,h-y+.038,t-s if axis==0 else .154),(.67,.60,.49),2)
            elif inside(walks,x,z):
                put(rows,'flat',[l,s,r,t,h],5)
                nx,nz=ceil((r-l)/2.35),ceil((t-s)/2.18);dx,dz=(r-l)/nx,(t-s)/nz
                for i in range(nx):
                    for j in range(nz):
                        cx,cz=l+(i+.5)*dx,s+(j+.5)*dz;tint=.006*((i+j*3)%5-2)
                        m.box((cx,h-.045,cz),(dx,.090,dz),(.602+tint,.551+tint,.472+tint),2)
                        if i:m.box((l+i*dx,h+.0004,cz),(.014,.001,dz),(.40,.37,.31),2)
                        if j:m.box((cx,h+.0004,s+j*dz),(dx,.001,.014),(.40,.37,.31),2)
    for xx in ((a+b)*.5,(c+d)*.5):
        for z in range(68,80,5):
            for dx in (-.12,.12):m.box((xx+dx,y+.009,z),(.068,.003,2.73),(.67,.55,.32),10)
        for i in range(5):m.box((xx-4.2+i*.83,y+.010,start+1.58),(.44,.003,.21),(.83,.75,.56),10)
    for x in range(45,66,5):
        for dz in (-.12,.12):m.box((x,y+.009,(n+f)*.5+dz),(2.64,.003,.068),(.67,.55,.32),10)


def cut_north_openings(m,o):
    a,b=o['west'];c,d=o['east'];z=o['mouth']
    long_cuts=[(a-.06,65.2,b+.06,o['top'][1]),(c-.06,64.6,d+.06,o['top'][1])]
    hits=0
    for tex,buf in m.b.items():
        # The old curb straddles the seam; trim its streetward half without cutting the old asphalt.
        edge=z if tex==1 else z-.102
        cuts=[(a,edge,b,65.205),(c,edge,d,65.205)]+long_cuts
        result=array('f')
        for i in range(0,len(buf),36):
            face=buf[i:i+36]
            if max(face[1::12])>.174:result.extend(face);continue
            pieces=[face]
            for r in cuts:
                more=[]
                for face in pieces:
                    xs,zs=face[0::12],face[2::12]
                    if min(xs)>=r[2] or max(xs)<=r[0] or min(zs)>=r[3] or max(zs)<=r[1]:more.append(face)
                    else:
                        hits+=1;keep=outside_rectangle(face,r);more.extend(keep[j:j+36] for j in range(0,len(keep),36))
                pieces=more
            for face in pieces:result.extend(face)
        m.b[tex]=result
    return hits


def retail_buildings(m,entries,original,rows,relocated=False):
    for o in entries:
        q=finite(o['source'],6);delta=finite(o['move'],3);solid=finite(o['bounds'],6);a,b=o['texture'];copy=0;textured=0
        if type(a)!=int or type(b)!=int or (not relocated and (a==b or not (30<=b<=43 or b in (50,51,58,59,66,67,68,69,70)))) or (relocated and a!=b) or any(q[i]>=q[i+3] or solid[i]>=solid[i+3] for i in range(3)):
            raise ValueError('Invalid retail kit reference')
        heading=o.get('heading',0)
        tint=finite(o['tint'],3) if 'tint' in o else None
        if tint and not all(.55<=c<=1.20 for c in tint):raise ValueError('Bad kit tint')
        if heading not in (0,90,180,270):raise ValueError('Unsupported kit heading')
        c,s=((1,0),(0,1),(-1,0),(0,-1))[heading//90]
        def place(x,y,z):return (c*x+s*z+delta[0],y+delta[1],-s*x+c*z+delta[2])
        for tex in (0,a):
            data=original[tex];out=m.b.setdefault(b if tex else 0,array('f'))
            for i in range(0,len(data),36):
                f=data[i:i+36]
                if not all(q[k]<=f[j+k]<=q[3+k] for j in (0,12,24) for k in range(3)):continue
                for j in (0,12,24):
                    if heading:
                        f[j:j+3]=array('f',place(*f[j:j+3]))
                        ix,iz=f[j+8],f[j+10];f[j+8]=c*ix+s*iz;f[j+10]=-s*ix+c*iz
                    else:
                        for k in range(3):f[j+k]+=delta[k]
                    if tint:
                        for k,v in enumerate(tint):f[j+5+k]=min(1.,f[j+5+k]*v)
                out.extend(f);copy+=1;textured+=bool(tex)
        if copy<400 or textured<30:raise ValueError(f'Incomplete sourced building kit instance: {copy}, {textured}')
        if not heading:bounds=[solid[i]+delta[i%3] for i in range(6)]
        else:
            pts=[place(x,y,z) for x in (solid[0],solid[3]) for y in (solid[1],solid[4]) for z in (solid[2],solid[5])]
            bounds=[fn(v[i] for v in pts) for fn in (min,max) for i in range(3)]
        rows.append('block '+' '.join(f'{v:.7g}' for v in bounds))

def emit_sidewalks(rows,loops,n):
    if n+len(loops)>12:raise ValueError('At most twelve sidewalk walkers')
    for actor in loops:
        a=rect(actor['route']);r,v,d,s=finite([actor['radius'],actor['speed'],actor['direction'],actor['start']],4)
        length=2*((a[2]-a[0])+(a[3]-a[1])-4*r)+2*pi*r
        if not .44<=r<.5*min(a[2]-a[0],a[3]-a[1]) or not .6<=v<=1.65 or d not in (-1,1) or not 0<=s<length:raise ValueError('Bad sidewalk circuit')
        rows.append('sidewalk_loop '+' '.join(f'{x:.7g}' for x in [*a,r,v,d,s]))
    return n+len(loops)

def bake(root,assets,config):
    src=json.loads((root/config).read_text());assert src['schema']==1
    base=src['base']; original=read(assets/base['mesh']); modified={}; shifted=0
    lit='lighting' in src
    lenses=[finite(v,3) for v in src.get('lighting',{}).get('legacy_lenses',[])]
    lens_counts=[0]*len(lenses)
    connectors={}; base_link=None
    for file in src['districts']:
        if not file.endswith('.json') or not SAFE.fullmatch(file[:-5]):raise ValueError('Bad district path')
        chunk=json.loads((root/file).read_text())
        if 'loop_connector' not in chunk:continue
        link=chunk['loop_connector'];host=link['host']
        if base_link or host+'.json' not in src['districts'] or host==file[:-5]:raise ValueError('Invalid loop host')
        if not link['west'][0]-.18<link['base_cut'][0]<link['west'][0] or link['base_cut'][1]!=link['west'][1] or link['base_cut'][3]!=link['west'][2]:raise ValueError('Base cut and link do not align')
        if link['west'][0]!=base['drive'][0][2] or link['west'][2]>=base['drive'][0][3]:raise ValueError('Link not within base drive edge')
        connectors[host]=link;base_link=link
    portals={};moves={}
    for filename in src['districts']:
        candidate=json.loads((root/filename).read_text())
        grid=candidate.get('east_grid')
        if not grid:continue
        if portals or not base_link:raise ValueError('Only one east grid, joined to the first city block, is supported')
        for key in ('north','south'):
            host,seam,z0,z1=grid[key]
            finite([seam,z0,z1],3)
            if host+'.json' not in src['districts'] or host==filename[:-5]:raise ValueError('Invalid east grid host')
            host_data=json.loads((root/(host+'.json')).read_text())
            if key=='north':
                bspec=host_data['branch_corridor'];_,ending,cap=bspec['end'];v,w=bspec['flare']
                if seam!=ending or not v<z0<z1<w or cap!=grid['host_walk_end'][1]:raise ValueError('East grid north mouth misses turnaround')
            else:
                lspec=host_data['loop_connector'];_,start,end=lspec['west'];ending=lspec['north'][2]
                if (seam,z0,z1)!=(ending,start,end) or abs(ending+lspec['walk_width']-grid['host_walk_end'][0])>1e-5:raise ValueError('East grid south mouth misses return leg')
            portals[host]=(seam,z0,z1)
            moves[host]=grid['move'][key]
    freight=None
    for filename in src['districts']:
        district=json.loads((root/filename).read_text());candidate=district.get('freight_connector')
        if not candidate:continue
        if freight:raise ValueError('Duplicate Freight Road connector')
        dh,dx,ds,dn=candidate['dock']; gh,gz,gw,ge=candidate['grid'];dw=finite([candidate['walk_width']],1)[0]
        if dh==gh or not all(k+'.json' in src['districts'] and k+'.json'!=filename for k in (dh,gh)):raise ValueError('Invalid Freight Road hosts')
        dock=json.loads((root/(dh+'.json')).read_text());grid=json.loads((root/(gh+'.json')).read_text())['east_grid']
        if not any(r[2]==dx and r[1]<=ds<dn<=r[3] for r in dock['drive']) or gz!=grid['south'][2] or not grid['host_walk_end'][1]<gw<ge<grid['east'][1] or dw!=grid['walk_width']:
            raise ValueError('Freight Road mouth does not align with its host streets')
        freight=candidate
    north_specs=[entry['north_grid'] for f in src['districts'] if 'north_grid' in (entry:=json.loads((root/f).read_text()))]
    if len(north_specs)>1 or (north_specs and not portals):raise ValueError('Only one north grid connected to the east grid is supported')
    north_grid_spec=north_specs[0] if north_specs else None
    if north_grid_spec:
        for mv in moves['lantern_lane']:
            shift=north_grid_spec['shifted_planter']
            if mv['type']==shift['type'] and mv['from']==shift['from']:mv['at']=shift['at']
    wings=[(f,d['east_extension']) for f in src['districts'] if 'east_extension' in (d:=json.loads((root/f).read_text()))]
    if len(wings)>1:raise ValueError('Only one exterior Foundry block is supported')
    wingHost,wingSpec,wingName=None,None,None
    if wings:
        wingName,wingSpec=wings[0];wingHost=wingSpec['host']
        if wingHost+'.json' not in src['districts'] or wingHost+'.json'==wingName:raise ValueError('Missing Foundry host')
        source=json.loads((root/(wingHost+'.json')).read_text())['east_grid']
        seam=wingSpec['seam'];x0,x1=finite(wingSpec['far'],2)
        if seam!=source['east'][1] or not seam+20<x0<x1 or not 9<x1-x0<15:raise ValueError('Foundry wing seam/road mismatch')
        wingSpec={**wingSpec,'road':{**source,'east':[x0,x1],'host_walk_end':[seam,seam],
                  'north':[wingHost,seam,*source['north'][2:]],'south':[wingHost,seam,*source['south'][2:]]}}
    preserved_store=base_link['removed_store'] if base_link else None
    store_faces=link_faces=0
    masks=[(finite(x['remove_mesh'],6),x['triangles']) for x in base['openings'] if 'remove_mesh' in x]
    north_relocated=0
    counts=[0]*len(masks)
    cuts=[(finite(o['mesh'],6),finite(o['cut_z'],2),o['triangles']) for o in base.get('curb_cuts',[])]
    cutcounts=[0]*len(cuts)
    def owned(xyz,q):return all(all(q[k]<=v[k]<=q[k+3] for k in range(3)) for v in xyz)
    back=base['backdrop_setback']; north=base.get('north_backdrop');north_count=0;road_cut_count=0
    cross=base.get('marked_crossing');paint_cut=rect(cross['road']) if cross else None;paint_faces=0
    for tex,b in original.items():
        dst=array('f')
        def append_base(faces):
            nonlocal link_faces
            west_cut=base_link['base_cut'] if base_link else None
            if not west_cut:dst.extend(faces);return
            for at in range(0,len(faces),36):
                face=faces[at:at+36];xyz=[face[j:j+3] for j in (0,12,24)]
                if min(v[0] for v in xyz)<west_cut[2]+1e-7 and max(v[0] for v in xyz)>west_cut[0]+1e-7 and min(v[2] for v in xyz)<west_cut[3] and max(v[2] for v in xyz)>west_cut[1]:
                    link_faces+=1;dst.extend(outside_rectangle(face,west_cut))
                else:dst.extend(face)
        for i in range(0,len(b),36):
            face=b[i:i+36]; xyz=[face[j:j+3] for j in (0,12,24)]
            matched=[j for j,(q,_) in enumerate(masks) if owned(xyz,q)]
            if matched:
                if len(matched)!=1:raise ValueError('Overlapping opening masks')
                counts[matched[0]]+=1;continue
            if preserved_store and tex in (0,preserved_store['texture'][0]) and owned(xyz,preserved_store['source']):
                store_faces+=1;continue
            cutAt=next((j for j,(q,(z0,z1),_) in enumerate(cuts) if min(v[2] for v in xyz)<z1 and max(v[2] for v in xyz)>z0 and owned(xyz,q)),None)
            if cutAt is not None:
                _,(z0,z1),_=cuts[cutAt];cutcounts[cutAt]+=1
                append_base(trim(face,z0,True));append_base(trim(face,z1,False));continue
            if paint_cut and all(face[v+11]==10 for v in (0,12,24)):
                x0,z0,x1,z1=paint_cut
                if min(v[2] for v in xyz)<z1 and max(v[2] for v in xyz)>z0 and all(x0<v[0]<x1 and v[1]<.07 for v in xyz):
                    paint_faces+=1
                    append_base(trim(face,z0,True));append_base(trim(face,z1,False));continue
            if north and tex==1 and min(v[2] for v in xyz)<north['seam']<max(v[2] for v in xyz):
                road_cut_count+=1;append_base(trim(face,north['seam'],True));continue
            if north and min(v[2] for v in xyz)>north['cut_z']:
                for j in (2,14,26):face[j]+=north['offset_z']
                north_count+=1
                if north_grid_spec:
                    relocate=north_grid_spec['backdrop']; bounds=finite(relocate['box'],6)
                    posed=[face[j:j+3] for j in (0,12,24)]
                    if owned(posed,bounds):
                        for j in (2,14,26):face[j]+=relocate['offset']
                        north_relocated+=1
            if max(v[2] for v in xyz)<back['z_cut'] and min(v[1] for v in xyz)>=back['min_y'] and max(v[1] for v in xyz)>.22:
                for j in (2,14,26):face[j]+=back['offset_z']
                shifted+=1
            # Tag only the two real underside triangles of each retained Market lamp.
            for j,(lx,ly,lz) in enumerate(lenses) if tex==0 else ():
                if all(abs(v[0]-lx)<.148 and abs(v[1]-ly)<.002 and abs(v[2]-lz)<.158 for v in xyz) and all(face[k+9]<-.99 and face[k+11]==2 for k in (0,12,24)):
                    for k in (11,23,35):face[k]=12
                    lens_counts[j]+=1;break
            append_base(face)
        modified[tex]=dst
    if lens_counts!=[2]*len(lenses):raise ValueError('Original Market lamp faces did not match')
    for j,(q,n) in enumerate(masks):
        if type(n)!=int or n<=0 or counts[j]!=n:raise ValueError(f'Opening {j} expected {n} removed triangles, got {counts[j]}; inspect source before baking')
    if cutcounts!=[v[2] for v in cuts]:raise ValueError(f'Unexpected legacy curb cut face count: {cutcounts}')
    if north and road_cut_count!=2:raise ValueError(f'Expected 2 source road faces crossing north join, got {road_cut_count}')
    if north_grid_spec:
        print('Cooper Row moved backdrop:',north_relocated,'triangles')
        if north_relocated!=north_grid_spec['backdrop']['nfaces']:raise ValueError('Cooper Row backdrop selection changed unexpectedly')
    if north and north_count!=north['triangles']:raise ValueError(f'Unexpected backdrop: {north_count}')
    if base_link and (store_faces!=2140 or link_faces!=808):raise ValueError('Base link did not match the existing store and curb')
    if base_link:print('Loop source faces:',store_faces,'relocated storefront;',link_faces,'clipped at new mouth')
    out=assets/'world' ;out.mkdir(exist_ok=True)
    write(out/'market_open.rwg',modified)
    rows=['world 1','mesh market_open.rwg']
    for x,y,z in lenses:rows.append('lamp '+' '.join(f'{v:.7g}' for v in [x,y-.002,z]))
    for opening in base['openings']:rows.append('unblock '+' '.join(map(str,finite(opening['box'],6))))
    if preserved_store:rows.append('unblock '+' '.join(f'{v:.7g}' for v in preserved_store['bounds']))
    for k,n in (('walk',4),('drive',4),('flat',5),('ramps',6)):
        for v in base[k]:put(rows,k,v,n)
    for solid in base.get('sidewalk_solids',[]):
        x=finite(solid,6)
        if any(x[i]>=x[i+3] for i in range(3)):raise ValueError('Inverted sidewalk solid')
        rows.append('block '+' '.join(f'{v:.7g}' for v in x))
    loops=base.get('sidewalk_loops',[])
    emit_sidewalks(rows,loops,0)
    if cross is not None:
        if paint_faces==0:raise ValueError('Expected original lane paint through zebra')
        print('Trimmed center paint at existing zebra:',paint_faces,'original triangles')
        actor=cross['walker']; road=rect(cross['road']); west,east=finite(cross['landing'],2); r=finite([cross['turn_radius']],1)[0]
        if type(actor)!=int or not 0<=actor<len(loops) or not west<road[0]<road[2]<east or not .30<=r<=.7:raise ValueError('Bad marked crossing')
        lane=loops[actor];x0,z0,x1,z1=lane['route'];center=.5*(road[1]+road[3]);rr=lane['radius']
        if lane['direction']!=1 or abs(x1+r-west)>.001 or not z0+rr<center-r<center+r<z1-rr:raise ValueError('Crossing must join the east leg of the assigned sidewalk loop')
        rows.append('marked_crossing '+' '.join(f'{x:.7g}' for x in [actor,*road,west,east,r]))
    used=set(); vehicle_count=0; service_count=0;civilian_count=0;grid_count=0;cooper_count=0;walker_count=len(loops)
    branches={}
    for filename in src['districts']:
        if not filename.endswith('.json') or not SAFE.fullmatch(filename[:-5]):raise ValueError('Bad district path')
        probe=json.loads((root/filename).read_text())
        if 'branch_corridor' in probe:
            spec=probe['branch_corridor'];host=spec['host']
            if host in branches or host+'.json' not in src['districts'] or host==filename[:-5]:raise ValueError('Bad branch host')
            branches[host]=spec
    for filename in src['districts']:
        if not filename.endswith('.json') or not SAFE.fullmatch(filename[:-5]):raise ValueError('Bad district path')
        chunk=json.loads((root/filename).read_text());name=chunk['id']
        if name!=filename[:-5] or name in used or not SAFE.fullmatch(name):raise ValueError('Duplicate or invalid district id')
        used.add(name);rows.append('mesh '+name+'.rwg')
        if 'area' in chunk:
            put(rows,'district',chunk['area'],4);rows[-1]+=' '+chunk['name']
        for k,n in (('walk',4),('drive',4),('flat',5),('ramps',6)):
            for v in chunk.get(k,[]):put(rows,k,v,n)
        m=Mesh({})
        for spec in chunk.get('walkway_paving',[]):walkway_paving(m,spec)
        for grade in chunk.get('ramp_x',[]):
            put(rows,'ramp_x',grade,6)
            x0,z0,x1,z1,y0,y1=grade
            m.quad([(x0,y0+.002,z0),(x0,y0+.002,z1),(x1,y1+.002,z1),(x1,y1+.002,z0)],COL['link'],1)
        branch=branches.get(name)
        if 'north_corridor' in chunk:northern_corridor(m,chunk['north_corridor'],rows,branch)
        elif branch:raise ValueError('Host does not support a branch connection')
        connector=connectors.get(name)
        if connector and 'branch_corridor' not in chunk:raise ValueError('Loop link requires branch corridor host')
        if 'branch_corridor' in chunk:cross_corridor(m,chunk['branch_corridor'],rows,connector,portals.get(name))
        if 'loop_connector' in chunk:
            link=chunk['loop_connector'];loop_street(m,link,rows,portals.get(name))
            retail_buildings(m,[link['removed_store']],original,rows,relocated=True)
        if 'east_grid' in chunk:east_grid(m,chunk['east_grid'],rows,freight if freight and freight['grid'][0]==name else None,wingSpec if name==wingHost else None)
        if filename==wingName:east_grid(m,wingSpec['road'],rows,wing=True)
        if 'north_grid' in chunk:north_grid(m,chunk['north_grid'],rows)
        if 'freight_connector' in chunk:freight_road(m,chunk['freight_connector'],rows)
        walker_count=emit_sidewalks(rows,chunk.get('sidewalk_loops',[]),walker_count)
        retail_buildings(m,chunk.get('retail_kit',[]),original,rows)
        altered=set();relocated=set(); freightMatched=set()
        shift=freight['move'].get(name,[]) if freight else []
        splits=freight['split'] if freight and freight['dock'][0]==name else []
        northMoves=north_grid_spec['moves'].get(name,[]) if north_grid_spec else []
        northMatched=0
        wingMoves=wingSpec['moves'] if name==wingHost else []
        wingMatched=0
        for obj in chunk['objects']:
            wingMove=next((v for v in wingMoves if v['from']==obj['at'] and v['type']==obj['type']),None)
            if wingMove:
                make(m,{**obj,'at':wingMove['at']},rows,lit);wingMatched+=1;continue
            northmove=next((v for v in northMoves if v['from']==obj['at'] and v['type']==obj['type']),None)
            if northmove:
                if branch and obj['at']==branch['shift_wall'][0]:altered.add('wall')
                make(m,{**obj,**{k:v for k,v in northmove.items() if k in ('at','heading')}},rows,lit);northMatched+=1;continue
            move=next((v for v in moves.get(name,[]) if v['from']==obj['at'] and v['type']==obj['type']),None)
            shift_item=next((v for v in shift if v['from']==obj['at'] and v['type']==obj['type']),None)
            split_item=next((v for v in splits if v['at']==obj['at'] and v['type']==obj['type']),None)
            if shift_item or split_item:
                token=tuple(obj['at'])
                if token in freightMatched:raise ValueError('Duplicate Freight Road adjustment')
                freightMatched.add(token)
                if shift_item:make(m,{**obj,'at':shift_item['at']},rows,lit)
                else:
                    _,_,z0,z1=freight['dock'];x,y,z=obj['at'];w,h,d=obj['size'];lo,hi=z-d/2,z+d/2
                    if not lo<z0<hi:raise ValueError('Freight Road cut misses host scenery')
                    for a,b in ((lo,z0),(z1,hi)):
                        if a<b:make(m,{**obj,'at':[x,y,(a+b)*.5],'size':[w,h,b-a]},rows)
            elif move:
                token=tuple(move['from'])
                if token in relocated:raise ValueError('East grid object matched twice')
                relocated.add(token);make(m,{**obj,**{k:v for k,v in move.items() if k in ('at','size','facing')}},rows)
            elif connector and obj['type']=='rear_wall' and obj['at']==connector['host_wall'][0]:
                altered.add('loop wall');make(m,{**obj,'at':connector['host_wall'][1]},rows)
            elif connector and obj['type']=='lot' and obj['at']==connector['host_lot'][0]:
                altered.add('loop lot');make(m,{**obj,'at':connector['host_lot'][1],'size':connector['host_lot'][2]},rows)
            elif branch and obj['type']=='lot' and obj['at']==branch['retract_lot']:
                altered.add('lot');_,start,end=branch['connect'];x,y,z=obj['at'];w,h,d=obj['size']
                for a,b in ((z-.5*d,start),(end,z+.5*d)):
                    if a<b:make(m,{**obj,'at':[x,y,(a+b)*.5],'size':[w,h,b-a]},rows)
            elif branch and obj['type']=='rear_wall' and obj['at']==branch['shift_wall'][0]:
                altered.add('wall');make(m,{**obj,'at':branch['shift_wall'][1]},rows)
            else:make(m,obj,rows,lit)
        if wingMatched!=len(wingMoves):raise ValueError('Foundry mouth move not found')
        if northMatched!=len(northMoves):raise ValueError('North grid relocation not found')
        if north_grid_spec and name in ('north_market','lantern_lane','foundry_street'):
            print(name,'north mouth trim:',cut_north_openings(m,north_grid_spec),'faces')
        if len(freightMatched)!=len(shift)+len(splits):raise ValueError('Freight Road did not find all host scenery')
        if len(relocated)!=len(moves.get(name,[])):raise ValueError('Missing relocated east grid object')
        if connector and altered!={'loop wall','loop lot'}:raise ValueError('Loop clearance does not match host scenery')
        if branch and altered!={'lot','wall'}:raise ValueError('Branch clearance references do not match host scenery')
        if 'service_loop' in chunk:
            service_count+=1
            o=chunk['service_loop'];r=rect(o['route']);q=rect(o['yield']);radius,speed,gate=finite([o['radius'],o['speed'],o['yield_distance']],3)
            if service_count!=1 or not 1.85<=radius<min(r[2]-r[0],r[3]-r[1])*.5 or not .35<=speed<=3.0 or not 1.0<=gate<r[2]-r[0]-2*radius-.7:raise ValueError('Bad or repeated service circuit')
            rows.append('service_loop '+' '.join(f'{v:.7g}' for v in [*r,*q,radius,speed,gate]))
            # Physical nose falls 2.375 m in front of the center on the westbound approach.
            x=r[2]-radius-gate-2.51
            candidates=[v[4] for v in chunk.get('flat',[]) if v[0]<x<v[2] and v[1]<r[3]<v[3]]
            if not candidates:raise ValueError('Service line requires an authored flat surface')
            y=max(candidates)+.013
            for idx in range(3):
                z=r[3]+(idx-1)*.72
                m.box((x,y,z),(.24,.006,.59),(.89,.80,.57),10)
        if 'civilian_loop' in chunk:
            civilian_count+=1
            o=chunk['civilian_loop'];r=rect(o['route']);radius,speed,start=finite([o['radius'],o['speed'],o['start']],3)
            dx,a,b,c,d=finite(o['offset'],5)
            length=2*((r[2]-r[0])+(r[3]-r[1])-4*radius)+2*pi*radius
            if civilian_count!=1 or not 2.1<=radius<min(r[2]-r[0],r[3]-r[1])*.5 or not 1.5<=speed<=5.5 or not 0<=start<length or not 0<=dx<r[2]-r[0]-2.6 or not r[1]+radius<a<b<c<d<r[3]-radius:raise ValueError('Bad civilian circuit')
            rows.append('civilian_loop '+' '.join(f'{v:.7g}' for v in [*r,radius,speed,start,dx,a,b,c,d]))
        if 'grid_loop' in chunk:
            grid_count+=1
            o=chunk['grid_loop'];r=rect(o['route']);radius,speed,start=finite([o['radius'],o['speed'],o['start']],3)
            length=2*((r[2]-r[0])+(r[3]-r[1])-4*radius)+2*pi*radius
            if grid_count!=1 or not 2.1<=radius<.5*min(r[2]-r[0],r[3]-r[1]) or not 1.5<=speed<=4.5 or not 0<=start<length:raise ValueError('Bad grid circuit')
            rows.append('grid_loop '+' '.join(f'{v:.7g}' for v in [*r,radius,speed,start]))
        if 'cooper_loop' in chunk:
            cooper_count+=1
            o=chunk['cooper_loop'];r=rect(o['route']);radius,speed,start=finite([o['radius'],o['speed'],o['start']],3)
            length=2*((r[2]-r[0])+(r[3]-r[1])-4*radius)+2*pi*radius
            if cooper_count!=1 or not 2.1<=radius<.5*min(r[2]-r[0],r[3]-r[1]) or not 1.5<=speed<=4.5 or not 0<=start<length:raise ValueError('Bad cooper circuit')
            rows.append('cooper_loop '+' '.join(f'{v:.7g}' for v in [*r,radius,speed,start]))
        if 'east_loop' in chunk:
            if filename!=wingName:raise ValueError('The east circuit requires its authored block')
            o=chunk['east_loop'];r=rect(o['route']);radius,speed,start=finite([o['radius'],o['speed'],o['start']],3)
            length=2*((r[2]-r[0])+(r[3]-r[1])-4*radius)+2*pi*radius
            if not 2.1<=radius<.5*min(r[2]-r[0],r[3]-r[1]) or not 1.5<=speed<=4.5 or not 0<=start<length:raise ValueError('Bad Foundry East circuit')
            rows.append('east_loop '+' '.join(f'{v:.7g}' for v in [*r,radius,speed,start]))
        for vehicle in chunk.get('vehicles',[]):
            vehicle_count+=1
            if vehicle_count>16:raise ValueError('Too many parked vehicles for this sample')
            parked_vehicle(rows,vehicle,assets)
        print(name,write(out/(name+'.rwg'),m.b),'triangles')
    badge=out/'service_badge.rwg'
    if service_count:
        s=Mesh({})
        # A small original reversible fleet sign, drawn above the reused sedan roof.
        s.box((0,1.496,-.31),(1.01,.15,.32),(.64,.37,.16),7)
        for north in (True,False):
            make(s,dict(type='sign',at=[0,1.57,-.31],size=[1.04,.23,.34],text='SERVICE',facing='north' if north else 'south'),[])
        # Dark head/shoulder block behind the glass, no borrowed or playable character mesh.
        s.box((-.37,1.06,-.15),(.39,.30,.19),(.22,.24,.22),8)
        s.box((-.37,1.24,-.12),(.145,.173,.145),(.29,.25,.20),8)
        write(badge,s.b)
    elif badge.exists():badge.unlink()
    (out/'layout.txt').write_text('\n'.join(rows)+'\n')
    print('Base opening triangles removed:',counts,'; distant backdrop triangles set back:',shifted)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('world_source',type=Path);p.add_argument('assets',type=Path)
    a=p.parse_args();bake(a.world_source,a.assets,'salt_harbor.json')

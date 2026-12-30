#!/usr/bin/env python3
"""Terrace Ridge, a connected hill loop. All meshes and terrain are original."""
import math, random, struct, sys
from pathlib import Path
root=Path(sys.argv[1])/'world'; rng=random.Random(1746)
mesh={}; rows=[]
X0,X1,Z0,Z1=-10.,55.,96.,149.; TOP=12.0
RHW=3.30
KNOTS=[(-10,117),(-5,117),(-1,116),(5,112),(12,105),(21,102),(31,105),(39,112),(43,121),(41,131),(34,139),(24,143),(14,141),(7,135),(4,128),(2,122),(-2,118),(-6,117),(-10,117)]
ASPHALT=(.58,.56,.53);MORTAR=(.49,.43,.35);DIRT=(.49,.43,.32);GRASS=(.34,.42,.25);CHALK=(.78,.75,.64)
def H(x):return 5.5+(TOP-5.5)*min(1,max(0,(x+10)/44))
def pt(x,z,d=0.):return (x,H(x)+d,z)
def f3(a,b,c):return tuple(x-y for x,y in zip(a,b))
def unit(a):
 l=math.sqrt(sum(x*x for x in a));return tuple(x/l for x in a) if l else (0,1,0)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def emit(a,b,c,col,n=None,kind=2.,tex=0):
 n=n or unit(cross(f3(b,a,0),f3(c,a,0)))
 mesh.setdefault(tex,[]).extend([(*p,p[0]*.27,p[2]*.27,*col,*n,kind) for p in (a,b,c)])
KINK=34.
def tri(a,b,c,col,n=None,kind=2.,tex=0):
 # The ramp levels off at x=34. Paving that spans the fold has to bend with it or the ground shows through.
 P=(a,b,c)
 if not (min(p[0] for p in P)<KINK-1e-4 and max(p[0] for p in P)>KINK+1e-4 and all(abs(p[1]-H(p[0]))<.1 for p in P)):
  return emit(a,b,c,col,n,kind,tex)
 for low in (True,False):
  poly=[]
  for p,q in zip(P,P[1:]+P[:1]):
   ip=(p[0]<=KINK)==low;iq=(q[0]<=KINK)==low
   if ip:poly.append(p)
   if ip!=iq:
    t=(KINK-p[0])/(q[0]-p[0]);dp,dq=p[1]-H(p[0]),q[1]-H(q[0])
    poly.append((KINK,H(KINK)+dp+(dq-dp)*t,p[2]+(q[2]-p[2])*t))
  for i in range(1,len(poly)-1):emit(poly[0],poly[i],poly[i+1],col,n,kind,tex)
def quad(a,b,c,d,col,n=None,kind=2.,tex=0):tri(a,b,c,col,n,kind,tex);tri(a,c,d,col,n,kind,tex)
def box(x0,y0,z0,x1,y1,z1,col,kind=2.,block=False):
 p=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
 for ids,n in (((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((2,3,7,6),(0,1,0)),((0,4,5,1),(0,-1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))):quad(*(p[i] for i in ids),col,n,kind)
 if block:rows.append(f'block {x0:.3f} {y0:.3f} {z0:.3f} {x1:.3f} {y1:.3f} {z1:.3f}')
def surface(x0,z0,x1,z1,col,up=0.,kind=2.,tex=0):quad(pt(x0,z0,up),pt(x0,z1,up),pt(x1,z1,up),pt(x1,z0,up),col,kind=kind,tex=tex)
def cat(a,b,c,d,t):return tuple(.5*(2*v+(-u+w)*t+(2*u-5*v+4*w-k)*t*t+(-u+3*v-3*w+k)*t*t*t) for u,v,w,k in zip(a,b,c,d))
track=[]
for i in range(len(KNOTS)-1):
 a,b,c,d=KNOTS[max(0,i-1)],KNOTS[i],KNOTS[i+1],KNOTS[min(i+2,len(KNOTS)-1)]
 n=max(2,math.ceil(math.dist(b,c)/1.4))
 track.extend(cat(a,b,c,d,k/n) for k in range(n))
track.append(KNOTS[-1]); side=[]
for i,(x,z) in enumerate(track):
 a,b=track[max(0,i-1)],track[min(i+1,len(track)-1)];d=max(.01,math.dist(a,b));side.append(((b[1]-a[1])/d,-(b[0]-a[0])/d))
def tr(i,width,up=0.):
 q=track[i];r=side[i];return pt(q[0]+r[0]*width,q[1]+r[1]*width,up)
def ribbon(i,l,r,col,up,kind=2.,tex=0):quad(tr(i,l,up),tr(i+1,l,up),tr(i+1,r,up),tr(i,r,up),col,kind=kind,tex=tex)
arc=[0.]
for a,b in zip(track,track[1:]):arc.append(arc[-1]+math.dist(a,b))
def crosses(p,i):
 x,z=p
 for j,(a,b) in enumerate(zip(track,track[1:])):
  if abs(arc[j]-arc[i])<9:continue
  vx,vz=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((x-a[0])*vx+(z-a[1])*vz)/max(.001,vx*vx+vz*vz)))
  if math.hypot(x-a[0]-vx*t,z-a[1]-vz*t)<RHW+.02:return True
 return False
def trim(i,l,r,col,up,kind=2.,parts=6):
 # Kerbs and paint stop where they would run across the other arm of the junction.
 A,B,C,D=tr(i,l,up),tr(i+1,l,up),tr(i+1,r,up),tr(i,r,up)
 mix=lambda p,q,t:tuple(u+(v-u)*t for u,v in zip(p,q))
 for k in range(parts):
  t0,t1=k/parts,(k+1)/parts;e,f,g,h=mix(A,B,t0),mix(A,B,t1),mix(D,C,t1),mix(D,C,t0)
  cx=sum(v[0] for v in (e,f,g,h))/4;cz=sum(v[2] for v in (e,f,g,h))/4
  if not crosses((cx,cz),i) and not (112<cz<122 and cx<.8):quad(e,f,g,h,col,kind=kind)
def gap(p):
 x,z=p
 def near(a,b):
  vx,vz=b[0]-a[0],b[1]-a[1];d=max(.001,vx*vx+vz*vz);t=max(0,min(1,((x-a[0])*vx+(z-a[1])*vz)/d))
  return math.hypot(x-a[0]-vx*t,z-a[1]-vz*t)
 return min(near(a,b) for a,b in zip(track,track[1:]))
# Mostly dry grass, with loose stone where subdivision foundations meet the lane.
xx=[-10.,-6.,-2.,2.,6.,10.,14.,18.,22.,26.,30.,34.,38.,42.,46.,50.,55.]
zz=[96.,98.,102.,106.,110.,114.,118.,122.,126.,130.,134.,138.,142.,146.,149.]
for a,b in zip(xx,xx[1:]):
 for c,d in zip(zz,zz[1:]):
  col=DIRT if gap(((a+b)*.5,(c+d)*.5))<5.2 else GRASS
  j=rng.uniform(.88,1.10);surface(a,c,b,d,tuple(x*j for x in col),-.062)
# The approach throat is full-width at the old road. It tapers into the joined loop.
surface(-10,112,-4.7,122,ASPHALT,.009,1.,1)
for i in range(len(track)-1):
 a,b=track[i],track[i+1]
 if max(a[0],b[0])<-4.7:continue
 ribbon(i,-RHW,RHW,ASPHALT,.013,1.,1)
 for s in (-1,1):
  lo,hi=sorted((s*RHW,s*(RHW+.82)))
  trim(i,lo,hi,(.58,.51,.40),.028)
  lo,hi=sorted((s*(RHW-.15),s*(RHW-.25)))
  trim(i,lo,hi,(.72,.68,.56),.043)
 if i%5<2:trim(i,-.065,.065,(.82,.74,.52),.044)
 rows.append(f'road_link {a[0]:.3f} {a[1]:.3f} {b[0]:.3f} {b[1]:.3f} {RHW:.3f}')
for z,x_end in ((112.,.8),(122.,-2.9)):
 for lo,hi,col,up in ((0.,.62,(.58,.51,.40),.028),):
  z0,z1=(z-hi,z-lo) if z<117 else (z+lo,z+hi)
  surface(-10,z0,x_end,z1,col,up)
# A pull-off at the high bend, with three marked bays and a shaded walk.
surface(44.7,116,53,126,(.55,.52,.48),.020,1.,1)
for z in (116.45,119.24,122.04,125.05):surface(47.8,z,52.2,z+.07,CHALK,.035)
surface(52.2,116.35,52.27,125.1,CHALK,.037)
# Footpath across the middle of the loop and small square around the cistern.
surface(13,117,31,118.55,(.63,.57,.46),.019);surface(24,113,33.3,123.4,(.60,.55,.45),.018)
for x in range(24,34):surface(x,113,x+.025,123.4,(.39,.37,.33),.021)
for z in range(114,124):surface(24,z,33.3,z+.025,(.39,.37,.33),.021)
# Stone terrace blocks drawn in short courses. A boundary collider hugs the rails, not the road.
def retaining(a,b,low=-.7,rail=True):
 m=max(1,math.ceil(math.dist(a,b)/1.65)); verts=[(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m) for i in range(m+1)]
 for i,(p,q) in enumerate(zip(verts,verts[1:])):
  # Build layered stone bands instead of a bright featureless vertical cliff.
  hp,hq=H(p[0]),H(q[0]);o1=(p[0],low,p[1]);o2=(q[0],low,q[1]);top1=pt(*p);top2=pt(*q)
  def flip(a,b,c,d,col):quad(a,b,c,d,col,kind=9.);quad(d,c,b,a,col,kind=9.)
  for j in range(3):
   u,v=j/3.,(j+1)/3.;tup=lambda t,h,r:(r[0],low+(h-low)*t,r[1]);k=rng.uniform(.83,1.09)
   flip(tup(u,hp,p),tup(u,hq,q),tup(v,hq,q),tup(v,hp,p),tuple(x*k for x in MORTAR))
  if rail:
   for height in (.30,.72):flip(pt(*p,height),pt(*q,height),pt(*q,height+.09),pt(*p,height+.09),(.67,.67,.60))
   box(p[0]-.055,hp,p[1]-.055,p[0]+.055,hp+.88,p[1]+.055,(.63,.62,.54),4.)
 if rail:
  x0,x1=sorted((a[0],b[0]));z0,z1=sorted((a[1],b[1]));rows.append(f'block {x0-.07:.3f} {low:.3f} {z0-.07:.3f} {x1+.07:.3f} {max(H(x0),H(x1))+1:.3f} {z1+.07:.3f}')
retaining((-10,Z0),(X1,Z0));retaining((X1,Z0),(X1,Z1));retaining((X1,Z1),(-10,Z1));retaining((-10,100),(-10,Z0));retaining((-10,Z1),(-10,136))
# The old Harbor Hill railing is paint only. Make it stop Peter now that there is ground behind it.
rows.append('block -10.180 5.500 100.000 -10.020 6.600 112.050')
rows.append('block -10.180 5.500 121.950 -10.020 6.600 136.000')
# Hillside houses have individual stucco tones, closed shutters and shared roof lines.
HOUSES=[]
def house(x,z,w,d,h,col,gable=False):
 HOUSES.append((x-w/2,z-d/2,x+w/2,z+d/2))
 x0,x1=x-w/2,x+w/2;z0,z1=z-d/2,z+d/2;floor=max(H(x0),H(x1));roof=floor+h
 box(x0-.16,floor-1.25,z0-.16,x1+.16,floor+.19,z1+.16,MORTAR,9.)
 box(x0,floor,z0,x1,roof,z1,col,2.,True)
 edge=(.57,.47,.38) if gable else (.62,.56,.45)
 if gable:
  ridge=roof+.96;ct=(z0+z1)*.5
  quad((x0-.16,roof,z0-.15),(x0-.16,ridge,ct),(x1+.16,ridge,ct),(x1+.16,roof,z0-.15),edge,kind=9.)
  quad((x0-.16,ridge,ct),(x0-.16,roof,z1+.15),(x1+.16,roof,z1+.15),(x1+.16,ridge,ct),edge,kind=9.)
  tri((x0,roof,z0),(x0,roof,z1),(x0,ridge,ct),col);tri((x1,roof,z1),(x1,roof,z0),(x1,ridge,ct),col)
 else:
  box(x0-.13,roof-.08,z0-.13,x1+.13,roof+.19,z1+.13,edge,9.)
  box(x0+.27,roof+.19,z0+.21,x1-.27,roof+.32,z1-.21,(.59,.56,.51),9.)
  if w>3.9:box(x0+.39,roof+.32,z1-1.04,x0+1.31,roof+.86,z1-.27,(.32,.34,.36),7.)
 for zf in (z0,z1):
  for i in (-1,1):
   px=x+i*w*.245;yf=floor+1.42;out=zf+(-.035 if zf==z0 else .035)
   # Every other room has someone home: kind 32 is dark glass by day and warm after dusk.
   box(px-.43,yf,out-.022,px+.43,yf+.82,out+.022,(.22,.26,.27),32. if (len(HOUSES)+i+(zf==z0))%3 else 7.)
   for xx in (px-.49,px+.37):box(xx,yf-.04,out-.036,xx+.115,yf+.85,out+.036,CHALK)
   box(px-.54,yf-.08,out-.07,px+.54,yf+.036,out+.07,(.58,.53,.44))
  box(x-.34,floor+.12,zf-.04,x+.34,floor+1.67,zf+.04,(.27,.31,.29),7.)
 for side_,xf in enumerate((x0,x1)):
  out=xf+(-.035 if side_==0 else .035);yf=floor+1.42
  box(out-.022,yf,z-.43,out+.022,yf+.82,z+.43,(.22,.26,.27),32. if (len(HOUSES)+side_)%2 else 7.)
  for zz_ in (z-.49,z+.37):box(out-.036,yf-.04,zz_,out+.036,yf+.85,zz_+.115,CHALK)
  box(out-.07,yf-.08,z-.54,out+.07,yf+.036,z+.54,(.58,.53,.44))
 # Three shallow steps at the door, so slabs meet the hill grade.
 for q in range(3):box(x-.55,floor-.30,z0-.76+q*.20,x+.55,floor-.18+q*.14,z0-.56+q*.20,(.58,.53,.44))
for row in ((12.3,113.5,4.4,3.5,3.45,(.72,.62,.49),False),(18.1,113.6,4.1,3.3,3.15,(.65,.55,.44),True),(16,123.7,4.7,3.5,3.58,(.69,.69,.57),False),(21.7,125.3,4.2,3.9,3.35,(.59,.63,.58),False),(31.2,128.9,4.5,3.7,3.53,(.74,.65,.50),True),(26.5,110.7,4.3,3.45,3.2,(.65,.57,.47),False),(35.8,119.5,3.75,3.6,3.33,(.63,.65,.54),False)):
 x,z,w,d,*_=row
 if min(gap((x+a*w*.5,z+b*d*.5)) for a in (-1,1) for b in (-1,1))>4.35:house(*row)
# Low, irregular olive crowns and stepped trunks, mariners' fence at the overlook.
def leaf(x,y,z,k):
 for j in range(7):
  angle=j*math.tau/7;nxt=(j+1)*math.tau/7
  a=(x+math.cos(angle)*k,y+rng.uniform(-.16,.15)*k,z+math.sin(angle)*k*.75)
  b=(x+math.cos(nxt)*k,y+rng.uniform(-.16,.15)*k,z+math.sin(nxt)*k*.75)
  col=(rng.uniform(.30,.39),rng.uniform(.35,.44),rng.uniform(.19,.27))
  tri((x-.28*k,y+.59*k,z),b,a,col,kind=2.);tri((x+.12*k,y-.46*k,z),a,b,col,kind=2.)
def olive(x,z,k):
 y=H(x);box(x-.10*k,y,z-.11*k,x+.10*k,y+1.42*k,z+.11*k,(.42,.34,.23),9.,True)
 for dx,dz,s in ((-.36,.1,.67),(.49,.28,.63),(.06,-.32,.64),(.04,.17,.79)):
  leaf(x+dx*k,y+(1.45+abs(dx)*.5)*k,z+dz*k,k*s)
for x,z,k in [(-6,105,.8),(-3,126,.93),(1,140,1.22),(30,97,.95),(43,101,1.1),(49,132,.95),(49,138,1.1),(39,146,.9),(3,145,.96),(27,134,.85),(10,121,.74),(21,119,.8)]:
 if gap((x,z))>4.6:olive(x,z,k)
# A small raised seat along the overlook and a road sign made from local glyphs.
for z in (127.1,130.5):
 box(49.5,12.01,z-.1,49.63,12.42,z+.12,(.33,.32,.29),7.);box(51.1,12.01,z-.1,51.23,12.42,z+.12,(.33,.32,.29),7.)
 box(49.40,12.37,z-.19,51.35,12.47,z+.22,(.59,.47,.38),9.);box(49.40,12.60,z+.11,51.35,12.75,z+.20,(.59,.47,.38),9.);rows.append(f'block 49.40 12.0 {z-.19:.3f} 51.35 12.75 {z+.22:.3f}')
font={'R':(30,17,30,20,18,17),'I':(14,4,4,4,4,14),'D':(30,17,17,17,17,30),'G':(14,16,19,17,17,14),'E':(31,16,30,16,16,31),'L':(16,16,16,16,16,31),'O':(14,17,17,17,17,14),'K':(17,18,28,18,17,17),'U':(17,17,17,17,17,14),'T':(31,4,4,4,4,4)}
def sign(x,z,text):
 y=H(x);box(x-.07,y,z-.055,x+.07,y+1.77,z+.055,(.52,.52,.48),7.,True)
 half=len(text)*.135;box(x-half,y+1.45,z-.042,x+half,y+1.94,z+.043,(.20,.32,.29),7.)
 for i,c in enumerate(text):
  for row,bits in enumerate(font.get(c,())):
   for j in range(5):
    if bits&(16>>j):
     px=x-half+.038+i*.27+j*.039;py=y+1.83-row*.042
     quad((px,py,z+.045),(px+.037,py,z+.045),(px+.037,py+.039,z+.045),(px,py+.039,z+.045),(.84,.85,.74),(0,0,1),7.)
sign(48,126.9,'LOOKOUT')
# Street furniture: lamps with arms over the lane, timber utility poles with wires, three painted boards.
from PIL import Image, ImageDraw, ImageFont
def block(x0,y0,z0,x1,y1,z1):rows.append(f'block {x0:.3f} {y0:.3f} {z0:.3f} {x1:.3f} {y1:.3f} {z1:.3f}')
def beam(a,b,half,tall,col,kind=4.):
 # A bar between two points, any heading. Both faces of every side are solid.
 dx,dz=b[0]-a[0],b[2]-a[2];l=math.hypot(dx,dz) or 1;nx,nz=-dz/l*half,dx/l*half
 v=[(p[0]+sx*nx,p[1]+h,p[2]+sx*nz) for p in (a,b) for sx in (-1,1) for h in (0,tall)]
 for ids in ((0,1,3,2),(4,6,7,5),(1,5,7,3),(0,2,6,4),(0,4,5,1),(2,3,7,6)):
  q=[v[i] for i in ids];quad(*q,col,kind=kind);quad(q[3],q[2],q[1],q[0],col,kind=kind)
STEEL=(.20,.22,.21);TIMBER=(.36,.27,.18);WIRE=(.0913,.0917,.0919)
def free(x,z,road):
 if gap((x,z))<road or x>53.6 or x<1. or z<96.4 or z>147.6:return False
 if x>43.6 and 114.8<z<127.4:return False
 if 45.8<x<51.8 and 126.4<z<140.8:return False
 if 8.<x<20. and (z<104. or z>137.):return False  # keep the boards readable from the road
 if x>43. and 101.<z<112.:return False
 return all(not(a-.6<x<c+.6 and b-.6<z<d+.6) for a,b,c,d in HOUSES)
def lamp(px,pz,tx,tz):
 y=H(px);d=math.hypot(tx-px,tz-pz);ux,uz=(tx-px)/d,(tz-pz)/d
 box(px-.08,y-.1,pz-.08,px+.08,y+3.92,pz+.08,STEEL,4.)
 beam((px,y+3.82,pz),(tx,y+3.82,tz),.07,.11,STEEL)
 beam((tx-ux*.20,y+3.72,tz-uz*.20),(tx+ux*.20,y+3.72,tz+uz*.20),.16,.11,(.95,.86,.62),6.)
 block(px-.13,y-.1,pz-.13,px+.13,y+4.1,pz+.13);rows.append(f'lamp {tx:.3f} {y+3.98:.3f} {tz:.3f}')
def place(at,offset,road,flip=True):
 i=min(range(len(track)),key=lambda k:abs(arc[k]-at));q,n=track[i],side[i]
 out=1 if (q[0]-20)*n[0]+(q[1]-121)*n[1]>0 else -1
 for sgn in (out,-out) if flip else (out,):
  x,z=q[0]+n[0]*offset*sgn,q[1]+n[1]*offset*sgn
  if free(x,z,road):return x,z,q,n,sgn,i
lamps=[];at=9.
while at<arc[-1]-4:
 found=place(at,RHW+.95,RHW+.8)
 if found:
  x,z,q,n,sgn,i=found
  if all(math.dist((x,z),o)>9 for o in lamps):
   lamp(x,z,q[0]+n[0]*(RHW-.35)*sgn,q[1]+n[1]*(RHW-.35)*sgn);lamps.append((x,z))
 at+=17.
for px,pz,tz in ((-6.,110.8,112.9),(-7.,123.2,121.1)):lamp(px,pz,px,tz)
poles=[];at=4.;last=-99.
while at<arc[-1]-4:
 found=place(at,RHW+1.35,RHW+1.15,False)
 if found and at-last>=12.:
  x,z=found[0],found[1]
  if all(math.dist((x,z),o)>2.5 for o in lamps):
   a=found[2];n=found[3];y=H(x)
   box(x-.10,y-.1,z-.10,x+.10,y+6.5,z+.10,TIMBER,9.);block(x-.14,y-.1,z-.14,x+.14,y+6.5,z+.14)
   arms=[(x+n[0]*k,y+6.28,z+n[1]*k) for k in (-.62,.62)]
   beam(arms[0],arms[1],.055,.10,TIMBER,9.)
   tips=[(x+n[0]*k,y+6.42,z+n[1]*k) for k in (-.52,.52)]
   for tip in tips:box(tip[0]-.035,tip[1]-.05,tip[2]-.035,tip[0]+.035,tip[1]+.08,tip[2]+.035,(.45,.62,.60),7.)
   poles.append((at,x,z,tips));last=at
 at+=1.
wires=0
for (s0,x0,z0,a),(s1,x1,z1,b) in zip(poles,poles[1:]):
 if math.dist((x0,z0),(x1,z1))>27:continue
 # Keep the two conductors from crossing when the pole heading flips.
 if math.dist(a[0],b[0])+math.dist(a[1],b[1])>math.dist(a[0],b[1])+math.dist(a[1],b[0]):b=b[::-1]
 for p,q in zip(a,b):
  pts=[tuple(u+(v-u)*k/6-(.34*4*(k/6)*(1-k/6) if j==1 else 0) for j,(u,v) in enumerate(zip(p,q))) for k in range(7)]
  for m,nxt in zip(pts,pts[1:]):beam(m,nxt,.012,.024,WIRE,7.)
 wires+=1
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def lettering(at,text,u0,u1,v0,v1,col):
 font=ImageFont.truetype(FONT,22);l,t,r,b=font.getbbox(text);im=Image.new('1',(r-l,b-t),0);ImageDraw.Draw(im).text((-l,-t),text,font=font,fill=1)
 w,h=im.size;sx,sy=(u1-u0)/w,(v1-v0)/h;px=im.load()
 for row in range(h):
  k=0
  while k<w:
   if not px[k,row]:k+=1;continue
   e=k
   while e<w and px[e,row]:e+=1
   quad(at(u0+k*sx,v1-(row+1)*sy),at(u0+e*sx,v1-(row+1)*sy),at(u0+e*sx,v1-row*sy),at(u0+k*sx,v1-row*sy),col,kind=7.);k=e
def billboard(x,z,facing,top,bottom,back,ink,accent):
 nx,nz=facing;rx,rz=nz,-nx;W,HH=6.2,2.7
 ends=[(x+rx*k,z+rz*k) for k in (-W*.36,W*.36)]
 floor=max(H(x-rx*W/2),H(x+rx*W/2))+1.9
 for px,pz in ends:
  box(px-.11,H(px)-.1,pz-.11,px+.11,floor+.2,pz+.11,STEEL,4.);block(px-.15,H(px)-.1,pz-.15,px+.15,floor+.2,pz+.15)
 at=lambda d:(lambda u,v:(x+rx*u+nx*d,floor+v,z+rz*u+nz*d))
 def slab(u0,u1,v0,v1,d,c):
  f=at(d);q=(f(u0,v0),f(u1,v0),f(u1,v1),f(u0,v1));quad(*q,c,(nx,0,nz),7.)
 beam((x-rx*W/2,floor,z-rz*W/2),(x+rx*W/2,floor,z+rz*W/2),.09,HH,(.30,.31,.30),4.)
 slab(-W/2+.1,W/2-.1,.1,HH-.1,.10,back);slab(-W/2+.3,W/2-.3,1.02,1.12,.112,accent)
 fit=lambda t,max_w,hh:min(max_w,hh*ImageFont.truetype(FONT,22).getbbox(t)[2]/17.)/2
 a=fit(top,W-.8,1.0);lettering(at(.125),top,-a,a,1.35,2.35,ink)
 b=fit(bottom,W-1.2,.52);lettering(at(.125),bottom,-b,b,.34,.82,accent)
billboard(14.,97.0,(0,1),'SEA BREEZE','ICE COLD SODA',(.10,.30,.45),(.93,.92,.84),(.96,.70,.22))
billboard(14.,147.0,(0,-1),'NADIA\'S BAKERY','HOT BREAD ALL DAY',(.55,.18,.12),(.96,.90,.74),(.98,.76,.34))
billboard(50.5,106.5,(-1,0),'RIDGE MOTORS','DRIVE IT HOME',(.86,.82,.68),(.13,.20,.22),(.66,.20,.14))
# A corner cafe on the north side of the loop, with a counter window, awning and terrace.
def cafe():
 x0,x1,z0,z1=16.2,21.8,129.8,132.8;fl=max(H(x0),H(x1))
 box(x0-.15,H(x0)-.2,z0-.15,x1+.15,fl+.12,z1+.15,MORTAR,9.)
 box(x0,fl,z0,x1,fl+3.3,z1,(.82,.74,.58),2.);block(x0,H(x0)-.2,z0,x1,fl+3.3,z1)
 box(x0-.14,fl+3.24,z0-.14,x1+.14,fl+3.5,z1+.14,(.36,.24,.19),9.)
 # Serving window and door, both lit after dusk.
 box(x0+.45,fl+1.05,z1-.02,x0+3.3,fl+2.25,z1+.03,(.24,.29,.30),32.)
 for k in (.45,1.40,2.35,3.30):box(x0+k-.035,fl+1.05,z1,x0+k+.035,fl+2.25,z1+.07,CHALK)
 box(x0+.3,fl+.96,z1,x0+3.45,fl+1.07,z1+.28,(.45,.30,.19),9.)
 box(x1-1.6,fl+.12,z1-.02,x1-.55,fl+2.3,z1+.035,(.20,.34,.34),7.)
 box(x1-1.46,fl+1.2,z1+.02,x1-.69,fl+2.14,z1+.05,(.26,.30,.30),32.)
 # Striped awning, then the name above it.
 n=12;step=(x1-x0-.1)/n
 for k in range(n):
  a,b=x0+.05+k*step,x0+.05+(k+1)*step;c=(.66,.19,.13) if k%2==0 else (.90,.85,.72)
  p=((a,fl+2.62,z1),(b,fl+2.62,z1),(b,fl+2.30,z1+1.05),(a,fl+2.30,z1+1.05));quad(*p,c,kind=7.);quad(p[3],p[2],p[1],p[0],c,kind=7.)
  quad((a,fl+2.14,z1+1.05),(b,fl+2.14,z1+1.05),(b,fl+2.30,z1+1.05),(a,fl+2.30,z1+1.05),c,(0,0,1),7.)
 box(x0+1.0,fl+2.68,z1,x1-1.0,fl+3.2,z1+.06,(.15,.25,.23),7.)
 lettering(lambda u,v:(u,v,z1+.075),'RIDGE CAFE',x0+1.2,x1-1.2,fl+2.75,fl+3.13,(.95,.90,.72))
 # Round-topped tables with two stools each, standing on the slope.
 for tx in (16.4,19.0,21.6):
  tz=134.0;y=H(tx)
  box(tx-.05,y-.05,tz-.05,tx+.05,y+.74,tz+.05,STEEL,4.)
  ring=[(tx+.46*math.cos(k*math.tau/8),y+.76,tz+.46*math.sin(k*math.tau/8)) for k in range(8)]
  for k in range(8):tri((tx,y+.76,tz),ring[(k+1)%8],ring[k],(.84,.82,.75),(0,1,0),7.)
  for sx in (-.75,.75):
   box(tx+sx-.04,H(tx+sx)-.05,tz-.04,tx+sx+.04,y+.44,tz+.04,STEEL,4.)
   box(tx+sx-.2,y+.44,tz-.2,tx+sx+.2,y+.51,tz+.2,(.20,.33,.36),7.)
  block(tx-.9,y-.05,tz-.4,tx+.9,y+.8,tz+.4)
 rows.append(f'lamp {19.0:.3f} {fl+3.02:.3f} {133.5:.3f}')
 box(18.86,fl+3.02,z1,19.14,fl+3.12,z1+.75,STEEL,4.);box(18.82,fl+2.93,z1+.62,19.18,fl+3.03,z1+.92,(.95,.86,.62),6.)
cafe()
print('lamps',len(lamps)+2,'poles',len(poles),'wire spans',wires)
# Triangle mesh and its exact walk/road/ramp/collision definitions.
head=['district -10 96 55 149 Terrace Ridge','mesh terrace_ridge.rwg','walk -14 112 -10 122','walk -10 96 55 149','drive -14 112 -4.5 122','drive 44.7 116 53 126',
 'ramp_x -10 96 34 149 5.5 12.0','flat 34 96 55 149 12.0',
 'sidewalk_loop 46.7 131.0 48.3 140.0 0.7 0.84 1 2.4',
 'sidewalk_loop 46.7 131.0 48.3 140.0 0.7 0.81 1 10.7',
 'sidewalk_loop 25.6 114.4 31.8 121.8 0.8 1.0 1 3.0',
 'sidewalk_loop 16.0 135.0 24.4 136.4 0.65 0.78 1 6.0',
 'parked_sedan sage 50.65 120.55 90 -2.39 -0.008 -1.065 2.39 1.446 1.065']
(root/'terrace_ridge.txt').write_text('\n'.join(head+rows)+'\n')
data=bytearray(struct.pack('<II',0x32574752,len(mesh)))
for tex,vs in mesh.items():
 data+=struct.pack('<II',tex,len(vs))
 for v in vs:data+=struct.pack('<12f',*v)
(root/'terrace_ridge.rwg').write_bytes(data)
# Route waypoints for the deterministic driving proof; use about 55 rather than every tessellation point.
Path(sys.argv[2]).write_text(''.join('{%.4ff,0.f,%.4ff},\n'%q for q in track[2::2]))
print(len(track),sum(len(v) for v in mesh.values())//3,len(data))
# A tall city warehouse stood where the ridge now is and poked through it. Take it out of the seafront copy.
def strip(path):
 d=path.read_bytes();magic,n=struct.unpack_from('<II',d);o=8;out=bytearray(struct.pack('<II',magic,n));gone=0
 for _ in range(n):
  t,c=struct.unpack_from('<II',d,o);o+=8;keep=bytearray();k=0
  for i in range(0,c,3):
   chunk=d[o+48*i:o+48*(i+3)];v=[struct.unpack_from('<3f',chunk,48*j) for j in range(3)]
   if all(25.3<p[0]<37.3 and 110.0<p[2]<120.1 for p in v) and max(p[1] for p in v)>.2:gone+=1
   else:keep+=chunk;k+=3
  o+=48*c;out+=struct.pack('<II',t,k)+keep
 path.write_bytes(out);print('removed warehouse triangles',gone)
strip(root/'market_open_sea.rwg')

# Spray-painted marks, drawn here from their shapes and turned into flat paint (no texture needed).
import numpy as np,random
from PIL import Image,ImageDraw,ImageFilter
def _spray(im,seed,drips,invert=False):
    r=random.Random(seed);d=ImageDraw.Draw(im);a=np.array(im);ys,xs=np.nonzero(a>128);W,H=im.size
    for k in range(drips):   # runs of paint under the strokes
        i=r.randrange(len(xs));x=int(xs[i])
        y=int(ys[xs==x].max());L=r.randint(H//30,H//9);w=r.randint(5,9)
        d.line([(x,y-6),(x,y+L)],fill=255,width=w);d.ellipse([x-w//2-1,y+L-w,x+w//2+1,y+L+2],fill=255)
    for k in range(110):
        i=r.randrange(len(xs));x,y=int(xs[i])+r.gauss(0,9),int(ys[i])+r.gauss(0,9);s=r.uniform(1,3.5);d.ellipse([x-s,y-s,x+s,y+s],fill=255)
    return im
def _lines(size,strokes,w,dots=(),rad=0):
    im=Image.new('L',size,0);d=ImageDraw.Draw(im)
    for s in strokes:
        d.line(s,fill=255,width=w,joint='curve')
        for x,y in (s[0],s[-1]):d.ellipse([x-w/2,y-w/2,x+w/2,y+w/2],fill=255)
    for x,y in dots:d.ellipse([x-rad,y-rad,x+rad,y+rad],fill=255)
    return im
def chevrons():
    im=_lines((340,590),[[(72,215),(166,62),(260,232)],[(68,380),(160,540),(254,380)]],38,[(163,224),(161,300),(159,378)],22)
    return _spray(im,3,4)
def zigzag():
    im=_lines((200,280),[[(98,30),(38,108),(118,167)],[(101,93),(172,158),(101,255)]],17,[(98,30)],13)
    return _spray(im,5,2)
def skull():
    im=Image.new('L',(400,540),0);d=ImageDraw.Draw(im)
    d.ellipse([52,24,348,292],fill=255)
    d.polygon([(52,170),(348,170),(336,268),(288,300),(276,352),(124,352),(112,300),(64,268)],fill=255)
    for x,L,w in ((132,110,30),(172,160,28),(214,132,28),(254,96,26)):
        d.polygon([(x,330),(x+w,330),(x+w*.72,352+L),(x+w*.3,352+L)],fill=255);d.ellipse([x+w*.22,340+L,x+w*.8,366+L],fill=255)
    d.polygon([(70,150),(180,212),(166,246),(108,252),(78,220)],fill=0)      # eyes, frowning
    d.polygon([(330,150),(220,212),(234,246),(292,252),(322,220)],fill=0)
    d.polygon([(200,232),(224,292),(206,284),(200,296),(194,284),(176,292)],fill=0)
    d.polygon([(100,285),(140,296),(118,306)],fill=0);d.polygon([(300,285),(260,296),(282,306)],fill=0)
    for x in (165,207,248):d.polygon([(x-6,322),(x+6,322),(x+2,372),(x-2,372)],fill=0)
    r=random.Random(9)
    for k in range(380):
        x,y=r.gauss(200,105),r.gauss(95,70)
        if not(60<x<340 and 140<y<300):s=r.uniform(1,4) if y<190 else 1.2;d.ellipse([x-s,y-s,x+s,y+s],fill=255)
    return im
def rects(im,rows):
    """boxes (u0,v0,u1,v1) in 0..1 covering the painted cells, identical rows merged"""
    W,H=im.size;cols=max(8,int(round(rows*W/H)))
    g=np.array(im.filter(ImageFilter.BoxBlur(1)).resize((cols,rows),Image.BOX))>100
    open_,out={},[]
    for y in range(rows+1):
        runs=set();x=0
        while y<rows and x<cols:
            if g[y,x]:
                a=x
                while x<cols and g[y,x]:x+=1
                runs.add((a,x))
            else:x+=1
        for k in list(open_):
            if k not in runs:out.append((k[0]/cols,open_.pop(k)/rows,k[1]/cols,y/rows))
        for k in runs:open_.setdefault(k,y)
    return out,cols/rows
MARKS={'chevrons':(rects(chevrons(),84),(.025,.022,.028)),'zigzag':(rects(zigzag(),64),(.025,.022,.028)),'skull':(rects(skull(),76),(.93,.92,.89))}
def _edge(im):return im.filter(ImageFilter.MaxFilter(17))
for _n,_f,_r in (('chevrons',chevrons,84),('zigzag',zigzag,64)):MARKS[_n+'_edge']=(rects(_edge(_f()),_r),(.70,.72,.74))

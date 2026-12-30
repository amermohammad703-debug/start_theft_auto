import numpy as np
from PIL import Image,ImageDraw,ImageFont
# contrast, saturation, shadow tint, highlight tint, gain  (same per-pixel math as the in-game grade)
G={'4':(.30,1.30,(.070,-.020,.085),(.090,-.035,.035),(1.03,.97,1.04)),   # pink/purple evening
   '5':(.45,.72,(-.035,.030,-.015),(-.040,.050,-.050),(.95,1.04,.92)),   # green
   '6':(.20,1.05,(.075,.025,-.040),(.110,.035,-.120),(1.08,.99,.85)),    # orange heat
   '7':(.60,0.0,(0,0,0),(0,0,0),(1.02,1.02,1.02))}                       # black and white
def grade(a,p):
    k,sat,sh,hi,gain=p
    c=a*(1-k)+a*a*(3-2*a)*k
    l=(c@np.array([.2126,.7152,.0722]))[...,None]
    c=l+(c-l)*sat
    c=c+np.array(sh)*(1-l)**2+np.array(hi)*l*l
    return np.clip(c*np.array(gain),0,1)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',42)
src=[np.asarray(Image.open(f'grade-{n}.ppm').convert('RGB').resize((640,360),Image.LANCZOS),float)/255 for n in ('day','night')]
sheet=Image.new('RGB',(2560,724))
for j,(name,p) in enumerate(G.items()):
    out=Image.new('RGB',(640,724),'black')
    for i,a in enumerate(src): out.paste(Image.fromarray((grade(a,p)*255+.5).astype(np.uint8)),(0,i*364))
    d=ImageDraw.Draw(out);d.rectangle((8,8,62,62),fill='black');d.text((20,10),name,fill='white',font=font)
    out.save(f'look-{name}.jpg',quality=82);sheet.paste(out,(j*640,0))
sheet.resize((1600,452)).save('looks-check2.jpg')

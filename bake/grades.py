import numpy as np
from PIL import Image,ImageDraw,ImageFont
# contrast, saturation, shadow tint, highlight tint, gain  (per-pixel; same math is shader-ready)
G={'1':(.45,1.12,(-.035,.020,.055),(.065,.015,-.055),(1,1,1)),
   '2':(.25,1.18,(.050,.015,-.015),(.045,.022,-.045),(1.04,1.0,.93)),
   '3':(.55,.62,(-.010,.012,.030),(-.012,.004,.015),(.95,.98,1.0))}
def grade(a,p):
    k,sat,sh,hi,gain=p
    c=a*(1-k)+a*a*(3-2*a)*k
    l=(c@np.array([.2126,.7152,.0722]))[...,None]
    c=l+(c-l)*sat
    c=c+np.array(sh)*(1-l)**2+np.array(hi)*l*l
    return np.clip(c*np.array(gain),0,1)
try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',42)
except Exception: font=ImageFont.load_default()
src=[np.asarray(Image.open(f'grade-{n}.ppm').convert('RGB').resize((640,360),Image.LANCZOS),float)/255 for n in ('day','night')]
for name,p in [('0',None)]+list(G.items()):
    out=Image.new('RGB',(640,724),'black')
    for i,a in enumerate(src):
        out.paste(Image.fromarray(((a if p is None else grade(a,p))*255+.5).astype(np.uint8)),(0,i*364))
    d=ImageDraw.Draw(out);label='now' if p is None else name
    d.rectangle((8,8,128 if p is None else 62,62),fill='black');d.text((20,10),label,fill='white',font=font)
    out.save(f'look-{name}.jpg',quality=82)

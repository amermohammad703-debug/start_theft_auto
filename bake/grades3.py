import numpy as np
from PIL import Image,ImageDraw,ImageFont
# gamma, contrast, saturation, shadow tint, highlight tint, gain (all per-pixel, shader-ready)
G={'A':(.92,.42,.90,(-.022,.004,.034),(.034,.010,-.024),1.07),
   'B':(.91,.62,.84,(-.040,.006,.058),(.058,.016,-.038),1.10),
   'C':(.85,.30,.96,(-.008,.008,.022),(.040,.022,-.014),1.11),
   'now':(1.0,.45,1.12,(-.035,.020,.055),(.065,.015,-.055),1.0)}
def grade(a,p):
    gm,k,sat,sh,hi,gain=p
    a=a**gm
    c=a*(1-k)+a*a*(3-2*a)*k
    l=(c@np.array([.2126,.7152,.0722]))[...,None]
    c=l+(c-l)*sat
    c=c+np.array(sh)*(1-l)**2+np.array(hi)*l*l
    return np.clip(c*gain,0,1)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',42)
src=[np.asarray(Image.open(f'grade-{n}.ppm').convert('RGB').resize((640,360),Image.LANCZOS),float)/255 for n in ('day','night')]
sheet=Image.new('RGB',(2560,724))
for j,(name,p) in enumerate(G.items()):
    out=Image.new('RGB',(640,724),'black')
    for i,a in enumerate(src): out.paste(Image.fromarray((grade(a,p)*255+.5).astype(np.uint8)),(0,i*364))
    d=ImageDraw.Draw(out);w=d.textlength(name,font=font);d.rectangle((8,8,w+34,62),fill='black');d.text((20,10),name,fill='white',font=font)
    out.save(f'avengers-{name}.jpg',quality=84);sheet.paste(out,(j*640,0))
sheet.resize((1600,452)).save('looks-check3.jpg')

import json,subprocess,re,urllib.request,time,os
import numpy as np
rows=[json.loads(l) for l in open('found.txt')]
rows=[r for r in rows if 'engine and exhaust' in r[0] or 'Tarpan239Dvandriving' in r[0]]
UA={'User-Agent':'SaltHarborGame/0.1 (https://example.org/salt-harbor; game prototype) python-urllib'}
R=16000;out=[];t0=time.time()
os.makedirs('raw',exist_ok=True);os.makedirs('clips',exist_ok=True)
def get(i,r):
    f=f'raw/{i}.opus'
    if not os.path.exists(f):
        for a in range(2):
            try:
                data=urllib.request.urlopen(urllib.request.Request(r[4].split('?')[0],headers=UA),timeout=20).read();open(f,'wb').write(data);break
            except Exception as e:time.sleep(2+2*a)
    return f
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(3) as ex: files=list(ex.map(lambda a:get(*a),enumerate(rows)))
n=0
for r,f in zip(rows,files):
    if not os.path.exists(f):continue
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-t','200','-i',f,'-ac','1','-ar',str(R),'-f','s16le','-'],capture_output=True).stdout,np.int16).astype(float)/32768
    if len(x)<R*7:continue
    h=R//10;e=np.array([np.sqrt(np.mean(x[i:i+h]**2)) for i in range(0,len(x)-h,h)])
    z=np.array([np.mean(np.abs(np.diff(np.sign(x[i:i+h]))))/2 for i in range(0,len(x)-h,h)])
    ref=np.percentile(e,95);on=e>ref*.12
    best=None
    for s in range(0,len(e)-70,5):
        w=e[s:s+70]
        if on[s:s+70].mean()<.95:continue
        # loud, with a clear rise and fall (revving), and low-pitched rather than talk or wind
        score=np.std(np.log(w+1e-4))+.8*min(1,w.mean()/ref)-3*z[s:s+70].mean()
        if best is None or score>best[0]:best=(score,s)
    if best is None:continue
    s=best[1]/10;n+=1
    car=re.sub(r'^File:| - engine.*|\.ogg$','',r[0]).replace('WWS FSRTarpan239Dvandriving','FSR Tarpan van (driving)')
    name=f'clips/engine-{n:02d}.m4a'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(s),'-t','7','-i',f,'-ac','1','-af','loudnorm=I=-18:TP=-2,afade=t=in:d=0.1,afade=t=out:st=6.7:d=0.3','-ar','24000','-b:a','56k',name])
    out.append([n,car,r[1],r[0],s,os.path.getsize(name)])
    if n==20:break
json.dump(out,open('clips.json','w'),indent=1)
for o in out:print(o[0],o[1],o[2],o[4],o[5])

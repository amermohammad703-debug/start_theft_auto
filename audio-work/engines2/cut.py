import json,subprocess,os,re
import numpy as np
d=json.load(open('pages.json'));R=16000;out=[]
os.makedirs('clips',exist_ok=True)
for i,v in d.items():
    if not all('publicdomain/zero' in l for l in v['lic']) or not v['lic']:continue
    f=f'raw/{i}.mp3'
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(R),'-f','s16le','-'],capture_output=True).stdout,np.int16).astype(float)/32768
    h=R//10;e=np.array([np.sqrt(np.mean(x[k:k+h]**2)) for k in range(0,len(x)-h,h)])
    lo=[];
    for k in range(0,len(x)-h,h):
        s=np.abs(np.fft.rfft(x[k:k+h]))**2;lo.append(s[2:80].sum()/(s.sum()+1e-9))  # share of energy 20-800 Hz
    lo=np.array(lo);L=min(80,len(e))
    ref=np.percentile(e,97)
    best=None
    for s in range(0,len(e)-L+1,3):
        w=e[s:s+L];on=w>ref*.08
        if on.mean()<.8 and s+L<len(e):continue
        # engine-like (low tones), some rise and fall, little dead air
        score=2.5*lo[s:s+L][on].mean()+.6*min(1.2,np.std(np.log(w+1e-3)))+.5*on.mean() if on.any() else 0
        if best is None or score>best[0]:best=(score,s,float(lo[s:s+L][on].mean()) if on.any() else 0)
    if best is None:best=(0,0,0)
    out.append(dict(id=i,start=best[1]/10,len=L/10,lowshare=round(best[2],2),**v))
json.dump(out,open('seg.json','w'))
for o in out:print(o['id'],o['start'],o['len'],o['lowshare'],o['title'][:45])

import json,subprocess,glob,os
import numpy as np
seg=json.load(open('pages.json'))
pick={41:'748027',42:'482664',43:'369053',44:'186940',45:'522225',46:'349170',47:'216563',48:'349171',49:'679693',50:'54909'}
R=32000
def load(f):
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(R),'-af','highpass=f=40','-f','s16le','-'],capture_output=True,check=True).stdout,np.int16).astype(np.float64)/32768
def steady(x):
    H=R//10;F=2048;N=int(min(R*1.2,max(R*.5,len(x)-F-H)))
    spec=[];en=[]
    for k in range(0,len(x)-F,H):
        s=np.abs(np.fft.rfft(x[k:k+F]*np.hanning(F)));en.append(np.sqrt(np.mean(x[k:k+F]**2)))
        spec.append(s[:200]/(np.linalg.norm(s[:200])+1e-9))
    spec=np.array(spec);en=np.array(en);ref=np.percentile(en,90);n=N//H
    best=None
    for s in range(0,len(en)-n):
        w=en[s:s+n]
        if w.min()<ref*.12:continue
        flux=np.mean(np.linalg.norm(np.diff(spec[s:s+n],axis=0),axis=1))
        cost=flux+1.2*np.std(w)/w.mean()+.25*max(0,w.mean()/ref-.6)  # steady, and idle-like rather than flat out
        if best is None or cost<best[0]:best=(cost,s*H)
    s=best[1] if best else 0
    if len(x)<R*2.5: s,N=0,len(x)
    l=x[s:s+N].copy();l/=np.sqrt(np.mean(l**2))+1e-9
    return l*.13,s/R
# (seconds, rate at start, rate at end, loudness): idle, two blips, four gears, lift off, two downshifts, idle
plan=[(1.4,.85,.85,.6),(.35,.85,1.5,.85),(.5,1.5,.85,.7),(.3,.85,1.6,.9),(.6,1.6,.85,.7),
      (1.5,.95,1.85,1),(.12,1.85,1.3,.45),(1.4,1.3,1.9,1),(.12,1.9,1.4,.45),(1.5,1.4,1.95,1),(.12,1.95,1.5,.45),(1.6,1.5,1.9,1),
      (1.2,1.9,1.45,.55),(.15,1.45,1.75,.7),(.7,1.75,1.3,.55),(.15,1.3,1.6,.7),(.8,1.6,.9,.55),(1.0,.85,.85,.6)]
def render(loop):
    rate=np.concatenate([np.linspace(a,b,int(t*R),endpoint=False) for t,a,b,g in plan])
    gain=np.concatenate([np.full(int(t*R),g) for t,a,b,g in plan])
    k=np.ones(int(.04*R))/int(.04*R);gain=np.convolve(gain,k,'same');rate=np.convolve(np.pad(rate,len(k),'edge'),k,'same')[len(k):-len(k)]
    L=len(loop);pos=np.cumsum(rate)
    out=0
    for off in (0,.5):
        p=(pos+off*L)%L
        out=out+np.interp(p,np.arange(L),loop,period=L)*np.sin(np.pi*p/L)  # two heads hide each other's seam
    y=np.tanh(out*gain*1.6)*.7
    y[:800]*=np.linspace(0,1,800);y[-4000:]*=np.linspace(1,0,4000)
    return y
for n,i in pick.items():
    loop,at=steady(load(f'raw/{i}.mp3'));y=render(loop)
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(R),'-ac','1','-i','-','-b:a','64k',f'driven3/{n}-in-game.m4a'],input=(y*32767).astype(np.int16).tobytes(),check=True)
    print(n,'loop from',round(at,1),'s; secs',round(len(y)/R,1))

L=["Engine clips 41-50: each recording's page on Freesound says CC0 1.0 (public domain), https://creativecommons.org/publicdomain/zero/1.0/ . Read Dec 26.",
"Changes: short loop cut from the recording, pitch and loudness driven to imitate idle, revs and gear changes, AAC.",""]
for n,i in pick.items(): L.append(f"{n}. \"{seg[i]['title']}\" by {seg[i]['user']} | {seg[i]['url']}")
open('CREDITS-41-50.txt','w').write('\n'.join(L)+'\n')

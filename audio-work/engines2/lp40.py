import subprocess,numpy as np
R=24000
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','raw/669623.mp3','-ac','1','-ar',str(R),'-af','highpass=f=30','-f','s16le','-'],capture_output=True).stdout,np.int16)/32768
def f0(w,lo,hi):
    s=np.fft.rfft(w,16384);ac=np.fft.irfft(np.abs(s)**2);a,b=int(R/hi),int(R/lo);j=a+np.argmax(ac[a:b]);return R/j,ac[j]/ac[0]
def best(t0,t1,dur,lo,hi):
    out=None
    for s in np.arange(t0,t1-dur,.05):
        fr=[f0(x[int((s+k)*R):int((s+k)*R)+2048],lo,hi) for k in np.arange(0,dur-.09,.05)]
        f=np.array([a for a,b in fr]);c=np.mean([b for a,b in fr]);e=np.array([np.std(x[int((s+k)*R):int((s+k)*R)+1200]) for k in np.arange(0,dur,.05)])
        cost=np.std(f)/np.median(f)+np.std(e)/e.mean()-.5*c
        if out is None or cost<out[0]:out=(cost,s,float(np.median(f)))
    return out
def seamless(s,dur,f):
    per=R/f;n=int(round(round(dur*R/per)*per));X=int(.06*R);a=int(s*R)
    seg=x[a:a+n+X].copy();t=np.linspace(0,np.pi/2,X)
    seg[:X]=seg[:X]*np.sin(t)+seg[n:n+X]*np.cos(t)
    l=seg[:n];return l/np.sqrt(np.mean(l**2))*.14
_,s1,f1=best(20,31,1.7,25,40);_,s2,f2=best(39.6,42,.7,100,200)
print('idle',s1,f1,'mid',s2,f2)
loops=[seamless(s1,1.6,f1),seamless(s2,.65,f2)]
with open('/tmp/salt-android/app/src/engine_loops.hpp','a') as h:
    h.write("// Freesound 669623, Mini Cooper S contact recording by TheLittleCrow, CC0 1.0: used for pickups and trucks.\n")
    h.write(f"static constexpr float truckIdleHz={f1:.2f}f,truckMidHz={f2:.2f}f;\n")
    for name,l in zip(['truckIdleLoop','truckMidLoop'],loops):
        v=np.clip(l*32767,-32767,32767).astype(np.int16)
        h.write(f"static constexpr int16_t {name}[{len(v)}]={{{','.join(map(str,v))}}};\n")

from track import *
RAW='/workspace/salt-harbor-continuation/engines2/raw/';OUT='/workspace/salt-harbor-continuation/librw-android/next/'
x=load(RAW+'113205.mp3');fx,ex=track(x);rng=np.random.default_rng(5)
def marks(regions):
    """Pitch marks through each region, one per firing period, lined up by correlation."""
    pool=[]
    for a,b in regions:
        p=int(a*R);run=[]
        while p<int(b*R):
            per=R/fx[min(p//240,len(fx)-1)];w=int(per);ref=x[p:p+w]
            lags=range(int(per*.88),int(per*1.12)+1)
            sc=[np.dot(ref,x[p+l:p+l+w])/np.sqrt(np.dot(x[p+l:p+l+w],x[p+l:p+l+w])+1e-9) for l in lags]
            l=lags[int(np.argmax(sc))];run.append((p,l));p+=l
        pool.append(run)
    return pool
# drive: 1 s idle, then full gas: about 6 s to top speed, then 6 s held flat out
T=13.0;n=int(T*R);t=np.arange(n)/R
v=np.interp(t-1,[0,.83,1.67,2.5,3.33,4.17,5,6,12],[0,5.5,10.2,14,17.4,20,21.2,22,22])
tops=[7,12.5,17.3,22];lows=[0,7,12.5,17.3];starts=[0,.48,.54,.60]
gear=np.minimum(np.searchsorted(tops[:-1],v,side='right'),3)
r=np.array([starts[g]+(1-starts[g])*min(1,(s-lows[g])/(tops[g]-lows[g])) for g,s in zip(gear,v)])
r=np.where((t>=1)&(gear==0),np.maximum(r,np.minimum(.45,(t-1)*1.8)),r);r[t<1]=0
shift=np.zeros(n)
for i in np.nonzero(np.diff(gear))[0]:shift[i:i+int(.22*R)]=1
sm=np.empty(n);c=0.
for i in range(n):
    c=min(r[i],c+2.2/R) if r[i]>c else max(r[i],c-3.2/R);sm[i]=c
k=int(.03*R);ker=np.ones(k)/k
load_=np.convolve((t>=1)*(1-.65*shift),ker,'same');sm=np.convolve(np.pad(sm,k,'edge'),ker,'same')[k:-k]
def seg_loop(a,b,X=.25):
    s=x[int(a*R):int(b*R)].copy();X=int(X*R);w=np.linspace(0,np.pi/2,X);s[:X]=s[:X]*np.sin(w)+s[-X:]*np.cos(w);return s[:-X]
idle=seg_loop(35.0,39.0);idle*=.11/np.sqrt(np.mean(idle**2))
def engine(pool,lo,hi,stretch):
    """Real firing cycles from the recording, laid down at exactly the wanted rate. No loop, so nothing repeats on a beat."""
    out=np.zeros(n+4000);o=0.;run=0;i=0;left=0
    while o<n:
        if left<=0 or i>=len(pool[run])-2:
            run=rng.integers(len(pool));i=rng.integers(max(1,len(pool[run])-stretch));left=rng.integers(stretch//2,stretch)
        p,l=pool[run][i];F=lo+(hi-lo)*sm[min(int(o),n-1)];per=R/F*(1+.002*rng.standard_normal())
        m=int(round(2*per));src=p+np.linspace(-l,l,m,endpoint=False)
        g=np.interp(src,np.arange(p-l-2,p+l+2),x[p-l-2:p+l+2]) if p-l-2>0 else np.zeros(m)
        g=g/(np.sqrt(np.mean(g**2))+1e-6)*.14*np.hanning(m+1)[:-1]
        s=int(o)-m//2
        if s>=0:out[s:s+m]+=g
        o+=per;i+=1;left-=1
    return out[:n]
def mixdown(drive,name):
    w=np.clip(sm/.22,0,1);w=np.where(t<1,0,np.maximum(w,np.clip((t-1)/.2,0,1)))
    pos=np.arange(n)%len(idle);base=idle[pos]
    out=base*np.cos(w*np.pi/2)+drive*(.75+.25*sm)*(.65+.35*load_)*np.sin(w*np.pi/2)
    out=np.tanh(out*2.2)/2.2*1.9;out[:400]*=np.linspace(0,1,400);out[-3000:]*=np.linspace(1,0,3000);out*=.89/np.abs(out).max()
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(R),'-ac','1','-i','-','-c:a','aac','-b:a','128k',OUT+name],input=(out*32767).astype(np.int16).tobytes(),check=True)
    pf,_=track(out,50,300);top=pf[int(8*100):int(12.5*100)];print(name,'top hold Hz',round(float(top.min())),'to',round(float(top.max())),'| climb',' '.join(str(int(pf[i])) for i in range(50,750,40)))
smooth=marks([(19.0,19.25),(19.9,20.25),(20.7,22.4)])
mixdown(engine(smooth,71,176,90),'sound-D-sections-smooth.m4a')
# F: the simple version, three parts only: idle, one steady climb, one held top note
c=0.
for i in range(n):
    goal=0. if t[i]<1 else min(1.,.2+.8*v[i]/22)
    c=min(goal,c+1.1/R) if goal>c else goal;sm[i]=c
load_=np.convolve((t>=1)*1.,ker,'same')
mixdown(engine(smooth,71,176,90),'sound-F-three-parts.m4a')

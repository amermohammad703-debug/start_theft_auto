import numpy as np,subprocess,sys
R=24000
def load(f):
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(R),'-af','highpass=f=30','-f','s16le','-'],capture_output=True,check=True).stdout,np.int16).astype(float)/32768
def track(x,lo=60,hi=320,hop=240,N=2048):
    freqs=np.exp(np.linspace(np.log(lo),np.log(hi),140))
    frames=range(0,len(x)-N,hop);S=[]
    for k in frames:
        sp=np.abs(np.fft.rfft(x[k:k+N]*np.hanning(N),8192))**.5
        sc=sum(np.interp(freqs*h,np.arange(len(sp))*R/8192,sp)*w for h,w in [(1,1),(2,1),(3,.7),(4,.5)])
        sc-=sum(np.interp(freqs*h,np.arange(len(sp))*R/8192,sp)*w for h,w in [(.5,.3),(1.5,.6),(2.5,.4)])
        S.append(sc/(np.abs(sc).max()+1e-9))
    S=np.array(S);n=len(freqs);i=np.arange(n);pen=((i[:,None]-i[None,:])/6.)**2*.3
    acc=S[0].copy();bp=np.zeros((len(S),n),int)
    for t in range(1,len(S)):
        m=acc[None,:]-pen;bp[t]=m.argmax(1);acc=m.max(1)+S[t]
    p=[int(acc.argmax())]
    for t in range(len(S)-1,0,-1):p.append(bp[t][p[-1]])
    f=freqs[p[::-1]];e=np.array([np.sqrt(np.mean(x[k:k+N]**2)) for k in frames])
    return f,e

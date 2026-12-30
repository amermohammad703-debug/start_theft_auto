import subprocess,numpy as np
from PIL import Image,ImageDraw
R=32000
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','raw/669623.mp3','-ac','1','-ar',str(R),'-af','highpass=f=40','-f','s16le','-'],capture_output=True).stdout,np.int16)/32768
H=1600
for k in range(0,len(x)-8192,R//2):
    w=x[k:k+8192];e=np.sqrt(np.mean(w**2))
    s=np.fft.rfft(w,16384);ac=np.fft.irfft(np.abs(s)**2)
    lo,hi=R//400,R//25;j=lo+np.argmax(ac[lo:hi]);print(f"{k/R:.1f}:{e:.3f}:{R/j:.0f}:{ac[j]/ac[0]:.2f}",end=' ')

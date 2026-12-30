# Writes engine_sedan.hpp: the data behind candidate D (same regions, same cycle marks as sound_candidates.py).
from track import *
import sys
RAW='/workspace/salt-harbor-continuation/engines2/raw/'
x=load(RAW+'113205.mp3');fx,ex=track(x)
def marks(a,b):
    p=int(a*R);run=[]
    while p<int(b*R):
        per=R/fx[min(p//240,len(fx)-1)];w=int(per);ref=x[p:p+w]
        lags=range(int(per*.88),int(per*1.12)+1)
        sc=[np.dot(ref,x[p+l:p+l+w])/np.sqrt(np.dot(x[p+l:p+l+w],x[p+l:p+l+w])+1e-9) for l in lags]
        l=lags[int(np.argmax(sc))];run.append((p,l));p+=l
    return run
data=[];M=[];runs=[]
for a,b in [(19.0,19.25),(19.9,20.25),(20.7,22.4)]:
    r=marks(a,b);lo=r[0][0]-400;hi=r[-1][0]+400;base=len(data);data+=list(x[lo:hi])
    runs.append((len(M),len(r)));M+=[(p-lo+base,l) for p,l in r]
s=x[int(35*R):int(39*R)].copy();X=int(.25*R);w=np.linspace(0,np.pi/2,X);s[:X]=s[:X]*np.sin(w)+s[-X:]*np.cos(w);idle=s[:-X];idle*=.11/np.sqrt(np.mean(idle**2))
q=lambda v:','.join(str(int(n)) for n in np.clip(np.round(np.asarray(v)*32767),-32767,32767))
with open(sys.argv[1],'w') as h:
    h.write("#pragma once\n#include <cstdint>\n// Freesound 113205, 'Lotus Elise start rev idle' by victormalloy, CC0 1.0: an idle stretch and single engine cycles, 24 kHz.\n")
    h.write(f"static constexpr int16_t sedanIdle[{len(idle)}]={{{q(idle)}}};\n")
    h.write(f"static constexpr int16_t sedanCycles[{len(data)}]={{{q(data)}}};\n")
    h.write("struct SedanMark{int at,length;};\nstatic constexpr SedanMark sedanMarks[%d]={%s};\n"%(len(M),','.join('{%d,%d}'%m for m in M)))
    h.write("struct SedanRun{int first,count;};\nstatic constexpr SedanRun sedanRuns[%d]={%s};\n"%(len(runs),','.join('{%d,%d}'%r for r in runs)))
print(len(idle),len(data),len(M),runs)

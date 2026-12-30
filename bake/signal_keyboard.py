#!/usr/bin/env python3
"""Check the actual Q/R controls and visible amber output in an SDL window."""
import os,re,subprocess as sp,sys,time
from struct import unpack_from
from PIL import Image
app=sp.Popen(sys.argv[1:3],env={**os.environ,'MARKET_TEST_WINDOW_STATE':'1'},stdout=sp.PIPE,stderr=sp.STDOUT)
def x(*a):return sp.check_output(['xdotool',*a],text=True,stderr=sp.STDOUT).strip()
def name():return x('getwindowname',wid)
def wait(fn,t=8):
    end=time.monotonic()+t
    while time.monotonic()<end:
        if fn():return
        time.sleep(.05)
    raise AssertionError(name())
def drive(key,until,t=8):
    x('keydown',key)
    try:wait(until,t)
    finally:x('keyup',key)
def z():return float(re.search(r'\{[^,]+,([^}]+)\}',name()).group(1))
def shot():
    raw=sp.check_output(['xwd','-silent','-id',wid]);h=unpack_from('>25I',raw)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and h[14:17]==(0xff0000,0xff00,0xff)
    return Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1)
def increases(a,b,rect):
    return sum(r>170 and .30*r<g<.86*r and r-g>25 and g-v>35 and r-u>40
               for (r,g,v),(u,_,_) in zip(a.crop(rect).get_flattened_data(),b.crop(rect).get_flattened_data()))
try:
    for j in range(70):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.09)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid)
    wait(lambda: re.search(r'\{[^,]+,[^}]+\}',name()) is not None)
    drive('w',lambda:z()<-10.35,15);drive('d',lambda:'E enter sedan' in name(),6)
    x('key','e');wait(lambda:'0 km/h' in name());time.sleep(.12)
    base=shot();base.save('keyboard-baseline.png')
    rects=((350,344,480,463),(480,344,610,463))
    for key,label,wanted in (('q','Left signal',0),('r','Right signal',1)):
        x('key',key);wait(lambda:label in name(),3)
        peak=[0,0];quiet=0
        stop=time.monotonic()+3.1
        while time.monotonic()<stop:
            image=shot();n=[increases(image,base,r) for r in rects]
            if n[wanted]>peak[wanted]:image.save(f'keyboard-{key}.png')
            peak=[max(a,b) for a,b in zip(peak,n)]
            if max(n)<12:quiet+=1
            time.sleep(.045)
        assert peak[wanted]>30 and peak[1-wanted]<12 and quiet>=2,(label,peak,quiet)
        x('key',key);wait(lambda:label not in name(),3)
        print(f'PASS X11 {key.upper()}: {peak[wanted]} bright amber pixels on the correct rear side, {peak[1-wanted]} opposite; {quiet} dark samples and same-key cancel',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

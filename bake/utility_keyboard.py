#!/usr/bin/env python3
"""Check the actual H/S controls and visible white and amber output in an SDL window."""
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
    baseline=shot(); baseline.save('lamps-keyboard-off.png')
    rects=((350,344,480,463),(480,344,610,463))
    x('key','h');wait(lambda:'Hazards on' in name());seen=quiet=0
    stop=time.monotonic()+3.5
    while time.monotonic()<stop:
        image=shot();hits=[increases(image,baseline,r) for r in rects]
        if min(hits)>35:
            image.save('lamps-keyboard-hazard.png');seen+=1
        elif max(hits)<12:quiet+=1
        else:raise AssertionError(f'Asynchronous hazard pixels {hits}')
        time.sleep(.035)
    assert seen>=2 and quiet>=2,(seen,quiet)
    x('key','h');wait(lambda:'Hazards on' not in name())
    x('key','m');wait(lambda:'M close map' in name());x('key','h');time.sleep(.3)
    assert 'Hazards on' not in name();x('key','m');wait(lambda:'M city map' in name())
    print(f'PASS H real SDL key: both rear amber corners in {seen} lit samples, both off in {quiet} samples; toggled off and ignored while the city map was open',flush=True)
    z_before=z();x('keydown','s')
    try:
        wait(lambda:'Reversing' in name() and abs(z()-z_before)>.16,9)
        image=shot();image.save('lamps-keyboard-reverse.png')
        def white(rect):
            return sum(r>185 and b>175 and max(r,g,b)-min(r,g,b)<45 and b-b0>60
                       for (r,g,b),(r0,g0,b0) in zip(image.crop(rect).get_flattened_data(),baseline.crop(rect).get_flattened_data()))
        counts=[white(r) for r in rects]; assert min(counts)>14,counts
    finally:x('keyup','s')
    drive('space',lambda:'Reversing' not in name(),8)
    print(f'PASS S real SDL key: car moved backwards with visible white lenses {counts}; Space stopped the car and extinguished them',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

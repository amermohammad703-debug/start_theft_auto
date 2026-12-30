#!/usr/bin/env python3
"""Check the actual V and right-drag controls and visible wiper motion in an SDL window."""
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
try:
    for j in range(70):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.09)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid)
    wait(lambda: re.search(r'\{[^,]+,[^}]+\}',name()) is not None)
    drive('w',lambda:z()<-10.35,15);drive('d',lambda:'E enter sedan' in name(),6)
    x('key','e');wait(lambda:'0 km/h' in name());time.sleep(.18)
    x('mousemove','--window',wid,'560','240','mousedown','3')
    for i in range(4):x('mousemove_relative','--','-116','0');time.sleep(.12)
    x('mouseup','3')
    def orbit():return float(re.search(r'orbit=(-?\d+\.\d+)',name()).group(1))
    wait(lambda:2.0<abs(orbit())<3.0,5)
    wait(lambda:'Wipers active' in name(),25)
    x('key','v');wait(lambda:'Wipers off' in name());time.sleep(1.35)
    base=shot();base.save('wipers-keyboard-parked.png')
    # Use the windshield band; thin rainfall will not repeatedly mark hundreds of pixels.
    roi=(395,237,585,305)
    def spread(a,b):
        return sum(sum(abs(v-w) for v,w in zip(p,q))>42 for p,q in zip(a.crop(roi).get_flattened_data(),b.crop(roi).get_flattened_data()))
    time.sleep(.38); parked_delta=spread(shot(),base)
    x('key','v');wait(lambda:'Wipers active' in name())
    peak=0;stop=time.monotonic()+3.1
    while time.monotonic()<stop:
        im=shot();n=spread(im,base)
        if n>peak:peak=n;im.save('wipers-keyboard-sweep.png')
        time.sleep(.045)
    assert peak>max(75,parked_delta+53),(parked_delta,peak,orbit())
    x('key','v');wait(lambda:'Wipers off' in name());time.sleep(1.3)
    x('key','m');wait(lambda:'M close map' in name());x('key','v');time.sleep(.35);assert 'Wipers off' in name()
    print(f'PASS live SDL: automatic rainy sweep, V parked then resumed, and V ignored while city map open. Right-drag chase orbit {orbit():.2f}; moving windshield {peak} pixels vs parked change {parked_delta}.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

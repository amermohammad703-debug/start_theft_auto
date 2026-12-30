#!/usr/bin/env python3
"""Check exhaust from idle, ordinary throttle and exit in an SDL window."""
import os,re,subprocess as sp,sys,time
from PIL import ImageChops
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
    def sample():
        m=re.search(r'exhaust=(\d+) emitted=(\d+) load=([.\d]+)',name());return (int(m[1]),int(m[2]),float(m[3])) if m else None
    wait(lambda:sample() is not None and sample()[0]>0)
    maxIdle=0;peakPixels=0;last=shot();end=time.monotonic()+1.9
    while time.monotonic()<end:
        n,e,load=sample();assert load==0.0;maxIdle=max(maxIdle,n)
        im=shot();diff=ImageChops.difference(last.crop((333,359,620,526)),im.crop((333,359,620,526)))
        amount=sum(sum(p)>15 for p in diff.get_flattened_data())
        if amount>peakPixels:
            peakPixels=amount
            im.save('exhaust-keyboard-idle-a.png');last.save('exhaust-keyboard-idle-b.png')
        last=im;time.sleep(.06)
    assert 20<peakPixels<1200,(peakPixels,maxIdle)
    x('keydown','w')
    try:
        wait(lambda:sample() and sample()[0]>maxIdle and sample()[2]>.7 and abs(z()+10.35)>3.0,12)
        hot=sample();shot().save('exhaust-keyboard-motion.png')
    finally:x('keyup','w')
    x('keydown','space')
    try:wait(lambda:'0 km/h' in name() and sample() and sample()[2]<.02,8)
    finally:x('keyup','space')
    wait(lambda:sample() and sample()[0]<=maxIdle)
    x('key','e');wait(lambda:'Exiting sedan' in name(),6);wait(lambda:'E enter sedan' in name() or 'WASD move' in name(),9)
    assert not sample()
    print(f'PASS live SDL: ordinary start, idle max {maxIdle} puffs with {peakPixels} changing rear pixels; throttle {hot[0]} active and load {hot[2]:.2f}; returned to idle after braking, and exited.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

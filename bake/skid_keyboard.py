#!/usr/bin/env python3
"""Check skid marks under ordinary steering and brake keys in an SDL window."""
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
        m=re.search(r'marks=(\d+) laid=(\d+)',name());return (int(m[1]),int(m[2])) if m else None
    def speed():
        m=re.search(r'\|\s+(\d+) km/h',name());return int(m[1]) if m else 0
    assert sample()==(0,0)
    drive('w',lambda:speed()>=26,13)
    assert sample()==(0,0),'accelerating should not mark the road'
    x('keydown','space')
    try:wait(lambda:speed()==0 and sample()[0]>=6,8)
    finally:x('keyup','space')
    braking=sample();ground=shot();ground.save('skid-keyboard-brake.png')
    wait(lambda:sample()[0]==0,16)
    assert sample()[1]==braking[1]
    cleared=shot();cleared.save('skid-keyboard-clear.png')
    roi=(280,410,679,540);first=ground.crop(roi);second=cleared.crop(roi)
    pixels=sum(sum(p)>15 for p in ImageChops.difference(first,second).get_flattened_data())
    assert pixels>75,(pixels,braking)
    print(f'PASS live SDL: ordinary start, no marks accelerating, Space laid {braking[0]} rear-tire strips then they cleared ({pixels} changed ground pixels).',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

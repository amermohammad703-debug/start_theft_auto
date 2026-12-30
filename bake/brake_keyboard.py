#!/usr/bin/env python3
"""Check the real Space brake and red lenses in the presented daylight game window."""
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
        time.sleep(.07)
    raise AssertionError(name())
def drive(key,until,t=8):
    x('keydown',key)
    try:wait(until,t)
    finally:x('keyup',key)
def speed():return int(re.search(r'(\d+) km/h',name()).group(1))
def z():return float(re.search(r'\{[^,]+,([^}]+)\}',name()).group(1))
def red():
    raw=sp.check_output(['xwd','-silent','-id',wid]);h=unpack_from('>25I',raw)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and h[14:17]==(0xff0000,0xff00,0xff)
    pix=Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1)
    return sum(r>180 and r>g+100 and r>b+110 for r,g,b in pix.crop((360,344,604,473)).getdata())
try:
    for j in range(70):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.09)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid)
    wait(lambda: re.search(r'\{[^,]+,[^}]+\}',name()) is not None)
    drive('w',lambda:z()< -10.35,15)
    drive('d',lambda:'E enter sedan' in name(),6)
    x('key','e');wait(lambda:'0 km/h' in name())
    drive('w',lambda:speed()>=15,6)
    start=speed();unbraked=red()
    x('keydown','space')
    try:
        wait(lambda:speed()<start-4 and red()>unbraked+45,5)
        while_slowing=red();wait(lambda:speed()==0 and red()>unbraked+45,5)
        at_stop=red()
    finally:x('keyup','space')
    wait(lambda:red()<=unbraked+12,5)
    print(f'PASS real X11 W/Space: from {start} km/h to 0; red pixels {unbraked} before brake, {while_slowing} while slowing, {at_stop} held at stop, {red()} after release')
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

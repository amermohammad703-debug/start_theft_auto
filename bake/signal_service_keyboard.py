#!/usr/bin/env python3
"""Walk from stock spawn toward the north Market signal and verify map controls."""
import os,re,subprocess as sp,sys,time
from struct import unpack_from
from PIL import Image
app=sp.Popen(sys.argv[1:3],env={**os.environ,'MARKET_TEST_WINDOW_STATE':'1'},stdout=sp.PIPE,stderr=sp.STDOUT)
def x(*a):return sp.check_output(['xdotool',*a],text=True,stderr=sp.STDOUT).strip()
def title():return x('getwindowname',wid)
def clock():
    m=re.search(r'flight=([.\d]+)',title());return float(m[1]) if m else 0.
def pos():
    m=re.search(r'\{(-?[.\d]+),(-?[.\d]+)\}',title());return tuple(map(float,m.groups())) if m else (-1,-1)
def wait(fn,seconds=17,interval=.08):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if fn():return
        time.sleep(interval)
    raise AssertionError(title())
def shot(name):
    raw=sp.check_output(['xwd','-silent','-id',wid]);h=unpack_from('>25I',raw)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and h[14:17]==(0xff0000,0xff00,0xff)
    Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1).save(f'signal-service-keyboard-{name}.png')
try:
    for j in range(80):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.09)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid);wait(lambda:clock()>0)
    x('keydown','s')
    try:wait(lambda:pos()[1]>18.90)
    finally:x('keyup','s')
    assert 9.4<pos()[0]<9.85 and 18.9<pos()[1]<19.6,title()
    shot('street');print(f'PASS ordinary SDL walk past Market signal corner at {pos()}.',flush=True)
    x('key','m');wait(lambda:'M close map' in title());time.sleep(.85);shot('map')
    x('key','m');wait(lambda:'M city map' in title());print('PASS actual M key opens and closes map at junction.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

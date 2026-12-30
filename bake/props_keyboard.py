#!/usr/bin/env python3
"""Walk from stock spawn, look at Market props and test the real bench and clear passage."""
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
    Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1).save(f'props-keyboard-{name}.png')
try:
    for j in range(80):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.09)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid);wait(lambda:clock()>0)
    x('mousemove','--window',wid,'300','250','mousedown','3')
    for dx,dy in [(-148,18),(-148,17)]:
        x('mousemove_relative','--',str(dx),str(dy));time.sleep(.32)
    x('mouseup','3')
    settle=clock();wait(lambda:clock()>settle+1.10)
    assert re.search(r'props=\d+,[2-7]',title()),title()
    shot('day');print(f'Normal launch at {clock():.2f}s and {pos()}, {title()}',flush=True)
    x('keydown','w')
    try:
        wait(lambda:pos()[0]<7.60)
        t=clock();wait(lambda:clock()>t+1.65)
    finally:x('keyup','w')
    x0,z0=pos();assert 6.95<x0<7.4 and abs(z0-7.65)<.15,title()
    x('keydown','a')
    try:wait(lambda:pos()[1]>10.12)
    finally:x('keyup','a')
    assert 6.92<pos()[0]<7.44
    print(f'PASS bench stops westbound walk at {x0:.3f}, {z0:.3f}; same sidewalk remains clear beside it through {pos()}.',flush=True)
    x('key','m');wait(lambda:'M close map' in title() and 'props=0,0' in title());print('PASS ordinary SDL walk and mouse look, map skips prop draws.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

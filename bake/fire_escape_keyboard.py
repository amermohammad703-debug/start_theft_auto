#!/usr/bin/env python3
"""Walk north on Market Street and look up at the fire escape from regular play."""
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
    Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1).save(f'escape-keyboard-{name}.png')
try:
    for j in range(80):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.09)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid);wait(lambda:clock()>0)
    x('keydown','d')
    try:wait(lambda:pos()[0]>12.8)
    finally:x('keyup','d')
    x('keydown','s')
    try:wait(lambda:pos()[1]>11.9)
    finally:x('keyup','s')
    x('mousemove','--window',wid,'300','260','mousedown','3')
    for dx,dy in [(218,-37),(221,-27)]:
        x('mousemove_relative','--',str(dx),str(dy));time.sleep(.36)
    x('mouseup','3')
    settle=clock();wait(lambda:clock()>settle+1.4)
    assert re.search(r'escapes=\d+,[1-3]',title()),title()
    shot('day');print(f'Normal launch day: {clock():.2f}s at {pos()}, {title()}',flush=True)
    x('key','m');wait(lambda:'M close map' in title() and 'escapes=0,0' in title());print('PASS ordinary SDL walk and mouse look, map skips fire escape draws.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

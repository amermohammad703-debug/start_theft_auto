#!/usr/bin/env python3
"""Walk from stock spawn, find the North Market recess and test collision and clear passage."""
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
    Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1).save(f'alley-keyboard-{name}.png')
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
    x('keydown','a')
    try:wait(lambda:pos()[1]>33.75,seconds=35)
    finally:x('keyup','a')
    # The parked sedan occupies the straight continuation. Use the pedestrian side.
    x('keydown','Control_L')
    x('keydown','w')
    try:wait(lambda:pos()[0]<7.13)
    finally:x('keyup','w')
    x('keydown','a')
    try:wait(lambda:pos()[1]>36.19)
    finally:x('keyup','a')
    x('keyup','Control_L')
    settled=clock();wait(lambda:clock()>settled+.46)
    assert 6.63<pos()[0]<7.14 and 36.19<pos()[1]<36.63,title()
    assert re.search(r'alley=\d+,2',title()),title()
    shot('market');print(f'Normal launch and walk from stock spawn to {pos()} at {clock():.2f}s, {title()}',flush=True)
    x('keydown','Control_L')
    x('keydown','w')
    try:
        wait(lambda:pos()[0]<6.35)
        t=clock();wait(lambda:clock()>t+1.50)
    finally:x('keyup','w')
    x('keyup','Control_L')
    x0,z0=pos();assert 5.735<x0<5.82 and 36.12<z0<36.80,title()
    x('keydown','d')
    try:wait(lambda:pos()[1]<34.0)
    finally:x('keyup','d')
    assert abs(pos()[0]-x0)<.10,title()
    print(f'PASS the dumpster stops a westbound walk at {x0:.3f}, {z0:.3f}. The sidewalk alongside stays open through {pos()}.',flush=True)
    x('key','m');wait(lambda:'M close map' in title() and 'alley=0,0' in title());print('PASS map skips alley draws in normal play.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

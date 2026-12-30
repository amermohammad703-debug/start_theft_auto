#!/usr/bin/env python3
"""Walk to Foundry East from stock spawn and look at the smoke in an SDL window."""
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
    def loc():
        m=re.search(r'\{(-?[.\d]+),(-?[.\d]+)\}',name());return (float(m[1]),float(m[2]))
    def smoke():
        m=re.search(r'smoke=(\d+).*flight=([.\d]+)',name());return (int(m[1]),float(m[2])) if m else (0,0.)
    assert smoke()[0]==0
    drive('d',lambda:loc()[0]>=23.35,17)
    drive('s',lambda:loc()[1]>=16.84,14)
    assert 16.84<=loc()[1]<17.24,name()
    print('Live sidewalk alignment',loc(),flush=True)
    x('keydown','Shift_L')
    try:
        for mark in (45,85,115,147.5):
            drive('d',lambda:loc()[0]>=mark,25)
            print('Live eastbound checkpoint',loc(),flush=True)
    finally:x('keyup','Shift_L')
    assert 'Foundry East' in name()
    x('mousemove','--window',wid,'125','350','mousedown','3')
    for i in range(4):
        x('mousemove_relative','--','145','-40');time.sleep(.27)
    x('mouseup','3')
    wait(lambda:smoke()[0]>=8,14)
    ready=smoke();wait(lambda:smoke()[1]-ready[1]>.48,9)
    before=smoke();shot().save('chimney-keyboard-a.png')
    wait(lambda:smoke()[1]-before[1]>1.31,10)
    after=smoke();shot().save('chimney-keyboard-b.png')
    x('key','m');wait(lambda:'M close map' in name() and smoke()[0]==0)
    print(f'PASS live SDL: walked from normal spawn to {loc()}, looked up at smoke ({before[0]}, {after[0]} visible puffs). City map skips the smoke.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

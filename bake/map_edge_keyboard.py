#!/usr/bin/env python3
"""Walk from the stock SDL spawn to the north Cooper chart edge with keyboard input."""
import os,re,subprocess as sp,sys,time
from pathlib import Path
from PIL import Image
from struct import unpack_from
app=sp.Popen(sys.argv[1:3],env={**os.environ,'MARKET_TEST_WINDOW_STATE':'1'},stdout=sp.PIPE,stderr=sp.STDOUT)
def x(*args):return sp.check_output(['xdotool',*args],stderr=sp.STDOUT,text=True).strip()
def title():return x('getwindowname',wid)
def pos():
    m=re.search(r'\{(-?[.\d]+),(-?[.\d]+)\}',title());assert m,title();return tuple(map(float,m.groups()))
def wait(fn,seconds=16):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if fn():return
        time.sleep(.07)
    raise AssertionError(title())
def walk(key,axis,dest,sprint=False):
    prior=pos()[axis]; direction=1 if dest>prior else -1
    if sprint:x('keydown','Shift_L')
    x('keydown',key)
    try:wait(lambda:(pos()[axis]-dest)*direction>=0,30)
    finally:
        x('keyup',key)
        if sprint:x('keyup','Shift_L')
    print(f'{key}: {pos()}',flush=True)
def shot():
    raw=sp.check_output(['xwd','-silent','-id',wid]);h=unpack_from('>25I',raw)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and (h[14],h[15],h[16])==(0xff0000,0xff00,0xff)
    im=Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1)
    return im
try:
    for i in range(55):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.1)
    else:raise AssertionError('Missing SDL window')
    x('windowfocus',wid);wait(lambda:'flight=' in title());print(f'Stock spawn: {pos()}',flush=True)
    walk('d',0,15.65);walk('s',1,54,True);walk('d',0,35.1,True);walk('s',1,93.1,True)
    px,pz=pos();assert pz>=93.1 and 30<px<40, (px,pz)
    cx=212+1.93*px;cy=max(115,291-1.93*pz)
    x('key','m');wait(lambda:'M close map' in title());time.sleep(.3)
    im=shot();im.save(Path(sys.argv[3]))
    crop=im.crop((round(cx-8),round(cy-8),round(cx+9),round(cy+9)))
    teal=sum(r<115 and g>190 and b>165 for r,g,b in crop.getdata());light=sum(r>238 and g>220 and b>182 for r,g,b in crop.getdata());assert teal>20 and light>9,(cx,cy,teal,light)
    print(f'PASS visible heading at actual Cooper Row edge, {pos()}; marker center {cx:.1f},{cy:.1f} ({teal} teal, {light} heading pixels).',flush=True)
    x('key','m');wait(lambda:'M close map' not in title());x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

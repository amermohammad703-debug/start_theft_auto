#!/usr/bin/env python3
"""Look at the sky from normal spawn, hold the camera still, verify motion and map."""
import os,re,subprocess as sp,sys,time
from struct import unpack_from
from PIL import Image,ImageChops
app=sp.Popen(sys.argv[1:3],env={**os.environ,'MARKET_TEST_WINDOW_STATE':'1'},stdout=sp.PIPE,stderr=sp.STDOUT)
def x(*a):return sp.check_output(['xdotool',*a],text=True,stderr=sp.STDOUT).strip()
def title():return x('getwindowname',wid)
def clock():
    m=re.search(r'flight=([.\d]+)',title());return float(m[1]) if m else 0.
def wait(fn,seconds=12):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if fn():return
        time.sleep(.07)
    raise AssertionError(title())
def shot():
    raw=sp.check_output(['xwd','-silent','-id',wid]);h=unpack_from('>25I',raw)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and h[14:17]==(0xff0000,0xff00,0xff)
    return Image.frombytes('RGB',(h[4],h[5]),raw[12*h[19]+h[0]:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1)
try:
    for j in range(100):
        try:wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except (sp.CalledProcessError,IndexError):time.sleep(.06)
    else:raise RuntimeError('No SDL window')
    x('windowfocus',wid);wait(lambda:clock()>0)
    x('mousemove','--window',wid,'265','310','mousedown','3','mousemove_relative','--','-187','-109');time.sleep(.30);x('mouseup','3')
    t0=clock();wait(lambda:clock()>max(t0+1.35,2.1));ta=clock();a=shot();a.save('sky-keyboard-a.png')
    wait(lambda:clock()>ta+3.9,18);tb=clock();b=shot();b.save('sky-keyboard-b.png')
    assert tb<8.,'Rain entered the otherwise matched dry captures'
    d=ImageChops.difference(a,b)
    n=sum(max(c)>3 for c in d.crop((720,0,950,95)).get_flattened_data());assert n>1200,n
    bottom=sum(max(c)>5 for c in d.crop((158,380,940,530)).get_flattened_data());assert bottom<6500,bottom
    x('key','m');wait(lambda:'M close map' in title());time.sleep(.3);shot().save('sky-keyboard-map.png')
    print(f'PASS ordinary SDL from normal spawn: right-dragged to the sky, held camera; {n} visibly changed sky-region pixels from {ta:.2f}s to {tb:.2f}s in dry weather; map opens.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

#!/usr/bin/env python3
"""Walk to the harbor from stock spawn and look at the flock in an SDL window."""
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
    def loc():
        m=re.search(r'\{(-?[.\d]+),(-?[.\d]+)\}',name());return (float(m[1]),float(m[2]))
    def gull():
        m=re.search(r'gulls=(\d+) flight=([.\d]+)',name());return (int(m[1]),float(m[2])) if m else (0,0.)
    assert gull()[0]==0
    drive('d',lambda:loc()[0]>=10.27,5)
    x('keydown','Shift_L')
    try:drive('w',lambda:loc()[1]<-86.50,45)
    finally:x('keyup','Shift_L')
    assert 'South Loading Yard' in name()
    x('mousemove','--window',wid,'390','350','mousedown','3')
    for i in range(3):x('mousemove_relative','--','96','-38');time.sleep(.18)
    x('mouseup','3')
    wait(lambda:gull()[0]>=3 and 9.5<gull()[1]%13.7<11.4,31)
    before=gull();shot().save('gulls-keyboard-a.png')
    wait(lambda:gull()[1]-before[1]>.31,6)
    after=gull();shot().save('gulls-keyboard-b.png')
    x('key','m');wait(lambda:'M close map' in name() and gull()[0]==0)
    print(f'PASS live SDL: walked from normal spawn to {loc()}, right-dragged to look up, then tracked {before[0]} and {after[0]} gulls at two flight phases. City map skips the flock.',flush=True)
    x('key','Escape');assert app.wait(timeout=4)==0
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=4)

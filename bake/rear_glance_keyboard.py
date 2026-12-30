#!/usr/bin/env python3
"""Exercise C in the real SDL window; compare presented pixels, not just diagnostics."""
import os,re,subprocess as sp,sys,time
from struct import unpack_from

p=sp.Popen(sys.argv[1:3],env={**os.environ,'SDL_AUDIODRIVER':'dummy','MARKET_TEST_WINDOW_STATE':'1','LP_NUM_THREADS':'1'},stdout=sp.PIPE,stderr=sp.STDOUT,text=True)

def x(*args):return sp.check_output(['xdotool',*args],text=True,stderr=sp.STDOUT).strip()
def wait(test, seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            value=test()
            if value:return value
        except (sp.CalledProcessError,IndexError,AttributeError):pass
        time.sleep(.045)
    raise RuntimeError('Keyboard or pixel condition timed out')
def title():return x('getwindowname',w)
def xyz():return tuple(map(float,re.search(r'\{([^,]+),([^}]+)\}',title()).groups()))
def speed():return int(re.search(r'(\d+) km/h',title()).group(1))
def hold(key,test,seconds):
    x('keydown',key)
    try:return wait(test,seconds)
    finally:x('keyup',key)
def pixels(l,t,r,b):
    data=sp.check_output(['xwd','-silent','-id',w]); h=unpack_from('>25I',data)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32,h
    assert h[14:17]==(0xff0000,0xff00,0xff),h
    base=h[0]+12*h[19]
    return [data[base+y*h[12]+4*px:base+y*h[12]+4*px+3] for y in range(t,b,2) for px in range(l,r,2)]
def ratio(a,b):return sum(sum(abs(q-r) for q,r in zip(u,v))>24 for u,v in zip(a,b))/len(a)
def sample():return pixels(292,155,642,451)

try:
    w=wait(lambda:x('search','--name','Start theft auto').splitlines()[0],8)
    x('windowfocus',w);wait(xyz,8)
    # The title can be updated before SDL has presented the first rendered frame.
    def ready():
        frame=sample()
        return frame if sum(sum(c)>35 for c in frame)>len(frame)*.6 else None
    foot=wait(ready,8)
    x('keydown','c')
    try:
        time.sleep(.35);wait(lambda:ratio(foot,sample())<.13,3)
    finally:x('keyup','c')
    print('PASS C leaves the on-foot view unchanged.')
    hold('w',lambda:xyz()[1]<-10.35,12)
    hold('d',lambda:'E enter sedan' in title(),5)
    x('key','e');wait(lambda:'0 km/h' in title(),6);time.sleep(.35)
    assert 'Hold C look back' in title()
    x('keydown','c');time.sleep(.2)
    hold('s',lambda:speed()>=9,6);hold('space',lambda:speed()==0,6);x('keyup','c');time.sleep(.3)
    parked=sample(); coords=xyz();x('keydown','c')
    wait(lambda:ratio(parked,sample())>.42,5); assert speed()==0 and xyz()==coords
    x('keyup','c');wait(lambda:ratio(parked,sample())<.16,5)
    print('PASS live keyboard hold turns the camera, release restores it, and drive/brake work while held.')
    x('key','m');wait(lambda:'M close map' in title(),3);time.sleep(.3); chart=sample()
    x('keydown','c');time.sleep(.35);assert ratio(chart,sample())<.03;x('keyup','c')
    print('PASS C is ignored while the full map is open.')
    x('key','Escape');assert p.wait(timeout=4)==0
finally:
    if p.poll() is None:p.terminate();p.wait(timeout=4)
    if p.stdout:
        out=p.stdout.read().strip()
        if out:print(out)

#!/usr/bin/env python3
"""Real desktop keyboard and mouse input with samples from the presented SDL window."""
import os, re, subprocess as sp, sys, time
from PIL import Image
from struct import unpack_from
binary, assets=sys.argv[1:3]
expanded="--cooper" in sys.argv[3:]
app=sp.Popen([binary,assets],env={**os.environ,'MARKET_TEST_WINDOW_STATE':'1'},stdout=sp.PIPE,stderr=sp.STDOUT)
def x(*args): return sp.check_output(['xdotool',*args],stderr=sp.STDOUT,text=True).strip()
def shot():
    data=sp.check_output(['xwd','-silent','-id',wid]); h=unpack_from('>25I',data)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and h[14:17]==(0xff0000,0xff00,0xff),h
    offset=h[0]+12*h[19]
    return Image.frombytes('RGB',(h[4],h[5]),data[offset:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1)
def purple(im): return sum(b>r+13 and r>g+18 and b>g+36 for r,g,b in im.crop((250,80,715,355)).getdata())
def title(): return x('getwindowname',wid)
def aim(px,py): x('mousemove','--window',wid,str(px),str(py))
def wait(condition, why, seconds=4):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        if condition(): return
        time.sleep(.12)
    raise AssertionError(why)
def toggle(opened):
    x('key','m'); wait(lambda: ('M close map' in title())==opened,'M did not toggle')
def chart(px,py):return (round(212+(px-212)*1.93/2.23),round(291+(py-258)*1.93/2.23)) if expanded else (px,py)
def click(k,px,py): aim(*chart(px,py));x('click',str(k));time.sleep(.16)
try:
    for i in range(40):
        try: wid=x('search','--name','Start theft auto').splitlines()[-1];break
        except sp.CalledProcessError: time.sleep(.10)
    else: raise AssertionError('No SDL window')
    x('windowfocus',wid)
    before=purple(shot())
    toggle(True);click(1,233,263);toggle(False)
    wait(lambda: purple(shot())>before+120,'mouse pin did not create a visible beacon')
    toggle(True);click(3,233,263);toggle(False)
    wait(lambda: purple(shot())<=before+12,'right click did not clear the beacon')
    toggle(True);click(1,233,254);toggle(False)
    wait(lambda: purple(shot())>before+120,'mouse did not set a second beacon')
    def state(): return float(re.search(r'\{[^,]+,(-?\d+\.\d+)\}',title()).group(1))
    start=state();x('keydown','w')
    try:
        wait(lambda: state()<3.8,'keyboard did not move toward the beacon')
        wait(lambda: purple(shot())<=before+12 and state()<2.95,'arrival did not clear the beacon',6)
    finally: x('keyup','w')
    end=state();assert end<start-4.5
    toggle(True)
    im=shot();assert not any(r>193 and b>197 and g<141 for r,g,b in im.crop((*chart(220,244),*chart(248,270))).getdata()),'arrival left the map pin'
    print(f'PASS real X11 input and presented window: pin, manual clear, second pin, walk z={start:.3f} to {end:.3f}, auto-clear in street and on map')
    x('key','Escape');app.wait(timeout=6)
finally:
    if app.poll() is None:app.terminate();app.wait(timeout=6)
    if app.returncode not in (0,-15): print(app.stdout.read().decode(errors='replace'))

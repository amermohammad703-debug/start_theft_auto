#!/usr/bin/env python3
"""Run under an isolated X11 server, e.g. with_x11.py python keyboard_test.py BINARY ASSETS."""
import os,re,subprocess,sys,time
p=subprocess.Popen([sys.argv[1],sys.argv[2]],env={**os.environ,'SDL_AUDIODRIVER':'dummy','MARKET_TEST_WINDOW_STATE':'1'},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)

def x(*args):
    return subprocess.check_output(['xdotool',*args],text=True,stderr=subprocess.STDOUT).strip()
def name():return x('getwindowname',w)
def window_pixels():
    from struct import unpack_from
    data=subprocess.check_output(['xwd','-silent','-id',w]);h=unpack_from('>25I',data)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32,h
    assert h[14:17]==(0xff0000,0xff00,0xff),h
    offset=h[0]+12*h[19];order='little' if h[7]==0 else 'big'
    def pixel(x0,y):
        i=offset+y*h[12]+x0*4
        return int.from_bytes(data[i:i+4],order)&0xffffff
    return pixel

def assert_radar(visible):
    # Sample the actual presented SDL window, not the app title or test image writer.
    def match():
        pixel=window_pixels();white=teal=0
        for y in range(432,459):
            for x0 in range(77,104):
                c=pixel(x0,y);white+=c==0xfff7d1;teal+=c==0x5ee0c4
        return (white>=35 and teal>=65)==visible
    time.sleep(.12)
    wait_until(match,3)

def assert_pin(bounds,visible):
    def match():
        pixel=window_pixels();x0,y0,x1,y1=bounds
        count=sum(pixel(px,py)==0xf08cf7 for py in range(y0,y1) for px in range(x0,x1))
        return (count>=18)==visible
    time.sleep(.12)
    wait_until(match,3)

def assert_entry_hint(visible):
    def match():
        pixel=window_pixels()
        cap=sum(pixel(px,py)==0x5ee0c4 for py in range(470,484) for px in range(167,181))
        label=sum(pixel(px,py)==0xf0f2e0 for py in range(471,484) for px in range(186,286))
        return (cap>=90 and label>=160)==visible
    wait_until(match,3)

def capture_pin_proof(tag):
    if '--pin-proof-dir' not in sys.argv:return
    from pathlib import Path
    from PIL import Image
    from struct import unpack_from
    directory=Path(sys.argv[sys.argv.index('--pin-proof-dir')+1]);directory.mkdir(parents=True,exist_ok=True)
    data=subprocess.check_output(['xwd','-silent','-id',w]);h=unpack_from('>25I',data)
    assert h[1:3]==(7,2) and h[4:6]==(960,540) and h[11]==32 and h[14:17]==(0xff0000,0xff00,0xff),h
    start=h[0]+12*h[19]
    im=Image.frombytes('RGB',(960,540),data[start:],'raw','BGRX' if h[7]==0 else 'XRGB',h[12],1)
    im.save(directory/f'Salt-Harbor-live-map-{tag}.jpg',quality=94,optimize=True)

def click(px,py,button=1):
    x('mousemove','--window',w,str(px),str(py));x('click',str(button))
def key(name,seconds):
    x('keydown',name);time.sleep(seconds);x('keyup',name)
def speed():return int(re.search(r'(\d+) km/h',name()).group(1))
def coords():
    vals=re.search(r'\{([^,]+),([^}]+)\}',name());return tuple(map(float,vals.groups()))
def wait_until(check,limit=14):
    start=time.monotonic()
    while time.monotonic()-start<limit:
        if check():return
        time.sleep(.025)
    raise RuntimeError('Input condition timed out: '+name())
def hold_until(k,check,limit):
    x('keydown',k)
    try:wait_until(check,limit)
    finally:x('keyup',k)
try:
    for tries in range(40):
        try:w=x('search','--name','Start theft auto').splitlines()[0];break
        except (subprocess.CalledProcessError,IndexError):time.sleep(.08)
    else:raise RuntimeError('No street window')
    x('windowfocus',w);wait_until(lambda: bool(re.search(r'\{[^,]+,[^}]+\}',name())),8)
    if '--harbor-walkway' in sys.argv:
        hold_until('d',lambda:coords()[0]>=10.34,3)
        hold_until('w',lambda:coords()[1] < -90.06,37)
        at_corner=coords();assert 9.98<at_corner[0]<10.80 and -90.26<at_corner[1]<-90.06,name()
        hold_until('d',lambda:coords()[0]>=35.03,11)
        at_loading=coords();assert 'South Loading Yard' in name() and 'km/h' not in name(),name()
        hold_until('a',lambda:coords()[0]<=10.49,11)
        hold_until('s',lambda:coords()[1]>=-75.37,9)
        print(f'PASS real X11 W/D/A/S: stock spawn to west sidewalk elbow {at_corner}, loading frontage {at_loading} and back to Market Street approach {coords()}, all on foot.')
        x('key','Escape');assert p.wait(timeout=4)==0
        raise SystemExit(0)
    boarding_hint='--boarding-hint' in sys.argv
    if boarding_hint:assert_entry_hint(False)
    pin='--destination' in sys.argv
    radar='--minimap' in sys.argv
    city_map=pin or radar or '--city-map' in sys.argv
    if radar:assert_radar(True)
    if city_map:
        assert 'M city map' in name(),name()
        key('m',.90)
        wait_until(lambda:'M close map' in name(),2)
        if radar:assert_radar(False)
    if pin:
        # Real mouse events use current chart pixels, not the legacy proof remapping.
        # Expanded Cooper Row chart: x=212+1.93*world_x, y=291-1.93*world_z.
        far=(394,398);near=(243,310);building=(316,350)
        def region(q):return (q[0]-11,q[1]-11,q[0]+11,q[1]+11)
        pin_a,pin_b=region(far),region(near);radar_box=(34,393,145,491)
        distance_card='--map-distance' in sys.argv
        card_box=(660,476,664,495)
        area='--map-pin-area' in sys.argv
        area_box=(660,372,664,391)
        position='--map-position' in sys.argv
        def position_text():
            pixel=window_pixels()
            return tuple(pixel(px,py)==0xf0f2e0 for py in range(145,157) for px in range(660,803))
        if position:
            spawn_text=position_text()
            assert sum(spawn_text)>300 and max(i%143 for i,v in enumerate(spawn_text) if v)>115, 'Market Street missing from live map at original spawn'
        def area_text():
            pixel=window_pixels()
            return tuple(pixel(px,py) for py in range(374,389) for px in range(722,867))
        if area:assert_pin(area_box,False)
        assert_pin(pin_a,False)
        if '--dock-callout' in sys.argv:
            def dock_label():
                pixel=window_pixels()
                return tuple(pixel(px,py)==0xf0f2e0 for py in range(449,461) for px in range(319,406))
            dock=(288,449); label_before=dock_label(); assert sum(label_before)==303
            click(*dock);assert_pin(region(dock),True)
            assert dock_label()==label_before
            click(710,264,3);assert_pin(region(dock),False)
            print('PASS live SDL map: Dock Link label is unchanged when a real pointer sets or clears a pin on the south connector.')
        if distance_card:assert_pin(card_box,False)
        click(*far);assert_pin(pin_a,True)
        if distance_card:assert_pin(card_box,True)
        if area:
            assert_pin(area_box,True);freight_text=area_text()
            cooper=(280,125);click(*cooper);assert_pin(region(cooper),True);assert_pin(area_box,True)
            assert area_text()!=freight_text
            click(*far);assert_pin(pin_a,True);assert_pin(area_box,True)
            assert area_text()==freight_text
        click(760,240);click(*building);assert_pin(pin_a,True);capture_pin_proof("far")
        x('key','m');wait_until(lambda:'M city map' in name(),2);assert_pin(radar_box,True)
        click(300,300,3);assert_pin(radar_box,True)
        x('key','m');wait_until(lambda:'M close map' in name(),2);assert_pin(pin_a,True)
        click(*near);assert_pin(pin_a,False);assert_pin(pin_b,True);capture_pin_proof("near")
        if position:
            assert position_text()==spawn_text,'Destination replacement changed the player position text'
            print('PASS live SDL map: original Market Street position retained while named and unnamed destination pins changed.')
        if area:
            assert_pin(area_box,False);assert_pin(card_box,True)
            print('PASS live pin area: named destination shown, updates on named replacement, absent without an authored area while distance stays visible.')
    hold_until('w',lambda:coords()[1] < -10.35,12)
    if city_map:assert 'M close map' in name(),name()
    hold_until('d',lambda:'E enter sedan' in name(),5)
    if boarding_hint:
        assert_entry_hint(True)
        x('key','m');wait_until(lambda:'M close map' in name(),2);assert_entry_hint(False)
        x('key','m');wait_until(lambda:'M city map' in name(),2);assert_entry_hint(True)
    x('key','e');wait_until(lambda:'Entering sedan' in name(),2);wait_until(lambda:'0 km/h' in name(),3)
    if boarding_hint:
        assert_entry_hint(False)
        x('key','e');wait_until(lambda:'Exiting sedan' in name(),2);wait_until(lambda:'E enter sedan' in name(),3);assert_entry_hint(True)
        x('key','e');wait_until(lambda:'Entering sedan' in name(),2);wait_until(lambda:'0 km/h' in name(),3);assert_entry_hint(False)
        print('PASS live SDL pixels: no hint at spawn, visible in entry range, hidden under the full map and when seated, visible again after exit.')
    if any(x in sys.argv for x in ('--junction','--foundry','--freight')):
        freight='--freight' in sys.argv
        foundry='--foundry' in sys.argv or freight
        east_target=89.9 if freight else 78.5
        # Reverse from the stock south-facing spawn, then reverse right into the new mouth.
        hold_until('s',lambda:coords()[1]>3.6,15)
        hold_until('space',lambda:speed()==0,5)
        def steer_at_speed(target,goal,turn=None):
            start=time.monotonic();pushing=False
            if turn:x('keydown',turn)
            try:
                while time.monotonic()-start<16:
                    if goal():return
                    v=speed()
                    if not pushing and v<target:x('keydown','s');pushing=True
                    elif pushing and v>=target:x('keyup','s');pushing=False
                    time.sleep(.022)
                raise RuntimeError('Junction keyboard path timed out: '+name())
            finally:
                x('keyup','s')
                if turn:x('keyup',turn)
        steer_at_speed(8,lambda:coords()[1]>8.5)
        steer_at_speed(9,lambda:-1.575<float(re.search(r'heading=([-\d.]+)',name()).group(1))<0.,'d')
        if foundry:
            # Keep the same real keyboard car centered across the extended straight.
            start=time.monotonic(); steer=None; push=False
            try:
                while coords()[0]<east_target and time.monotonic()-start<28:
                    _,z=coords()
                    heading=float(re.search(r'heading=([-\d.]+)',name()).group(1))
                    desired=-1.5708+max(-.21,min(.21,(z-10.75)*.12))
                    control='a' if heading>desired+.045 else 'd' if heading<desired-.045 else None
                    if control!=steer:
                        if steer:x('keyup',steer)
                        if control:x('keydown',control)
                        steer=control
                    v=speed()
                    if v<13 and not push:x('keydown','s');push=True
                    if v>=15 and push:x('keyup','s');push=False
                    time.sleep(.025)
                assert coords()[0]>=east_target,name()
            finally:
                x('keyup','s','a','d')
        else:
            steer_at_speed(12,lambda:coords()[0]>32.5)
        if freight:
            hold_until('space',lambda:speed()==0,4)
            steer_at_speed(10,lambda:-.035<float(re.search(r'heading=([-\d.]+)',name()).group(1))<.15,'d')
            steer_at_speed(10,lambda:coords()[1]<-.8)
        district='Freight Road' if freight else 'Foundry Street' if foundry else 'Lantern Lane' 
        assert district in name(),name()
        print(f'PASS real X11/SDL keyboard reversed through the Market Street mouth into {district} at {coords()}.')
        moving=speed()
    elif '--north' in sys.argv:
        hold_until('s',lambda:coords()[1]>28.,18)
        assert 'North Market' in name(),name()
        hold_until('space',lambda:speed()==0,5)
        x('key','e');wait_until(lambda:'Exiting sedan' in name(),2);wait_until(lambda:'E enter sedan' in name(),3)
        assert 'North Market' in name(),name()
        x('key','e');wait_until(lambda:'Entering sedan' in name(),2);wait_until(lambda:'0 km/h' in name(),3)
        hold_until('w',lambda:coords()[1]<12.,10);moving=speed()
        assert 'North Market' not in name(),name()
        print('PASS real keyboard reversed from original spawn across old north boundary, exited and re-boarded in North Market, then drove forward to the old street.')
    else:
        hold_until('w',lambda:speed()>=18,4);moving=speed()
    if '--yard' in sys.argv:
        hold_until('w',lambda:coords()[1]<-43.0,8)
        hold_until('space',lambda:speed()<=16,5)
        start=time.monotonic()
        while coords()[1]>-80.05 and time.monotonic()-start<18:
            if speed()<10:hold_until('w',lambda:speed()>=14,4)
            else:time.sleep(.05)
        assert coords()[1]<-80.0 and 'South Loading Yard' in name(),name()
    if city_map:
        assert moving>0 and 'M close map' in name(),name()
        x('key','m');wait_until(lambda:'M city map' in name(),2)
        if radar:assert_radar(True)
        if pin:assert_pin(radar_box,True)
        x('key','m');wait_until(lambda:'M close map' in name(),2)
    hold_until('space',lambda:speed()==0,5)
    x('key','e');wait_until(lambda:'Exiting sedan' in name(),2);wait_until(lambda:'E enter sedan' in name(),3)
    if '--yard' in sys.argv:
        assert 'South Loading Yard' in name(),name()
        print(f'PASS normal live keyboard reaches the new district, brakes and exits at {coords()}.')
    if city_map:
        assert 'M close map' in name(),name()
        if pin:
            assert_pin(pin_b,True);click(710,264,3);assert_pin(pin_b,False);capture_pin_proof("cleared")
            if distance_card:
                assert_pin(card_box,False)
                print('PASS live full-map distance card shows with a destination and clears with the pin.')
            print('PASS actual SDL window pixels and real X11 mouse: set, reject invalid click, close and reopen with same pin, replace, retain across boarding and driving, clear after exit.')
        x('key','m');wait_until(lambda:'M city map' in name(),2)
        if pin:assert_pin(radar_box,False)
        if radar:
            assert_radar(True)
            print('PASS actual SDL window pixels: minimap visible on spawn, in the sedan and after exit; hidden under overview.')
        print('PASS real X11 M key: map opens on foot, stays open through boarding and driving, and closes and reopens in the sedan; Space, E and Escape still work.')
    x('key','Escape');assert p.wait(timeout=4)==0
    print(f'PASS real X11/SDL keyboard: WASD approach, E board, drive ({moving} km/h), Space stop, E exit, Esc quits cleanly.')
finally:
    if p.poll() is None:p.terminate();p.wait(timeout=3)
    print(p.stdout.read(),end='')

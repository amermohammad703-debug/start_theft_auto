#!/usr/bin/env python3
import os,sys,subprocess,time
with open('/tmp/librw-market-xvfb.log','w') as log:
    p=subprocess.Popen(['Xvfb',':147','-screen','0','1100x720x24','-nolisten','tcp'],stdout=log,stderr=log)
    try:
        for _ in range(30):
            if os.path.exists('/tmp/.X11-unix/X147'):break
            if p.poll() is not None: raise RuntimeError('Xvfb startup failed')
            time.sleep(.05)
        r=subprocess.run(sys.argv[1:],env={**os.environ,'DISPLAY':':147','SDL_VIDEODRIVER':'x11'},timeout=75)
    finally:
        p.terminate();p.wait(timeout=3)
sys.exit(r.returncode)

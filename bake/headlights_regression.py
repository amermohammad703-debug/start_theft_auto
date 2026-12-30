#!/usr/bin/env python3
"""Replay fixed-light pictures, full-dusk routes and inherited controls under X11."""
import os, subprocess as sp, sys
from pathlib import Path
source=Path(__file__).resolve().parents[1]
root=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
base={'LP_NUM_THREADS':'1','SDL_AUDIODRIVER':'dummy','MARKET_SERVICE_DELAY':'330','MARKET_REQUIRE_ZEBRA_HOLD':'1'}
def run(name, extra, src=source):
    cwd=root/name;cwd.mkdir(exist_ok=True,parents=True)
    with (root/(name+'.log')).open('w') as f:
        code=sp.run([src/'bin/market',src/'assets','--test'],cwd=cwd,env={k:v for k,v in {**os.environ,**base,**extra}.items() if v!=''},stdout=f,stderr=sp.STDOUT).returncode
    result=(root/(name+'.log')).read_text()
    if code: raise RuntimeError(f'{name} exited {code}: '+result[-2600:])
    return result
if mode=='proof':
    result=run('proof',{'MARKET_HEADLIGHT_PROOF':'1','MARKET_DUSK_PROOF':'1','MARKET_COOPER_PROOF':'1','MARKET_COOPER_LIFE_PROOF':'1',**({'MARKET_HEADLIGHT_TIMING':'1'} if 'MARKET_HEADLIGHT_TIMING' in os.environ else {})})
    assert 'PASS headlights:' in result and 'PASS presentation clock' in result
elif mode=='timings':
    for d in (0,135,260,330,400,540,720,1080,1530):
        result=run(f'timing-{d}',{'MARKET_DUSK_FULL':'1','MARKET_SERVICE_DELAY':str(d),'MARKET_REQUIRE_ZEBRA_HOLD':'1' if d==330 else ''})
        for line in ('Cooper Row','Lantern Lane:','city block','east city block','Freight Road','Cooper traffic','Cooper sidewalk Hardware','Cooper sidewalk Textiles'):
            assert any(x.startswith('PASS '+line) for x in result.splitlines()),line
        print(f'{d} PASS full-dusk routes and local traffic, including Cooper Row and Freight Road',flush=True)
elif mode=='inherited':
    flags={k:'1' for k in ('MARKET_CITY_MAP_PROOF','MARKET_MINIMAP_PROOF','MARKET_DESTINATION_PROOF','MARKET_DOCK_RETURN_PROOF','MARKET_HARBOR_WALKWAY_PROOF','MARKET_ARRIVAL_PROOF','MARKET_FREIGHT_PROOF')}
    run('inherited-day',flags)
    run('inherited-dusk',{**flags,'MARKET_DUSK_FULL':'1'})
    run('beacon-dusk',{'MARKET_DUSK_FULL':'1','MARKET_COOPER_PROOF':'1','MARKET_BEACON_PROOF':'1'})
    if len(sys.argv)>3:
        old=Path(sys.argv[3]).resolve()
        run('previous-day',flags,old)
        run('previous-dusk',{'MARKET_DUSK_PROOF':'1','MARKET_COOPER_PROOF':'1','MARKET_COOPER_LIFE_PROOF':'1'},old)
else: raise ValueError(mode)

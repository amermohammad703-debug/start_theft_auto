#!/usr/bin/env python3
"""Replay rear lights, inherited lighting and full-dusk city systems under X11."""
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
    keys=('MARKET_TAILLIGHT_PROOF','MARKET_HEADLIGHT_PROOF','MARKET_DUSK_PROOF','MARKET_COOPER_PROOF','MARKET_COOPER_LIFE_PROOF')
    result=run('proof',{k:'1' for k in keys})
    assert all(x in result for x in ('PASS tail and brake lights','PASS headlights:','PASS presentation clock'))
elif mode=='benchmark':
    result=run('benchmark',{'MARKET_TAILLIGHT_PROOF':'1','MARKET_TAILLIGHT_TIMING':'1'})
    print(next(line for line in result.splitlines() if line.startswith('REAR BENCH')))
elif mode=='previous':
    keys=('MARKET_HEADLIGHT_PROOF','MARKET_DUSK_PROOF','MARKET_COOPER_PROOF','MARKET_COOPER_LIFE_PROOF')
    run('previous-proof',{k:'1' for k in keys},Path(sys.argv[3]).resolve())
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
else: raise ValueError(mode)

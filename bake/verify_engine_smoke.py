#!/usr/bin/env python3
"""Check actual hood plume pixels while leaving the old tailpiece and map unchanged."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops

bounds={
    'light':((490,174,585,313),1600),
    'medium':((461,149,583,319),5000),
    'heavy':((448,78,608,323),10000),
    'close':((425,52,630,368),16500),
    'move':((500,114,635,291),4500),
    'rain':((448,78,608,323),10000),
}
for frames in map(Path,argv[1:]):
    counts={}
    tests={**bounds,**({'bench':bounds['rain']} if (frames/'smoke-bench-on.ppm').exists() else {})}
    for name,(limit,minimum) in tests.items():
        off,on=(Image.open(frames/f'smoke-{name}-{state}.ppm').convert('RGB') for state in ('off','on'))
        assert off.size==on.size==(960,540)
        diff=ImageChops.difference(off,on);b=diff.getbbox();count=sum(diff.convert('L').histogram()[10:])
        assert b is not None and count>=minimum,(name,b,count)
        assert b[0]>=limit[0] and b[1]>=limit[1] and b[2]<=limit[2] and b[3]<=limit[3],(name,b)
        counts[name]=count
        print(f'{frames.name} {name}: {b}, {count} visible changed pixels')
    assert counts['heavy']>counts['medium']*1.5>counts['light']*2.25
    for name in ('single','curb','repaired','map','remote'):
        assert (frames/f'smoke-{name}-off.ppm').read_bytes()==(frames/f'smoke-{name}-on.ppm').read_bytes(),name
        print(f'{frames.name} {name}: byte identical')

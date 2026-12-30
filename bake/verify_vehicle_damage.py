#!/usr/bin/env python3
"""Inspect the damaged paint and sheet metal region, compare exact negative controls."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops

bounds={
    'curb':((408,230,565,381),1700),
    'parked':((410,277,593,371),1150),
    'grade1':((353,269,522,363),300),
    'grade3':((347,265,534,375),1300),
    'rear':((344,283,563,364),425),
    'rain':((347,265,534,376),950),
}
for frames in map(Path,argv[1:]):
    counts={}
    tests={**bounds,**({'bench':bounds['rain']} if (frames/'damage-bench-on.ppm').exists() else {})}
    for name,(limit,minimum) in tests.items():
        off,on=(Image.open(frames/f'damage-{name}-{state}.ppm').convert('RGB') for state in ('off','on'))
        assert off.size==on.size==(960,540)
        diff=ImageChops.difference(off,on);b=diff.getbbox();count=sum(diff.convert('L').histogram()[10:])
        assert b is not None and count>=minimum,(name,b,count)
        assert b[0]>=limit[0] and b[1]>=limit[1] and b[2]<=limit[2] and b[3]<=limit[3],(name,b)
        counts[name]=count
        print(f'{frames.name} {name}: {b}, {count} visible changed pixels')
    assert counts['grade3']>2.5*counts['grade1']
    for name in ('soft','repaired','far-side','map','remote'):
        assert (frames/f'damage-{name}-off.ppm').read_bytes()==(frames/f'damage-{name}-on.ppm').read_bytes(),name
        print(f'{frames.name} {name}: byte identical')

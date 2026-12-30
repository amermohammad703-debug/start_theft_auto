#!/usr/bin/env python3
"""Check matched pairs for tire flattening, contact dust and the placed strip."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops

bounds={
    'first':((279,241,510,364),3500),
    'dust':((241,127,771,395),26500),
    'rear':((210,225,612,376),5600),
    'flat':((356,127,609,379),19500),
    'after':((210,225,612,376),5600),
    'strip':((344,226,607,438),5500),
    'rain':((210,225,612,376),5500),
}
for frames in map(Path,argv[1:]):
    counts={}
    for name,(limit,minimum) in bounds.items():
        off,on=(Image.open(frames/f'tire-{name}-{state}.ppm').convert('RGB') for state in ('off','on'))
        assert off.size==on.size==(960,540)
        diff=ImageChops.difference(off,on);b=diff.getbbox();count=sum(diff.convert('L').histogram()[10:])
        assert b is not None and count>=minimum,(name,b,count)
        assert b[0]>=limit[0] and b[1]>=limit[1] and b[2]<=limit[2] and b[3]<=limit[3],(name,b)
        counts[name]=count
        print(f'{frames.name} {name}: {b}, {count} changed visible pixels')
    for name in ('bypass','repaired','map','remote'):
        assert (frames/f'tire-{name}-off.ppm').read_bytes()==(frames/f'tire-{name}-on.ppm').read_bytes(),name
        print(f'{frames.name} {name}: byte identical')

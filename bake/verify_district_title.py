#!/usr/bin/env python3
"""Verify district-only bounds, legibility and hidden controls in paired captures."""
from pathlib import Path
from math import floor
from sys import argv
from PIL import Image, ImageChops

root, log = map(Path, argv[1:3]);
labels={'walk-day': ('North Market', 'foot'), 'drive-rain': ('Foundry Street', 'car')}
controls='initial hidden-radar full-map expired'.split()
expected={**labels, 'initial': ('Market Street','foot'), 'hidden-radar':labels['walk-day'],
          'full-map':labels['walk-day'], 'expired':labels['walk-day']}
colors={'ink':(13,22,27),'mint':(94,224,196),'white':(240,242,224)}
glyphs={'A':'0E11111F111111','D':'1E11111111111E','E':'1F10101E10101F', 'F':'1F10101E101010','H':'1111111F111111','K':'11121418141211',
        'M':'111B1515111111','N':'11191513111111','O':'0E11111111110E','R':'1E11111E141211','S':'0F10100E01011E',
        'T':'1F040404040404','U':'1111111111110E','Y':'11110A04040404',' ':'00000000000000'}
rows={}
for l in log.read_text().splitlines():
    if l.startswith('DISTRICT ') and ' | ' in l:
        n, zone, title, actor=l.split(' | '); rows[n[9:]]=(zone,title,actor)
assert rows == {n:(v[0],'' if n in ('initial','expired') else v[0],v[1]) for n,v in expected.items()}, rows
assert {f.name for f in root.glob('*.ppm')} == {f'district-{n}-{s}.ppm' for n in expected for s in ('off','on')}
for n in (*labels,*controls):
    off,on=[Image.open(root/f'district-{n}-{s}.ppm').convert('RGB') for s in ('off','on')]; assert on.size == off.size == (960,540)
    diff=ImageChops.difference(on,off); box=diff.getbbox()
    if n in controls:
        assert box is None,(n,box)
        print(f'PASS {n}: exact controls');continue
    start={'walk-day':765,'drive-rain':739}[n]; assert box==(start,485,932,509),(n,box)
    assert all(on.getpixel((x,508)) == colors['mint'] for x in range(start,932))
    title=labels[n][0].upper(); s=2.15; origin=932-12-len(title)*6*s+6
    for j,k in enumerate(title):
        for r in range(7):
            mask=int(glyphs[k][2*r:2*r+2],16)
            for c in range(5):
                at=(floor(origin+(j*6+c+.5)*s),floor(488.5+(r+.5)*s))
                assert on.getpixel(at) == colors['white' if mask&(16>>c) else 'ink'], (n,k,r,c,at,on.getpixel(at))
    print(f'PASS {n}: {title} exact glyphs and title-only pixel bounds {box}')

#!/usr/bin/env python3
"""Check the stencil bounds and read its visible pixels in both close-ups."""
from math import floor
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

root=Path(argv[1]); areas={'market':((395,242,565,292),8184),'harbor-rain':((395,242,565,292),8186),'street':((447,233,511,263),1355)}
controls='back far simplified full-map'.split()
words=tuple('0'.join(row) for row in zip(*('110 101 110 101 101'.split(),'111 100 110 100 111'.split(),
        '111 100 110 100 100'.split(),'101 101 101 101 111'.split(),'111 100 111 001 111'.split(),'111 100 110 100 111'.split())))
assert {f.name for f in root.glob('*.ppm')} == {f'refuse-{n}-{s}.ppm' for n in (*areas,*controls) for s in ('off','on')}
for n in (*areas,*controls):
    before,after=[Image.open(root/f'refuse-{n}-{s}.ppm').convert('RGB') for s in ('off','on')]; assert before.size==after.size==(960,540)
    d=ImageChops.difference(before,after); box=d.getbbox()
    if n in controls:
        assert box is None,(n,box)
        print(f'PASS {n}: exact control'); continue
    assert box==areas[n][0],(n,box)
    mask=ImageChops.lighter(ImageChops.lighter(*d.split()[:2]),d.split()[2]); count=960*540-mask.histogram()[0]
    assert count==areas[n][1],(n,count)
    if n!='street':
        for y,row in zip((250,256,262,267,272),words):
            for c,bit in enumerate(row):
                part=sum(after.getpixel((floor(412+(c+.5)*5.96),y))); assert part<90 if bit=='1' else part>160,(n,y,c,part)
        print(f'PASS {n}: REFUSE reads upright; {count} stencil-only pixels')
    else:
        print(f'PASS {n}: {count} stencil-only pixels in sidewalk view')

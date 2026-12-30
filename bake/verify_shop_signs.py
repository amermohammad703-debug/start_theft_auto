#!/usr/bin/env python3
"""Fixed-time sign checks: light stays on the actual boards."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops,ImageStat
root=Path(argv[1]);

def difference(tag):
    off,on=(root/f'shops-{tag}-{s}.ppm' for s in ('off','on'))
    if tag in ('day','anvil-day','remote','map'):
        assert off.read_bytes()==on.read_bytes(),tag
        return None
    return ImageChops.difference(Image.open(off).convert('RGB'),Image.open(on).convert('RGB'))

def visible(i,t=12):return sum(max(c)>t for c in i.get_flattened_data())
for t in ('day','anvil-day','remote','map'):
    assert difference(t) is None
    print(f'PASS {t}: byte-identical with the sign glow enabled or disabled')
for t in ('market','rain','anvil','anvil-rain','start'):
    d=difference(t);x0,y0,x1,y1=d.getbbox();n=visible(d)
    assert 245<=y0<y1<=301,(t,d.getbbox())
    if t=='start':
        assert x0>465 and 450<n<1400,(t,x0,n)
    else:
        assert 10000<n<19500,(t,n)
    if t in ('market','rain'):
        market=d.crop((157,246,460,288));vinyl=d.crop((475,246,922,288))
        red=ImageStat.Stat(market).mean;blue=ImageStat.Stat(vinyl).mean
        assert red[0]>red[2]+8 and blue[2]>blue[0]+6 and visible(market)>3600 and visible(vinyl)>4100,(t,red,blue)
    print(f'PASS {t}: {n} visibly brighter pixels, all inside sign strip {d.getbbox()}')
if (root/'shops-bench-on.ppm').is_file():
    d=difference('bench');n=visible(d);assert n>=180,(n,d.getbbox());print(f'PASS matched chase benchmark camera faces an active sign: {n} visible pixels in {d.getbbox()}')

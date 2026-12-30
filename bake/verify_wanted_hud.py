#!/usr/bin/env python3
"""Read the actual screen output with the wanted overlay toggled."""
from pathlib import Path
import sys
from PIL import Image, ImageChops

p = Path(sys.argv[1])
positive = {
    'close-high': (255,219,110), 'close-low': (161,97,36), 'rain': (255,219,110),
    'escape-high': (209,222,230), 'timer-high': (209,222,230), 'timer-low': (92,110,120),
}
blank = ('normal','light-bump','taxi-hit','returning','patrol-again','escaped','on-foot','full-map','no-radar')
for name in (*positive, *blank):
    off,on = [Image.open(p/f'wanted-{name}-{state}.ppm').convert('RGB') for state in ('off','on')]
    diff=ImageChops.difference(off,on)
    box=diff.getbbox()
    if name in blank:
        assert not box,(name,box)
        print(f'PASS {name}: exact')
        continue
    assert box==(124,356,155,387),(name,box)
    channels=diff.split()
    mask=ImageChops.lighter(ImageChops.lighter(channels[0],channels[1]),channels[2]).point(lambda v: 255 if v else 0)
    assert 450<=mask.histogram()[255]<=456,(name,mask.histogram()[255])
    actual=on.getpixel((139,370))
    assert all(abs(a-b)<=2 for a,b in zip(actual,positive[name])),(name,actual)
    print(f'PASS {name}: {mask.histogram()[255]} changed pixels, same bounded silhouette, RGB {actual}')
assert len(list(p.glob('wanted-*.ppm')))==30

#!/usr/bin/env python3
"""Check material, particle motion, and unobstructed map UI in matched rain views."""
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import sys

root = Path(sys.argv[1])

def load(stem):
    return Image.open(root / f'rain-{stem}.ppm').convert('RGB')

for site in ('market', 'east'):
    dry, wet, a, b = (load(f'{site}-{key}') for key in ('dry', 'wet-only', 'shower-a', 'shower-b'))
    radar = (25, 383, 156, 511)
    asphalt = (643, 369, 911, 533)
    assert all(not ImageChops.difference(wet.crop(radar), frame.crop(radar)).getbbox() for frame in (a,b)), site
    assert dry.crop((80,438,98,451)).tobytes() == wet.crop((80,438,98,451)).tobytes(), site
    span = ImageStat.Stat(ImageChops.difference(dry.crop(asphalt), wet.crop(asphalt))).mean
    assert sum(span) > 4, (site, span)

    def marked(frame):
        get_pixels = lambda im: im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata()
        return {i for i,(p,q) in enumerate(zip(get_pixels(wet),get_pixels(frame))) if sum(abs(c-d) for c,d in zip(p,q)) > 19}

    first, second = map(marked, (a,b))
    assert 80 < len(first) < 16000 and 80 < len(second) < 16000, (site, len(first), len(second))
    sectors = {(i % a.width >= a.width//2, i // a.width >= a.height//2) for i in first}
    assert len(sectors) >= 3, (site, sectors)
    moved = len(first ^ second) / len(first | second)
    assert moved > .64, (site, moved)
    if site == 'market':
        patch = (508,145,516,154)
        r,g,blue = a.getpixel((512,149))
        assert r > 210 and g < 100 and blue < 100 and all(frame.crop(patch).tobytes() == wet.crop(patch).tobytes() for frame in (a,b))
    print(f'PASS {site}: altered asphalt; {len(first)} and {len(second)} selected rain pixels, {moved:.0%} changed between phases, radar unobscured')
assert not ImageChops.difference(load('east-map-shower'), load('east-map-no-drops')).getbbox()
print('PASS full map is identical with or without falling rain enabled')

#!/usr/bin/env python3
"""Check that the cap effect is visible and the matched control frames stay identical."""
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

changed = {
    'air': ((500, 223, 614, 325), 600),
    'wheel': ((553, 241, 702, 363), 1200),
    'roll': ((410, 193, 570, 316), 3000),
    'rest': ((429, 226, 540, 298), 600),
    'chase': ((565, 280, 621, 359), 220),
}
for frames in map(Path, argv[1:]):
    tests = {**changed, **({'bench': changed['chase']} if (frames/'hubcap-bench-on.ppm').exists() else {})}
    for name, (bounds, minimum) in tests.items():
        off, on = (Image.open(frames/f'hubcap-{name}-{state}.ppm').convert('RGB') for state in ('off', 'on'))
        assert off.size == on.size == (960, 540), name
        delta = ImageChops.difference(off, on)
        bbox = delta.getbbox()
        lum = delta.convert('L')
        count = sum(lum.histogram()[10:])
        assert bbox is not None and count >= minimum, (name, bbox, count)
        assert bbox[0] >= bounds[0] and bbox[1] >= bounds[1] and bbox[2] <= bounds[2] and bbox[3] <= bounds[3], (name, bbox)
        if name == 'wheel':
            for part, region in {'bare hub': (566, 278, 610, 339), 'loose cap': (630, 252, 675, 305)}.items():
                pixels = sum(lum.crop(region).histogram()[10:])
                assert pixels >= 150, (part, pixels)
        print(f'{frames.name} {name}: {bbox}, {count} changed pixels at luminance delta >= 10')
    for name in ('map', 'remote', 'repaired', 'soft'):
        assert (frames/f'hubcap-{name}-off.ppm').read_bytes() == (frames/f'hubcap-{name}-on.ppm').read_bytes(), name
        print(f'{frames.name} {name}: byte identical')

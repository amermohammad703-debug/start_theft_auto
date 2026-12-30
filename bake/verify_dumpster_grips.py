#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops

folder = Path(sys.argv[1])
expected = {
    'north-market': ((400,230,606,268),952),
    'yard-rain': ((400,230,606,268),952),
    'street-view': ((454,248,541,259),177),
    'far': (None,0), 'silhouette': (None,0), 'map-control': (None,0),
}
for name, expect in expected.items():
    with Image.open(folder / f'dumpster-grips-{name}-off.ppm') as off, Image.open(folder / f'dumpster-grips-{name}-on.ppm') as on:
        assert off.size == on.size == (960, 540) and off.mode == on.mode == 'RGB'
        difference = ImageChops.difference(off, on)
        actual = difference.getbbox(), sum(rgb != (0, 0, 0) for rgb in getattr(difference, "get_flattened_data", difference.getdata)())
        assert actual == expect, (name, actual, expect)
        print(f'PASS {name}: {actual}')

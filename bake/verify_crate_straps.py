#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops

folder = Path(sys.argv[1])
expected = {
    'yard-dry': ((360,157,577,456),4803),
    'yard-rain': ((360,157,577,440),4585),
    'street-view': ((433,228,524,330),432),
    'far': (None,0), 'silhouette': (None,0), 'map-control': (None,0),
}
for name, expect in expected.items():
    with Image.open(folder / f'crate-straps-{name}-off.ppm') as off, Image.open(folder / f'crate-straps-{name}-on.ppm') as on:
        assert off.size == on.size == (960, 540) and off.mode == on.mode == 'RGB'
        difference = ImageChops.difference(off, on)
        actual = difference.getbbox(), sum(rgb != (0, 0, 0) for rgb in getattr(difference, "get_flattened_data", difference.getdata)())
        assert actual == expect, (name, actual, expect)
        print(f'PASS {name}: {actual}')

#!/usr/bin/env python3
"""Matched 960x540 desktop captures for the pedestrian visual-only overlay."""
from pathlib import Path
import sys
from PIL import Image, ImageChops

windows = {
    'brace': (334, 170, 534, 362),
    'side': (459, 175, 570, 374),
    'step': (203, 203, 375, 360),
    'street': (390, 173, 530, 331),
    'chase': (592, 216, 682, 324),
    'wet-step': (231, 203, 350, 356),
    'bench': (593, 216, 682, 323),
}
root = Path(sys.argv[1])
for shot in ('brace', 'side', 'step', 'street', 'chase', 'wet-step', 'map', 'remote', 'resume', 'bench'):
    off, on = (root / f'flinch-{shot}-{state}.ppm' for state in ('off', 'on'))
    if shot == 'bench' and not off.exists() and not on.exists():
        continue
    if shot not in windows:
        assert off.read_bytes() == on.read_bytes(), shot
        print(f'PASS {shot}: byte identical')
        continue
    with Image.open(off) as a, Image.open(on) as b:
        assert a.size == b.size == (960, 540) and a.mode == b.mode == 'RGB', shot
        d = ImageChops.difference(a, b).convert('L').point(lambda x: 255 if x >= 10 else 0)
    box = d.getbbox()
    n = d.histogram()[-1]
    x0, y0, x1, y1 = windows[shot]
    assert box and 1000 <= n <= 18000, (shot, n, box)
    assert x0 <= box[0] < box[2] <= x1 and y0 <= box[1] < box[3] <= y1, (shot, box)
    print(f'PASS {shot}: {n} visible changed pixels, bounded to {box}')

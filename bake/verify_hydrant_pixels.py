#!/usr/bin/env python3
"""Check the plume and new hydrant pose in the replay's matched camera views."""
from pathlib import Path
import sys
from PIL import Image, ImageChops


def frame(p):
    with Image.open(p) as img:
        assert img.size == (960, 540), p
        return img.convert('RGB')


def changed(a, b):
    return ImageChops.difference(a, b).convert('L').point(lambda n: 255 if n > 18 else 0)


def pixels(mask):
    return mask.histogram()[-1]


root = Path(sys.argv[1])
for i, region in enumerate(((395, 156, 493, 336), (392, 127, 485, 331))):
    up, moving, jet, down = [frame(root / f'hydrant-{n}-{i}.ppm')
                             for n in ('upright', 'tumble', 'jet', 'rest')]
    n = pixels(changed(up, moving))
    assert 1100 < n < 2900 and 900 < pixels(changed(up, down)) < 2900
    flow = changed(moving, jet)
    plume = pixels(flow.crop(region))
    assert 1650 < plume < 4400 and plume >= pixels(flow) * .83
    assert pixels(changed(jet, down)) > 2200
    print(f'PASS hydrant {i}: {n} moved pixels, water changes {plume} pixels in the local plume, stopped spray distinct.')

for shot in ('day-jet', 'stock-spray'):
    frame(root / f'hydrant-{shot}.ppm')
a, b = [frame(root / f'hydrant-map-{n}.ppm').crop((63, 31, 896, 507)).tobytes()
        for n in ('upright', 'broken')]
assert a == b
print('PASS map panel byte-identical with the hydrant standing or while its jet is active.')

if len(sys.argv) == 6:
    for prefix, low, high, args in (
            ('hydrant', 650, 2700, sys.argv[2:4]), ('board', 5500, 22000, sys.argv[4:6])):
        a, b = [[frame(Path(d) / f'{prefix}-bench-{n}.ppm') for n in ('off', 'on')] for d in args]
        assert all(x.tobytes() == y.tobytes() for x, y in zip(a, b))
        n = pixels(changed(*a))
        assert low < n < high, (prefix, n)
        print(f'PASS {prefix} timing pair: {n} visible changed pixels; both states byte-identical between repeats.')

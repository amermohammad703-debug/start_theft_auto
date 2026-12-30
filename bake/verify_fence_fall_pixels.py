#!/usr/bin/env python3
"""Check the matched impact stills and optional repeated timing snapshots."""
import sys
from pathlib import Path
from PIL import Image, ImageChops


def frame(path):
    with Image.open(path) as im:
        assert im.size == (960, 540), path
        return im.convert('RGB')


def differences(a, b):
    return sum(max(pixel) > 17 for pixel in ImageChops.difference(a, b).get_flattened_data())


root = Path(sys.argv[1])
for i in range(6):
    up, bend, down = [frame(root / f'fence-{state}-{i}.ppm')
                      for state in ('upright', 'bend', 'rest')]
    a, b, c = differences(up, bend), differences(bend, down), differences(up, down)
    assert all(900 < n < 23000 for n in (a, b, c)), (i, a, b, c)
    print(f'PASS yard {i}: upright to bend {a}; bend to rest {b}; upright to rest {c} pixels.')

for state in ('bend', 'rest'):
    frame(root / f'fence-stock-{state}.ppm')
a, b = [frame(root / f'fence-map-{state}.ppm').crop((63, 31, 896, 507))
        for state in ('upright', 'rest')]
assert a.tobytes() == b.tobytes()
print('PASS full-map panel is unchanged with a fallen yard fence.')

if len(sys.argv) == 6:
    for prefix, names, args in [('fence', ('upright', 'rest'), sys.argv[2:4]),
                                ('board', ('off', 'on'), sys.argv[4:6])]:
        pair = [frame(Path(args[0]) / f'{prefix}-bench-{state}.ppm') for state in names]
        for state, before in zip(names, pair):
            assert before.tobytes() == frame(Path(args[1]) / f'{prefix}-bench-{state}.ppm').tobytes()
        n = differences(*pair)
        assert (350 if prefix == 'fence' else 2000) < n < 25000, (prefix, n)
        print(f'PASS {prefix} timing frames: {n} changed pixels; both states byte-identical between runs.')

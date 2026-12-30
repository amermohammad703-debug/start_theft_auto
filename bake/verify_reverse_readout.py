#!/usr/bin/env python3
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

frames = Path(argv[1]); prefix = 'reverse-readout-'
expected = {
    **dict.fromkeys(('reverse-day', 'reverse-rain'), ((233, 468, 252, 486), 342)),
    **dict.fromkeys(('foot', 'board', 'seated', 'forward', 'hidden-radar', 'full-map', 'braked',
                     'reverse-creep', 'reverse-full-map', 'reverse-hidden-radar',
                     'reverse-braked', 'exiting', 'exited'), (None, 0)),
}
assert {p.name for p in frames.glob('*.ppm')} == {f'{prefix}{tag}-{mode}.ppm' for tag in expected for mode in ('off', 'on')}
for tag, pattern in expected.items():
    before, after = (Image.open(frames / f'{prefix}{tag}-{mode}.ppm').convert('RGB') for mode in ('off', 'on'))
    assert before.size == after.size == (960, 540)
    delta = ImageChops.difference(before, after)
    box = delta.getbbox()
    raw = delta.crop(box).tobytes() if box else b""
    count = sum(bool(r | g | b) for r, g, b in zip(raw[::3], raw[1::3], raw[2::3]))
    assert (box, count) == pattern, (tag, box, count, pattern)
    print(f'PASS {tag}: {count} changed pixels, bounds {box}')

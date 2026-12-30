#!/usr/bin/env python3
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

frames = Path(argv[1]); prefix = 'boarding-hint-'
expected = {
    **dict.fromkeys(('ready','rain-pin','ready-again'), ((164,468,291,486), 2286)),
    **dict.fromkeys(('spawn','blocked','map','entering','seated','exiting'), (None,0)),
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

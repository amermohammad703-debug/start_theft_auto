#!/usr/bin/env python3
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

frames = Path(argv[1]); prefix = 'signal-backplates-'
expected = {
    'cooper': ((228,216,746,318), 2202),
    'disabled': (None,0),
    'foundry-rain': ((376,215,960,318), 2010),
    'market-amber': ((287,217,727,442), 2393),
    'market-green': ((212,215,660,459), 2580),
    'market-red': ((212,215,660,459), 2557),
    'rear': ((455,223,503,304), 1203),
    'street-view': ((345,213,558,349), 411),
}
active_lenses = {
    'market-green': ((477,286),(50,224,158)),
    'market-amber': ((475,262),(243,181,48)),
    'market-red': ((477,235),(245,66,50)),
    'foundry-rain': ((477,235),(244,65,50)),
    'cooper': ((477,286),(50,225,159)),
    'street-view': ((479,229),(243,181,54)),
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
    if tag in active_lenses:
        point, rgb = active_lenses[tag]
        assert before.getpixel(point) == after.getpixel(point) == rgb, (tag,point,rgb)
    print(f'PASS {tag}: {count} changed pixels, bounds {box}')

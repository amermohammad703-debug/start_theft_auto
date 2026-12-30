#!/usr/bin/env python3
"""Compare paired live radar captures and nine exact controls."""
from math import hypot
from pathlib import Path
from re import MULTILINE, findall
from sys import argv
from PIL import Image, ImageChops

root, log = Path(argv[1]), Path(argv[2])
shown = {
    'close-red': ((80, 415, 94, 429), 112, True),
    'rain-blue': ((84, 415, 98, 429), 112, False),
    'heading-rotated': ((60, 441, 74, 455), 112, True),
    'escape-with-pin': ((84, 476, 99, 491), 113, False),
}
hidden = 'escaped full-map light-bump no-radar normal on-foot returned returning taxi-hit'.split()
expected = {f'blip-{n}-{s}.ppm' for n in (*shown, *hidden) for s in ('off', 'on')}
assert {p.name for p in root.glob('*.ppm')} == expected
coords = {n: tuple(map(float, (x, y))) for n, x, y in findall(r'^BLIP POS (\S+) ([\d.]+) ([\d.]+) gap ', log.read_text(), flags=MULTILINE)}
assert coords.keys() == shown.keys()
for name in (*shown, *hidden):
    before, after = [Image.open(root/f'blip-{name}-{s}.ppm').convert('RGB') for s in ('off', 'on')]
    assert before.size == after.size == (960, 540)
    delta = ImageChops.difference(before, after)
    if name in hidden:
        assert not delta.getbbox(), name
        print(f'PASS {name}: exact pixel control')
        continue
    box, count, red_beat = shown[name]
    assert delta.getbbox() == box, name
    assert sum(any(p) for p in delta.getdata()) == count, name
    x, y = coords[name]
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    assert hypot(x - cx, y - cy) < 1 and 22.9 <= hypot(x - 90, y - 445) <= 49.1
    reds = after.getpixel((round(x)-2, round(y)))
    blues = after.getpixel((round(x)+2, round(y)))
    assert reds[0] > max(reds[1:]) and blues[2] > max(blues[:2]), (name, reds, blues)
    assert reds[0] == (255 if red_beat else 156) and blues[2] == (186 if red_beat else 255), (name, reds, blues)
    print(f'PASS {name}: {count} pixels at ({x:.2f}, {y:.2f}); red/blue beat {reds}/{blues}')

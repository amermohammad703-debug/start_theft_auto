#!/usr/bin/env python3
"""Read the digits from matched desktop frames, then check against flat world positions."""
from math import floor, hypot
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

root, replay = map(Path, argv[1:3])
visible = {'far-foot': (106, 'foot'), 'walk-start': (16, 'foot'), 'walk-near': (11, 'foot'), 'car-rain': (92, 'car')}
controls = 'unset full-map hidden-radar arrived manual-clear'.split()
fonts = {'1': (4,12,4,4,4,4,14), '0': (14,17,19,21,25,17,14), '2': (14,17,1,2,4,8,31),
         '6': (14,16,16,30,17,17,14), '9': (14,17,17,15,1,1,14), ' ': (0,)*7, 'M': (17,27,21,21,17,17,17)}
assert {f.name for f in root.glob('*.ppm')} == {f'pin-range-{v}-{s}.ppm' for v in (*visible, *controls) for s in ('off','on')}
rows = {}
for line in replay.read_text().splitlines():
    if line.startswith('PIN RANGE ') and not line.startswith('PIN RANGE BENCH '):
        _,_,tag,x,z,tx,tz,mode = line.split()
        x,z,tx,tz=map(float,(x,z,tx,tz)); rows[tag] = (floor(hypot(tx-x,tz-z)+.5),mode)
assert rows == visible, rows
for tag in (*visible,*controls):
    before, after = [Image.open(root/f'pin-range-{tag}-{s}.ppm').convert('RGB') for s in ('off','on')]
    assert before.size == after.size == (960, 540)
    delta=ImageChops.difference(before,after)
    if tag in controls:
        assert delta.getbbox() is None, tag
        print(f'PASS {tag}: exact pixels')
        continue
    width = 57 if rows[tag][0]>=100 else 48
    box=(164,493,164+width,511)
    assert delta.getbbox() == box, (tag,delta.getbbox())
    magenta=(240,140,247); white=(240,242,224)
    assert after.getpixel((165,500)) == magenta
    label=f'{rows[tag][0]} M'
    for j, char in enumerate(label):
        for r, mask in enumerate(fonts[char]):
            for c in range(5):
                x=floor(171+(j*6+c+.5)*1.55); y=floor(496.55+(r+.5)*1.55)
                assert (after.getpixel((x,y))==white) == bool(mask & (16>>c)), (tag,char,r,c)
    print(f'PASS {tag}: {label}, verified from coordinates and onscreen glyphs, bounded to {box}')

#!/usr/bin/env python3
"""Paired camera checks at contact and after the pole settles (only pose/light change)."""
from pathlib import Path
import sys
from PIL import Image, ImageChops
root=Path(sys.argv[1])
for i in (1,13,23,36):
    frames=[Image.open(root/f'pole-{n}-{i}.ppm').convert('RGB') for n in ('up','snap','fall','down')]
    assert all(f.size==(960,540) for f in frames)
    up,snap,fall,down=frames
    def pixels(a,b,n=17):
        return sum(max(p)>n for p in ImageChops.difference(a,b).get_flattened_data())
    a,b,c=pixels(up,snap),pixels(snap,fall),pixels(fall,down)
    assert 800<a<100000 and 120<b<17000 and 120<c<17000,(i,a,b,c)
    print(f'PASS {i}: lamp-out difference {a}; transition {b}; settled difference {c}.')
for n in ('stock-fall','stock-down'):
    assert Image.open(root/f'pole-{n}.ppm').size==(960,540)
panels=[Image.open(root/'pole-map-{}.ppm'.format(n)).crop((63,31,896,507)).tobytes() for n in ('pristine','fallen')]
assert panels[0]==panels[1]
print('PASS city map panel: byte-identical with the pole upright or fallen.')

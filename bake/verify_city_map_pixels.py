#!/usr/bin/env python3
"""Check the matched close/open render and four actual replay marker positions."""
from math import cos, hypot, sin
from pathlib import Path
import sys

folder, log = map(Path, sys.argv[1:3])
expanded="--cooper" in sys.argv[3:]
scale,origin_y=(1.93,291) if expanded else (2.23,258)

def read(name):
    tag, size, scale, body = (folder / name).read_bytes().split(b'\n', 3)
    assert (tag, size, scale, len(body)) == (b'P6', b'960 540', b'255', 960 * 540 * 3)
    return body

def color(image, x, y):
    i = (960 * y + x) * 3
    return tuple(image[i:i+3])

closed = read('city-map-closed-before.ppm')
assert closed == read('city-map-closed-after.ppm'), 'Closing map altered the matched street render'
opening = read('city-map-walking.ppm')
for y in range(540):
    # The 4px shadow outside the card belongs to the overlay too.
    for x0, x1 in ((0, 60), (900, 960)) if 29 <= y < 511 else ((0, 960),):
        a, b = (y*960+x0)*3, (y*960+x1)*3
        assert closed[a:b] == opening[a:b], 'Map changed a pixel outside the card'
assert opening != closed, 'Missing on-screen map'
print('PASS closing the map restores exactly the same street pixels; opening changes only the map rectangle.')

pointers = {}
for line in log.read_text().splitlines():
    if not line.startswith('CITY MAP city-map-'):
        continue
    _, _, name, wx, wz, angle, mode = line.split()
    x, y, a = 212 + scale * float(wx), origin_y - scale * float(wz), float(angle)
    image = read(name)
    marker = []
    for iy in range(round(y)-10, round(y)+11):
        for ix in range(round(x)-10, round(x)+11):
            if hypot(ix+.5-x, iy+.5-y) > 10:
                continue
            r,g,b = color(image, ix, iy)
            if r > 247 and g > 241 and 199 <= b <= 216:
                marker.append((ix+.5-x)*sin(a) - (iy+.5-y)*cos(a))
    assert len(marker) >= 30 and max(marker) > 7 and min(marker) > -6, (name, len(marker), marker)
    pointers[name] = (x,y,mode)
    print(f'PASS {name}: heading arrow at world position ({wx}, {wz}) in {mode} mode.')

assert len(pointers) == 4
assert pointers['city-map-walking.ppm'][2] == 'foot'
assert all(pointers[n][2] == 'car' for n in ('city-map-market.ppm', 'city-map-foundry.ppm', 'city-map-freight.ppm'))
assert pointers['city-map-market.ppm'][0] < 260 < 390 < pointers['city-map-freight.ppm'][0]
assert pointers['city-map-freight.ppm'][1] > pointers['city-map-foundry.ppm'][1]+130

def teal(c): return c[0] < 110 and c[1] > 210 and 175 <= c[2] <= 215

def amber(c): return c[0] > 245 and 174 <= c[1] <= 208 and 85 <= c[2] <= 115

xt=round(212+16*scale);xa=round(212+94.4*scale)
top_t,bottom_t=[round(origin_y+a*scale) for a in (41,63)]
top_a,bottom_a=[round(origin_y+a*scale) for a in (51,67)]
assert sum(teal(color(opening,xt,y)) for y in range(top_t,bottom_t)) >= (bottom_t-top_t)-4
assert .45*(bottom_a-top_a) <= sum(amber(color(opening,xa,y)) for y in range(top_a,bottom_a)) <= .85*(bottom_a-top_a)
print('PASS the Market Street route is a solid teal line and the Freight Road route is an amber dashed line in the chart.')

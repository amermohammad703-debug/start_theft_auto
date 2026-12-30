#!/usr/bin/env python3
"""Probe baked roof seats under the billboard and inspect matched output pixels."""
import re
from pathlib import Path
from struct import unpack_from
from sys import argv
from PIL import Image, ImageChops

src, frames = map(Path, argv[1:3])
header = (src / 'src/roof_billboard.hpp').read_text()
x0, y0, z0 = map(float, re.search(r'origin\{(-?[\d.]+)f,(-?[\d.]+)f,(-?[\d.]+)f\}', header).groups())
legs, rear, pad = (float(re.search(r'\b' + name + r'=(-?[\d.]+)f', header)[1]) for name in ('legs', 'rear', 'pad'))
points = [(x0 + depth + ux, z0 - leg + uz) for depth in (0, rear) for leg in (-legs, legs)
          for ux in (-pad, 0, pad) for uz in (-pad, 0, pad)]
hits = [[] for _ in points]
mesh = (src / 'assets/world/market_open.rwg').read_bytes()
magic, batches = unpack_from('<II', mesh)
assert magic == 0x32574752
p = 8
for _ in range(batches):
    _, n = unpack_from('<II', mesh, p)
    p += 8
    assert n % 3 == 0
    for k in range(0, n, 3):
        (x,y,z),(a,b,c),(d,e,f) = (unpack_from('<3f', mesh, p+(k+i)*48) for i in range(3))
        if max(y,b,e) < y0-.02 or min(x,a,d) > x0+pad or max(x,a,d) < x0+rear-pad or min(z,c,f) > z0+legs+pad or max(z,c,f) < z0-legs-pad:
            continue
        den = (c-f)*(x-d)+(d-a)*(z-f)
        if abs(den) < 1e-7:
            continue
        for (s,t), out in zip(points, hits):
            u = ((c-f)*(s-d)+(d-a)*(t-f))/den
            v = ((f-z)*(s-d)+(x-d)*(t-f))/den
            if min(u, v, 1-u-v) > -1e-5:
                out.append(y*u+b*v+e*(1-u-v))
    p += n*48
assert p == len(mesh)
heights = [max(out, default=-1) for out in hits]
assert all(.006 < height-y0 < .016 for height in heights), list(zip(points,heights))
print(f'PASS four pads: {len(points)} baked-roof samples at {min(heights):.3f} to {max(heights):.3f} m; mesh bases intersect the roof.')

def diff(a,b,folder=frames):
    imgs = [Image.open(folder / f'board-{tag}.ppm').convert('RGB') for tag in (a,b)]
    assert all(im.size == (960,540) for im in imgs)
    delta = ImageChops.difference(*imgs)
    bounds = delta.getbbox()
    if not bounds:
        return None, 0
    raw = delta.crop(bounds).tobytes()
    return bounds, sum(bool(r|g|b) for r,g,b in zip(raw[::3],raw[1::3],raw[2::3]))

def bounded(delta, limits, min_pixels, max_pixels=960*540):
    b,n = delta
    assert b and limits[0] <= b[0] < b[2] <= limits[2] and limits[1] <= b[1] < b[3] <= limits[3] and min_pixels <= n <= max_pixels, (delta,limits)
    return b,n

front = (375,125,610,300)
for tag, limits, pixels in [('market',front,12000),('rain',front,12000),('back',(290,145,690,370),40000),('far',(445,210,520,295),1100)]:
    bounds,n = bounded(diff(tag+'-on', tag+'-off'), limits, pixels)
    print(f'PASS {tag}: {n} visible billboard pixels only in {bounds}.')
for tag in ('map','remote'):
    assert (None,0) == diff(tag+'-on',tag+'-off')
    print(f'PASS {tag}: pixel identical with and without billboard.')
bounds,n = bounded(diff('rain-on','simplified'),front,20,300)
print(f'PASS same-camera LOD: {n} changed detail pixels inside {bounds}; body of ad retained.')
if len(argv) == 4:
    bounds,n = bounded(diff('bench-on','bench-off',Path(argv[3])),(500,0,760,180),10000)
    print(f'PASS matched chase timing frame: {n} visible billboard pixels in {bounds}.')

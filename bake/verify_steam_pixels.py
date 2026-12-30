#!/usr/bin/env python3
"""Verify the street steam captures and the baked paving supporting each vent."""
from pathlib import Path
import re
from struct import unpack_from
from sys import argv

from PIL import Image, ImageChops

source, frames = map(Path, argv[1:3])
header = (source/'src/street_steam.hpp').read_text()
vents = re.findall(r'\{(-?[\d.]+)f,(-?[\d.]+)f,([\d.]+)f,[\d.]+f,(true|false),(true|false)\}', header)
assert len(vents) == 7
samples = []
for x, z, floor, grate, across in vents:
    x, z, floor = float(x), float(z), float(floor)
    local = [(a,b) for a in (-.24, 0, .24) for b in (-.325, 0, .325)] if grate=='true' else [(0,0)]
    samples.append([(x+(b if across=='true' else a), z+(-a if across=='true' else b), floor, []) for a,b in local])
for path in sorted((source/'assets/world').glob('*.rwg')):
    mesh = path.read_bytes(); magic, batches = unpack_from('<II', mesh); assert magic == 0x32574752
    off = 8
    for _ in range(batches):
        _, n = unpack_from('<II', mesh, off); off += 8
        for j in range(0, n, 3):
            (x,y,z),(a,b,c),(d,e,f) = [unpack_from('<3f', mesh, off+(j+i)*48) for i in range(3)]
            if min(y,b,e)>.27 or max(y,b,e)<-.08:
                continue
            det = (c-f)*(x-d)+(d-a)*(z-f)
            if abs(det)<1e-8:
                continue
            x1,x2 = min(x,a,d)-.00001,max(x,a,d)+.00001
            z1,z2 = min(z,c,f)-.00001,max(z,c,f)+.00001
            for group in samples:
                for s,t,level,hits in group:
                    if x1<=s<=x2 and z1<=t<=z2:
                        u=((c-f)*(s-d)+(d-a)*(t-f))/det
                        v=((f-z)*(s-d)+(x-d)*(t-f))/det
                        if min(u,v,1-u-v)>-1e-5:
                            mat, = unpack_from('<f',mesh,off+j*48+44)
                            hits.append((y*u+b*v+e*(1-u-v),mat))
        off += n*48
    assert off == len(mesh),path
for i,group in enumerate(samples):
    gap=[]
    for _,_,seat,hits in group:
        assert hits,i
        top,mat=max(hits)
        assert len(group)>1 or mat==11,(i,top,mat)
        gap.append(top-seat)
    assert max(map(abs,gap)) < .004,(i,gap)
    print(f'PASS vent {i}: all {len(group)} baked contacts within 4 mm of seat.')


def rgb(path):
    with Image.open(path) as im:
        assert im.size==(960,540),path
        return im.convert('RGB')


def load(name):
    return rgb(frames/f'steam-{name}.ppm')


def diff(a,b):
    return ImageChops.difference(a,b).convert('L')


def count(im, threshold):
    return sum(im.histogram()[threshold+1:])


for key,low,high in [('market',900,2400),('yard',1000,3000),('dock-link',1600,4200),('dock-rain',1100,3000),('yard-day',650,1900),('grate',110,300),('stock',220,900)]:
    n=count(diff(load(key+'-on'),load(key+'-off')),11)
    assert low<n<high,(key,n)
    print(f'PASS {key}: {n} matched-view pixels changed over threshold.')
for key, minimum in [('market',400),('yard',700)]:
    n=count(diff(load(key+'-on'),load(key+'-motion')),4)
    assert minimum<n<2800,(key,n)
    print(f'PASS {key} motion: {n} changed pixels after about one second.')
for key in ('map','remote'):
    assert load(key+'-off').tobytes()==load(key+'-on').tobytes(),key
    print(f'PASS {key}: entire frames identical.')
wrap=ImageChops.difference(load('wrap-a'),load('wrap-b'))
assert max(high for low, high in wrap.getextrema())<=1
assert count(wrap.convert('L'),0)<=12
print('PASS clock wrap: no channel differs by more than one 8-bit level.')
assert 30<count(diff(load('wrap-b'),load('jet-and-steam')),11)<480
print('PASS short hydrant jet and dry steam share one view.')
if len(argv)==7:
    for prefix,low,high,paths in [('steam',250,7000,argv[3:5]),('board',5500,22000,argv[5:7])]:
        a,b=[[rgb(Path(d)/f'{prefix}-bench-{n}.ppm') for n in ('off','on')] for d in paths]
        assert all(x.tobytes()==y.tobytes() for x,y in zip(a,b)),prefix
        n=count(diff(*a),11)
        assert low<n<high,(prefix,n)
        print(f'PASS {prefix} timing: {n} changed pixels, both states identical between repeats.')

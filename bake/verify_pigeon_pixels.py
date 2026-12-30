#!/usr/bin/env python3
"""Check the fixed-camera differences for pigeons, map culling and the timed chase."""
from pathlib import Path
from sys import argv

from PIL import Image, ImageChops

frames=Path(argv[1])


def image(root,key):
    with Image.open(root/f'{key}.ppm') as im:
        assert im.size==(960,540),(root,key,im.size)
        return im.convert('RGB')


def delta(a,b):
    return ImageChops.difference(a,b).convert('L').point(lambda v:255 if v>10 else 0)


def compare(a,b,limit,rect):
    d=delta(a,b)
    pixels=d.histogram()[-1]
    x,y,X,Y=d.getbbox()
    l,t,r,b=rect
    assert limit[0]<pixels<limit[1] and l<=x<X<=r and t<=y<Y<=b,(pixels,d.getbbox())
    return pixels


cases={
    'market-feed':((700,1600),(268,335,395,430)),
    'market-return':((650,1700),(267,337,395,431)),
    'yard-flutter':((500,1400),(250,270,462,338)),
    'car-chase':((110,420),(433,245,528,286)),
    'yard-circle':((380,1100),(385,42,906,156)),
    'yard-return':((760,1700),(274,337,402,433)),
    'dock-feed':((720,1700),(563,330,718,441)),
}
for n,(s,r) in cases.items():
    a,b=[image(frames,f'pigeon-{n}-{state}') for state in ('off','on')]
    print(f'PASS {n}: {compare(a,b,s,r)} changed pixels are local to the birds.')
for n in ('map','remote'):
    a,b=[image(frames,f'pigeon-{n}-{state}') for state in ('off','on')]
    assert a.tobytes()==b.tobytes(),n
    print(f'PASS {n}: whole frames identical.')
n=compare(image(frames,'pigeon-market-feed-on'),image(frames,'pigeon-market-peck'),(240,720),(267,336,395,431))
print(f'PASS Market ground animation: {n} pixels change on the four pecking birds.')
for n in ('walk-flutter','car-lift'):
    image(frames,'pigeon-'+n)
if len(argv)==6:
    for name,entries,size,region in (
        ('pigeon',argv[2:4],(110,420),(433,245,528,286)),
        ('board',argv[4:6],(5500,22000),(0,0,960,540)),
    ):
        a,b=[[image(Path(entry),f'{name}-bench-{s}') for s in ('off','on')] for entry in entries]
        assert all(x.tobytes()==y.tobytes() for x,y in zip(a,b)),name
        print(f'PASS {name} matched timing: {compare(*a,size,region)} changed pixels and both states repeat byte-for-byte.')

#!/usr/bin/env python3
"""Extract the four authored tire/rim meshes losslessly from the sealed sedan frame."""
from array import array
from collections import Counter
from pathlib import Path
from sys import argv
from rebuild_geometry import read, write

source, out = map(Path, argv[1:]); data = read(source)[0]
labels = ('fl','fr','rl','rr')
parts = {key:array('f') for key in ('frame',*labels)}
counts = Counter()
for i in range(0,len(data),36):
    face = data[i:i+36]; verts = [face[j:j+12] for j in (0,12,24)]
    a = verts[0]; mat=int(a[11]); colour=tuple(round(v,3) for v in a[5:8])
    in_arch = all(abs(v[0])>.8 and v[1]<.80 and .925<abs(v[2])<1.77 for v in verts)
    wheel = in_arch and ((mat == 6 and colour == (.049,.053,.060)) or
        (mat == 7 and (colour in ((.277,.284,.290),(.529,.553,.553)) or (colour == (.047,.051,.059) and all(1.02<abs(v[0])<1.023 for v in verts)))))
    name = (('f' if a[2]>0 else 'r')+('l' if a[0]<0 else 'r')) if wheel else 'frame'
    if wheel: assert all((v[0]>0)==(a[0]>0) and (v[2]>0)==(a[2]>0) for v in verts)
    parts[name].extend(face)
    counts[(name,mat)] += 1
for n in labels:
    assert counts[n,6] == 336 and counts[n,7] == 256, counts
assert len(data) == sum(map(len,parts.values()))
assert counts['frame',5] == 8
for n,faces in parts.items():
    print(n,write(out/(f'sedan_rolling_{n}.rwg'),{0:faces}),'triangles')

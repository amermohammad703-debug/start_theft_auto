#!/usr/bin/env python3
"""Verify local flock pixels without changes in the remote or map frames."""
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops
root=Path(argv[1]); phases=[]
for tag, minimum in [('walk-a',160),('walk-b',120),('walk-c',30),('yard',80),('dusk',120),('map',0),('remote',0)]:
    on=root/f'gull-{tag}.ppm'; off=root/f'gull-{tag}-off.ppm'
    if not minimum:
        assert on.read_bytes()==off.read_bytes(),tag
        print(f'PASS {tag}: byte-identical with and without birds'); continue
    with Image.open(on) as a, Image.open(off) as b:
        assert a.size==b.size==(960,540)
        delta=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
    bounds=delta.getbbox(); changed=sum(sum(px)>32 for px in delta.get_flattened_data())
    assert bounds and bounds[3]<325 and minimum<=changed<=850,(tag,bounds,changed)
    if tag.startswith('walk'):phases.append(bounds)
    print(f'PASS {tag}: {changed} visible changed pixels in {bounds}, none below upper scene')
assert len(set(phases))==3,phases

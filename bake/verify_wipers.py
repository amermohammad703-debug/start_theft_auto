#!/usr/bin/env python3
"""Matched renders must move the blades, not the body, scenery, map or rear view."""
from pathlib import Path
from PIL import Image, ImageChops
import sys
root=Path(sys.argv[1]); read=lambda n:Image.open(root/f'wiper-{n}.ppm').convert('RGB')
for a,b in [('orbit-bare','orbit-parked'),('orbit-parked','orbit-mid'),('orbit-mid','orbit-high'),('dusk-parked','dusk-sweep')]:
    diff=ImageChops.difference(read(a),read(b)); x,y,X,Y=diff.getbbox()
    assert 385<=x<X<=585 and 232<=y<Y<=302,(a,b,(x,y,X,Y))
    changed=sum(sum(px)>25 for px in diff.get_flattened_data())
    assert changed>110,(a,b,changed)
    print(f'PASS {a} vs {b}: {changed} marked pixels within the windshield bounds')
for a,b in [('rear-parked','rear-high'),('map-parked','map-high')]:
    assert not ImageChops.difference(read(a),read(b)).getbbox(),(a,b)
    print(f'PASS {a} vs {b}: fully occluded or skipped, unchanged pixels')

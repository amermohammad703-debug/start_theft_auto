#!/usr/bin/env python3
"""Pack two guarded poses against the original neighborhood wardrobes."""
import struct
import sys
from array import array
from pathlib import Path
from rebuild_geometry import read

source, assets, dest = map(Path, sys.argv[1:4])
name = sys.argv[4]
offset, suffix = {'first':(11,''),'second':(17,'_second'),'west':(23,'_west'),'north':(33,'_north'),'lantern':(43,'_lantern'),'foundry':(51,'_foundry'),'freight':(59,'_freight')}[name]
baseline = read(assets / f'market_walker{suffix}.rwg')
count = sum(len(a)//12 for a in baseline.values())
with (dest / f'walker{suffix}.guard').open('wb') as f:
    f.write(struct.pack('<3I', 0x314f4d50, 2, count))
    for i in range(2):
        batches = {k+offset if k else 0:a for k,a in read(source / f'walker_{i:02d}.rwg').items()}
        assert list(batches) == list(baseline), (name, batches.keys(), baseline.keys())
        floor = min(min(a[1::12]) for a in batches.values())
        assert -.24 < floor < .23, (name, i, floor)
        packed = array('h')
        for k,a in batches.items():
            b = baseline[k]
            assert len(a)==len(b)
            for j in range(0,len(a),12):
                assert a[j+3:j+8]==b[j+3:j+8] and a[j+11]==b[j+11], (name, i, k, j, 'mismatched UV/color/batch')
                a[j+1] += .007-floor
                packed.extend(round(a[j+x]*(10000 if x<3 else 32760)) for x in (0,1,2,8,9,10))
        if sys.byteorder != 'little': packed.byteswap()
        f.write(packed)
print(f'PASS {name}: two grounded, rigged poses, {count} matched UV/material vertices apiece')

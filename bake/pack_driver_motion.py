#!/usr/bin/env python3
"""Compact sampled poses for interpolation, leaving textures/topology in the sealed base pose."""
from pathlib import Path
from array import array
from struct import pack
import hashlib,sys
from rebuild_geometry import read
src,assets=map(Path,sys.argv[1:]); base=read(assets/'peter_driver.rwg')
sha=lambda p:hashlib.sha256(p.read_bytes()).digest()
known={sha(p):int(p.stem.split('_')[1]) for p in assets.glob('tex_*.png')}
mapping={int(p.stem.split('_')[1]):known[sha(p)] for p in src.glob('tex_*.png')}
names=[f'steer_{i}' for i in range(5)]+[f'board_{side}_{i}' for side,n in [('L',5),('R',6)] for i in range(n)]
with (assets/'driver.motion').open('wb') as f:
    f.write(pack('<III',0x314f4d50,len(names),sum(len(d)//12 for d in base.values())))
    for name in names:
        pose={mapping[k]:v for k,v in read(src/(name+'.rwg')).items()}; assert pose.keys()==base.keys()
        for k,d in base.items():
            p=pose[k]; assert len(p)==len(d)
            values=array('h')
            for i in range(0,len(d),12):
                assert p[i+3:i+8]==d[i+3:i+8] and p[i+11]==d[i+11]
                values.extend(round(p[i+j]*10000) for j in (0,1,2));values.extend(round(p[i+j]*32760) for j in (8,9,10))
            if sys.byteorder!='little':values.byteswap()
            values.tofile(f)
print('Packed 16 poses with topology and texture coordinates matching the sealed base.')

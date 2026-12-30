#!/usr/bin/env python3
"""Repoint baked pose to the already sealed street textures, without duplicating them."""
import hashlib, struct, sys
from pathlib import Path
source,dest=map(Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).digest()
lookup={sha(p):int(p.stem.split('_')[1]) for p in dest.glob('tex_*.png')}
raw=bytearray((source/'peter_driver.rwg').read_bytes())
magic,n=struct.unpack_from('<II',raw);assert magic==0x32574752 and n==6
pos=8
for i in range(n):
    tex, count=struct.unpack_from('<II',raw,pos)
    if tex:struct.pack_into('<I',raw,pos,lookup[sha(source/f'tex_{tex}.png')])
    pos+=8+count*48
assert pos==len(raw)
(dest/'peter_driver.rwg').write_bytes(raw)
print('Baked original Peter: all six texture batches matched existing street textures byte for byte.')

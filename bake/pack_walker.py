#!/usr/bin/env python3
"""Map original custom wardrobe textures and pack grounded, interpolable pose frames."""
import shutil,struct,sys
from array import array
from pathlib import Path
from rebuild_geometry import read,write
source,dest=map(Path,sys.argv[1:3])
kind=sys.argv[3] if len(sys.argv)>3 else 'first'
offset,suffix={'first':(11,''),'second':(17,'_second'),'west':(23,'_west'),'north':(33,'_north'),'lantern':(43,'_lantern'),'foundry':(51,'_foundry'),'freight':(59,'_freight')}[kind]
frames=[read(source/f'walker_{i:02d}.rwg') for i in range(13)]
base=frames[0]; assert len([k for k in base if k])==6 and (0 in base)==(kind in ("west","north","lantern","foundry","freight"))
for frame in frames:
    assert frame.keys()==base.keys()
    floor=min(min(a[1::12]) for a in frame.values())
    assert abs(floor)<.16, floor
    for key,a in frame.items():
        assert len(a)==len(base[key])
        for i in range(1,len(a),12):a[i]-=floor-.007
for key in base:
    if key:shutil.copyfile(source/f'tex_{key}.png',dest/f'tex_{key+offset}.png')
write(dest/f'market_walker{suffix}.rwg',{k+offset if k else 0:a for k,a in base.items()})
count=sum(len(a)//12 for a in base.values())
with (dest/f'walker{suffix}.motion').open('wb') as f:
    f.write(struct.pack('<3I',0x314f4d50,len(frames),count))
    for frame in frames:
        out=array('h')
        for k,a in frame.items():
            b=base[k]
            for j in range(0,len(a),12):
                assert a[j+3:j+8]==b[j+3:j+8] and a[j+11]==b[j+11], 'Changing pose topology or UV'
                out.extend(round(a[j+x]*(10000 if x<3 else 32760)) for x in (0,1,2,8,9,10))
        if sys.byteorder!='little':out.byteswap()
        f.write(out)
print(f'PASS twelve grounded skin poses and idle, {count} matching vertices per pose; retained original UVs and all six wardrobe textures')

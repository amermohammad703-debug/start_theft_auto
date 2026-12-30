#!/usr/bin/env python3
"""Check local plume pixels against identical shots with the smoke hidden."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops
root=Path(argv[1]);
for tag,ybottom in [('workshops',316),('street',319),('walk',226),('dusk',316),('map',0),('remote',0)]:
    off,phase_a,phase_b=(root/f'chimney-{tag}-{phase}.ppm' for phase in ('off','a','b'))
    if not ybottom:
        assert off.read_bytes()==phase_a.read_bytes()==phase_b.read_bytes(),tag
        print(f'PASS {tag}: byte-identical in all three states');continue
    images=[Image.open(p).convert('RGB') for p in (off,phase_a,phase_b)]
    for i,j in ((0,1),(1,2)):
        delta=ImageChops.difference(images[i],images[j]); box=delta.getbbox()
        changed=sum(sum(pixel)>15 for pixel in delta.get_flattened_data())
        assert box and 0<box[1]<box[3]<=ybottom and (120 if i else 1200)<=changed<=6500,(tag,box,changed)
        if tag=='workshops' and i==0:
            assert delta.crop((245,120,430,315)).getbbox() and delta.crop((540,55,725,250)).getbbox(),'Expected both plumes'
        print(f'PASS {tag} {i}/{j}: {changed} visible changed pixels in plume envelope {box}')

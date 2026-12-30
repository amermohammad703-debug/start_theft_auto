#!/usr/bin/env python3
"""Matched-image checks for frond-only changes and unchanged remote/map frames."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops
root=Path(argv[1]);
for tag,ybottom in [('row',246),('walk',240),('near',276),('dusk',246),('map',0),('remote',0)]:
    rest,phase_a,phase_b=(root/f'palm-{tag}-{phase}.ppm' for phase in ('rest','a','b'))
    if not ybottom:
        assert rest.read_bytes()==phase_a.read_bytes()==phase_b.read_bytes(),tag
        print(f'PASS {tag}: byte-identical in all three breeze states');continue
    images=[Image.open(p).convert('RGB') for p in (rest,phase_a,phase_b)]
    for i,j in ((0,1),(1,2)):
        delta=ImageChops.difference(images[i],images[j]); box=delta.getbbox()
        changed=sum(sum(pixel)>35 for pixel in delta.get_flattened_data())
        assert box and 0<box[1]<box[3]<=ybottom and 1400<=changed<=12500,(tag,box,changed)
        if tag=='row':assert not delta.crop((375,0,610,540)).getbbox(),'Space between crowns changed'
        print(f'PASS {tag} {i}/{j}: {changed} visible changed pixels near the fronds {box}, rest of scene unchanged')

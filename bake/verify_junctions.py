#!/usr/bin/env python3
"""Check distinct aspects on the static camera and bearing change on release."""
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); captures=root/'proof'
roi=(454,177,505,239); street=(245,265,775,420); sky=(0,0,960,160)
checks=(('red',lambda r,g,b:r>170 and r>g+78 and r>b+67),
        ('amber',lambda r,g,b:r>175 and g>129 and r>g+25 and g>b+65),
        ('green-match',lambda r,g,b:g>156 and g>r+65 and g>b+22))
for name in ('market','freight','cooper'):
    frames={k:Image.open(captures/f'junction-{name}-{k}.ppm') for k in ('red','amber','green-match','green-moving','off')}
    levels=[];ys=[]
    for phase,is_color in checks:
        head=frames[phase].crop(roi)
        lit=[i//head.width for i,px in enumerate(head.get_flattened_data()) if is_color(*px)]
        assert len(lit)>=35,(name,phase,len(lit));levels.append(len(lit));ys.append(sum(lit)/len(lit))
    assert ys[1]-ys[0]>6 and ys[2]-ys[1]>6,(name,ys)
    assert all(not ImageChops.difference(frames['red'].crop(sky),frames[k].crop(sky)).getbbox() for k in ('amber','green-match','off'))
    assert ImageChops.difference(frames['green-moving'].crop(street),frames['green-match'].crop(street)).getbbox(), name
    assert ImageChops.difference(frames['red'],frames['off']).getbbox(), name
    print(f'PASS {name}: top red {levels[0]}, middle amber {levels[1]}, bottom green {levels[2]} pixels, unchanged sky and visible car departure')

#!/usr/bin/env python3
"""Replace only the name panel of the existing fictional storefront texture templates."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw
from bake_world import GLYPH
p=argparse.ArgumentParser();p.add_argument('district',type=Path);p.add_argument('assets',type=Path);a=p.parse_args()
for kit in json.loads(a.district.read_text())['retail_kit']:
    original,dest=kit['texture']; image=Image.open(a.assets/f'tex_{original}.png').convert('RGB')
    if image.size!=(512,341):raise ValueError('Unexpected storefront template size')
    draw=ImageDraw.Draw(image)
    color=tuple(kit['sign_color']); name=kit['sign']; scale=3
    draw.rectangle((19,159,492,188),fill=color)
    draw.line((19,159,492,159),fill=tuple(min(255,v+36) for v in color),width=1)
    draw.line((19,188,492,188),fill=tuple(max(0,v-25) for v in color),width=1)
    draw.rectangle((130,197,386,212),fill=tuple(image.getpixel((119,205))))
    # Remove the inherited store-specific door lettering but preserve glass and knob.
    draw.rectangle((210,243,301,258),fill=tuple(image.getpixel((235,266))))
    if kit.get('blank_panel'): name=''
    x=(512-len(name)*6*scale+scale)//2
    for i,c in enumerate(name):
        for y in range(7):
            bits=int(GLYPH[c][2*y:2*y+2],16)
            for j in range(5):
                if bits&(16>>j):
                    l=x+(6*i+j)*scale;t=163+y*scale
                    draw.rectangle((l,t,l+scale-1,t+scale-1),fill=(231,220,180))
    image.save(a.assets/f'tex_{dest}.png')

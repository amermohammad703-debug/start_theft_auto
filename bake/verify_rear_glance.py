#!/usr/bin/env python3
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

frames=Path(argv[1]); active={'parked':501774,'driving':501595,'custom-orbit':501546,'rain':501643}
gated={'foot','board','map','tight-clearance','exit'}
views=('off','on','released')
assert {p.name for p in frames.glob('*.ppm')}=={f'rear-glance-{tag}-{view}.ppm' for tag in active.keys()|gated for view in views}
for tag in sorted(active.keys()|gated):
    a,b,c=(frames/f'rear-glance-{tag}-{view}.ppm' for view in views)
    assert a.read_bytes()==c.read_bytes(), (tag,'release')
    if tag in gated:
        assert a.read_bytes()==b.read_bytes(), (tag,'gated')
        print(f'PASS {tag}: exact frame during hold and release.')
        continue
    front,back=(Image.open(p).convert('RGB') for p in (a,b))
    assert front.size==back.size==(960,540)
    diff=ImageChops.difference(front,back).tobytes()
    assert sum(bool(r|g|b) for r,g,b in zip(diff[::3],diff[1::3],diff[2::3]))==active[tag],tag
    for box in ((65,420,115,469),(164,468,230 if tag=='parked' else 239,486)):
        assert front.crop(box).tobytes()==back.crop(box).tobytes(),(tag,box)
    print(f'PASS {tag}: direction changes the street, radar and speed samples unchanged, exact release.')

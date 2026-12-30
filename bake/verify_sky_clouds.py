#!/usr/bin/env python3
"""Fixed viewpoints: motion stays in the sky; weather changes cloud color."""
from pathlib import Path
from sys import argv
from PIL import Image,ImageChops,ImageStat
root=Path(argv[1]); fps=960*540

def files(tag, names='off a b'):
    return [root/f'sky-{tag}-{s}.ppm' for s in names.split()]

def read(p):
    with Image.open(p) as i:
        assert i.size==(960,540)
        return i.convert('RGB')

for tag in ('day','east','dusk','eastward','rain'):
    off,a,b=map(read,files(tag))
    for action,one,two in [('coverage',off,a),('drift',a,b)]:
        d=ImageChops.difference(one,two);bounds=d.getbbox();visible=sum(max(c)>4 for c in d.get_flattened_data())
        assert bounds and bounds[3]<377 and 15000<visible<fps*.44,(tag,action,bounds,visible)
        print(f'PASS {tag} {action}: {visible} visibly changed pixels; exact match beneath sky envelope')
    if tag=='day':
        wrap,step=files('day','wrap step')
        assert files('day','a')[0].read_bytes()==wrap.read_bytes(),'Texture repeat changed the sky'
        delta=ImageChops.difference(a,read(step));peak=max(hi for lo,hi in delta.getextrema());assert peak<=4 and sum(max(v)>2 for v in delta.get_flattened_data())<250,peak
        print(f'PASS a full repeat matches byte for byte; one 60 Hz step changes at most {peak}/255 per channel')

sky=lambda tag:read(files(tag,'a')[0]).crop((88,95,310,180))
r,g,b=ImageStat.Stat(sky('dusk')).mean;rr,rg,rb=ImageStat.Stat(sky('rain')).mean
er,eg,eb=ImageStat.Stat(sky('eastward')).mean
assert r-g>10 and r>b+5 and rr<rg<rb and rr+15<r and eb>er+25
print('PASS at fixed phase: the west-facing dusk cloud bank is warmer than the east and loses the warm tint in rain')
off,a,b=files('map');assert off.read_bytes()==a.read_bytes()==b.read_bytes()
print('PASS full map: byte-identical with cloud layer absent and at both phases')

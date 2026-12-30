#!/usr/bin/env python3
"""Check displayed speed and its independent gates using matched desktop frames."""
from math import floor
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

root,log=map(Path,argv[1:3]); names={'seated':0, 'forward':16, 'braked':0, 'reverse-rain':7}
controls='foot board hidden-radar full-map exiting exited'.split()
expected={**names,'foot':None,'board':None,'hidden-radar':16,'full-map':16,'exiting':None,'exited':None}
glyph={'0':'0E11131519110E','1':'040C040404040E','6':'0E10101E11110E','7':'1F010204080808',
       'K':'11121418141211','M':'111B1515111111','/':'01010204081010','H':'1111111F111111',' ':'00000000000000'}
records={}
for row in log.read_text().splitlines():
    if not row.startswith('SPEED ') or row.startswith('SPEED BENCH '):continue
    _,n,velocity,number,driving,transfer=row.split(); v=float(velocity)
    assert ((floor(abs(v)*3.6) if driving=='1' and transfer=='0' else None) == (int(number) if number!='none' else None)),row
    if n=='reverse-rain':assert v<0
    if n=='forward':assert v>0
    records[n]=int(number) if number!='none' else None
assert records==expected,records
assert {f.name for f in root.glob('*.ppm')}=={f'speed-{n}-{s}.ppm' for n in expected for s in ('off','on')}
for n in (*names,*controls):
    off,on=[Image.open(root/f'speed-{n}-{s}.ppm').convert('RGB') for s in ('off','on')]; assert off.size==on.size==(960,540)
    bounds=ImageChops.difference(off,on).getbbox()
    if n in controls:
        assert bounds is None,(n,bounds);print(f'PASS {n}: exactly unchanged');continue
    text=f'{records[n]} KM/H'; box=(164,468,240 if records[n]>=10 else 231,486)
    assert bounds==box and on.getpixel((165,477))==(94,224,196),(n,bounds)
    for j,k in enumerate(text):
        for r in range(7):
            mask=int(glyph[k][2*r:2*r+2],16)
            for c in range(5):
                at=(floor(171+(j*6+c+.5)*1.55),floor(471.55+(r+.5)*1.55))
                assert on.getpixel(at)==((240,242,224) if mask&(16>>c) else (13,22,27)),(n,k,r,c,on.getpixel(at))
    print(f'PASS {n}: read {text} against signed simulation speed; only {box} changed')

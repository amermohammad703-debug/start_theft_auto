#!/usr/bin/env python3
"""Verify fixed-camera light controls and retained daylight/earlier dusk pictures."""
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import warnings
warnings.filterwarnings("ignore",category=DeprecationWarning)

root=Path(sys.argv[1]);shots=root/'proof'
def get(stem): return Image.open(shots/f'headlight-{stem}.ppm').convert('RGB')
def diff(a,b): return ImageChops.difference(a,b)
assert diff(get('day'),get('day-control')).getbbox() is None
roi=(155,58,638,127)
for name in ['player','service','civilian','grid','cooper']:
    on=get(name);off=get(name+'-control')
    assert not diff(on.crop(roi),off.crop(roi)).getbbox(),name
    lens=(426,243,537,270)
    onp=list(on.crop(lens).getdata());offp=list(off.crop(lens).getdata())
    assert sum(a[0]-b[0]>55 and a[1]-b[1]>45 for a,b in zip(onp,offp))>20,name
    road=(235,310,505,490) if name!='service' else (489,321,739,492)
    onp=list(on.crop(road).getdata());offp=list(off.crop(road).getdata())
    assert sum(a[0]-b[0]>22 and a[1]-b[1]>17 for a,b in zip(onp,offp))>1000,name
    print('PASS full dusk: front lenses and forward pavement light; upper street and sky identical:',name)
lens=(426,244,537,270)
def lift(name):
    return ImageStat.Stat(get(name).crop(lens)).mean[0]-ImageStat.Stat(get(name+'-control').crop(lens)).mean[0]
assert 1<lift('fade')<lift('player')-3,(lift('fade'),lift('player'))
assert not diff(get('player-empty').crop((426,244,542,271)),get('player-control').crop((426,244,542,271))).getbbox()
assert not diff(get('drive').crop((21,379,168,537)),get('drive-control').crop((21,379,168,537))).getbbox()
print('PASS daytime off, matched late fade and full dusk, player lenses off when empty, identical minimap with lamps on or off')
for olddir,newdir,glob in [('previous-day','inherited-day','*.ppm'),('previous-dusk','proof','dusk-*.ppm')]:
    prior=sorted((root/olddir).glob(glob));assert len(prior)>=7,olddir
    pixels=0;exact=0
    for f in prior:
        img=diff(Image.open(f).convert('RGB'),Image.open(root/newdir/f.name).convert('RGB'))
        if not img.getbbox():exact+=1;continue
        assert max(hi for lo,hi in img.getextrema())<=1,f.name
        pixels+=sum(x!=(0,0,0) for x in img.getdata())
    print(f'PASS {olddir}: {exact}/{len(prior)} exact; remaining total {pixels} pixels differ by at most one color level')

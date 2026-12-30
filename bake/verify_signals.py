#!/usr/bin/env python3
"""Check matched amber regions, blink darkness, and unchanged inherited lighting."""
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); proof=root/'proof'
regions={
    'player-left':(405,270,425,286), 'player-right':(538,268,557,285),
    'player-front':(529,253,547,269), 'player-right-day':(538,268,557,285),
    'service':(538,268,557,285), 'civilian':(405,270,425,286),
    'grid':(405,270,425,286), 'cooper':(405,270,425,286),
}
for name,roi in regions.items():
    on=Image.open(proof/f'signal-{name}.ppm'); off=Image.open(proof/f'signal-{name}-off.ppm')
    d=ImageChops.difference(on,off); bounds=d.getbbox(); assert bounds,name
    x,y,X,Y=bounds;a,b,A,B=roi;assert a<=x<X<=A and b<=y<Y<=B,(name,bounds,roi)
    lit=sum(r-g>35 and g-b>35 and r>170 and r-r0>55
            for (r,g,b),(r0,_,_) in zip(on.crop(roi).get_flattened_data(),off.crop(roi).get_flattened_data()))
    assert lit>=45,(name,lit)
    print(f'PASS {name}: {lit} visible bright amber pixels; changed bounds {bounds}, everything else identical')
assert (proof/'signal-player-blink-dark.ppm').read_bytes()==(proof/'signal-player-left-off.ppm').read_bytes()
print('PASS dark portion of player blink is pixel-identical to disabled emission')
if (root/'previous-proof').exists():
    for prefix in ('rear-','headlight-','dusk-'):
        prev=sorted((root/'previous-proof').glob(prefix+'*.ppm'));assert len(prev)>3,prefix
        exact=0;changed=0
        for f in prev:
            d=ImageChops.difference(Image.open(f),Image.open(proof/f.name));assert max(hi for lo,hi in d.getextrema())<=1,f.name
            if not d.getbbox():exact+=1
            else:changed+=sum(px!=(0,0,0) for px in d.get_flattened_data())
        print(f'PASS {prefix[:-1]}: {exact}/{len(prev)} exact, {changed} pixels changed by at most one color level')

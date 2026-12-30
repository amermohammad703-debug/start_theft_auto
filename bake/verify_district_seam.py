from pathlib import Path
import sys
from PIL import Image, ImageChops

root = Path(sys.argv[1]); prefix = 'district-seam-'
changed = ('false-market','false-market-rain')
controls = ('into-dock','into-yard','market-rain','spawn-silent')
files = {*changed,*controls}
assert {p.name for p in root.glob('*.ppm')} == {f'{prefix}{tag}-{side}.ppm' for tag in files for side in ('off','on')}
card = (752,485,932,509); teal = (94,224,196)
for tag in sorted(files):
    with Image.open(root / f'{prefix}{tag}-off.ppm') as before, Image.open(root / f'{prefix}{tag}-on.ppm') as after:
        diff = ImageChops.difference(before, after); bounds = diff.getbbox()
        assert bounds == (card if tag in changed else None), (tag, bounds)
        if tag in changed:
            raw = diff.crop(card).tobytes()
            assert all(r | g | b for r,g,b in zip(raw[::3],raw[1::3],raw[2::3])), tag
            assert before.getpixel((753,507)) == teal and after.getpixel((753,507)) != teal
        else:
            row = [after.getpixel((x,507)) for x in range(680,932)]
            assert (teal in row) == (tag != 'spawn-silent'), (tag, 'Named entry card visibility')
        print(f'PASS {tag}: {bounds}')

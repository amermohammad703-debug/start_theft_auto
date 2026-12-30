from pathlib import Path
import sys
from PIL import Image, ImageChops
root = Path(sys.argv[1]); prefix = 'grate-rim-'
expected = {'dock-near': ((382,238,557,346),97), 'dock-rain': ((368,51,587,330),92),
            'map-control': (None,0), 'remote': (None,0), 'street-view': ((447,314,512,338),9),
            'yard-native': ((382,238,557,346),97), 'yard-rotated': ((368,246,587,330),91)}
assert {p.name for p in root.glob('*.ppm')} == {f'{prefix}{tag}-{side}.ppm' for tag in expected for side in ('off','on')}
for tag, want in expected.items():
    with Image.open(root / f'{prefix}{tag}-off.ppm') as before, Image.open(root / f'{prefix}{tag}-on.ppm') as after:
        diff = ImageChops.difference(before, after); bounds = diff.getbbox()
        raw = diff.crop(bounds).tobytes() if bounds else b''
        got = (bounds, sum(bool(r | g | b) for r,g,b in zip(raw[::3],raw[1::3],raw[2::3])))
        assert got == want, (tag,got,want)
        if tag == 'dock-rain':
            assert diff.crop((0,0,960,235)).getbbox() == (481,51,482,52)
        print(f'PASS {tag}: {got}')

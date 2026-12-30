from pathlib import Path
import sys
from PIL import Image, ImageChops

root = Path(sys.argv[1]); prefix = 'dock-callout-'
expected = {'clear': 2527, 'empty': 2621, 'minimap': 0, 'pin': 2604, 'player': 2527, 'rain': 2527}
label = (319,449,406,461); old_label = (298,437,386,449)
assert {p.name for p in root.glob('*.ppm')} == {f'{prefix}{tag}-{side}.ppm' for tag in expected for side in ('off','on')}
white = (240,242,224); masks = set()
def values(im, box, rgb):
    crop = im.crop(box)
    data = crop.get_flattened_data() if hasattr(crop, 'get_flattened_data') else crop.getdata()
    return tuple(p == rgb for p in data)
for tag, n in expected.items():
    with Image.open(root / f'{prefix}{tag}-off.ppm') as before, Image.open(root / f'{prefix}{tag}-on.ppm') as after:
        diff = ImageChops.difference(before, after); bounds = diff.getbbox()
        assert bounds == ((278,421,407,463) if n else None), (tag, bounds)
        if n:
            raw = diff.crop(bounds).tobytes()
            assert sum(bool(r | g | b) for r,g,b in zip(raw[::3],raw[1::3],raw[2::3])) == n, tag
            new_mask = values(after,label,white); masks.add(new_mask); assert sum(new_mask) == 303
            old_mask = values(before, old_label, white)
            assert sum(old_mask) == (290 if tag in ('player','clear','rain') else 303)
        color = (240,140,247) if tag == 'pin' else (94,224,196)
        a,b = [values(im,(274,435,301,462),color) for im in (before,after)]
        assert a == b and (any(a) == (tag in ('pin','player','clear','rain'))), tag
        print(f'PASS {tag}: {n} changed pixels; label and marker masks checked')
assert len(masks) == 1, 'Dock Link label is covered or altered in one of the full-map pairs'

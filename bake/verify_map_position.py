from pathlib import Path
import sys
from PIL import Image, ImageChops

folder = Path(sys.argv[1]); prefix = 'map-position-'
active = ['unnamed-foot','unnamed-clear','unnamed-rain']
controls = ['market','cooper','freight-seated','radar-control']
expected = {**dict.fromkeys(active, ((661,145,786,156),455)), **dict.fromkeys(controls, (None,0))}
assert {p.name for p in folder.glob('*.ppm')} == {f'{prefix}{tag}-{side}.ppm' for tag in expected for side in ('off','on')}
new_text = set()
for tag, target in expected.items():
    with Image.open(folder / f'{prefix}{tag}-off.ppm') as before, Image.open(folder / f'{prefix}{tag}-on.ppm') as after:
        assert before.size == after.size == (960, 540)
        diff = ImageChops.difference(before, after)
        data = diff.get_flattened_data() if hasattr(diff, 'get_flattened_data') else diff.getdata()
        actual = (diff.getbbox(), sum(px != (0,0,0) for px in data))
        assert actual == target, (tag, actual, target)
        if tag in active: new_text.add(after.crop(target[0]).tobytes())
        print(f'PASS {tag}: {actual}')
assert len(new_text) == 1, 'The same city label must render regardless of weather, vehicle and pin'

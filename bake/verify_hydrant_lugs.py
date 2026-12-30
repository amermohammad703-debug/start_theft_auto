from pathlib import Path
import sys
from PIL import Image, ImageChops

folder = Path(sys.argv[1]); prefix = 'hydrant-lugs-'
expected = {'far': (None, 0), 'map': (None, 0), 'market': ((445,269,529,289),278),
            'silhouette': (None, 0), 'street': ((467,307,504,318),58),
            'tumbled': ((590,364,726,507),277), 'yard-rain': ((445,269,529,289),278)}
assert len(list(folder.glob(f'{prefix}*.ppm'))) == 2 * len(expected)
for tag, target in expected.items():
    with Image.open(folder / f'{prefix}{tag}-off.ppm') as before, Image.open(folder / f'{prefix}{tag}-on.ppm') as after:
        diff = ImageChops.difference(before, after)
        data = diff.get_flattened_data() if hasattr(diff, 'get_flattened_data') else diff.getdata()
        actual = (diff.getbbox(), sum(px != (0,0,0) for px in data))
        assert actual == target, (tag, actual, target)
        print(f'PASS {tag}: {actual}')

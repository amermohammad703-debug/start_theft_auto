#!/usr/bin/env python3
"""Check marker and pavement patches in matched old/new 960x540 replay frames."""
from pathlib import Path
import sys
from PIL import Image, ImageChops

before, after = map(Path, sys.argv[1:3])
areas = {'market-close': (363, 218, 595, 279), 'market-drive': (142, 168, 280, 202),
         'foundry-close': (378, 217, 604, 270), 'foundry-drive': (593, 142, 745, 177)}
for view, marker in areas.items():
    name = f'arrival-{view}.ppm'
    delta = ImageChops.difference(Image.open(before / name).convert('RGB'), Image.open(after / name).convert('RGB'))
    assert delta.size == (960, 540)
    patch = delta.crop(marker)
    pixels = patch.get_flattened_data() if hasattr(patch, "get_flattened_data") else patch.getdata()
    hits = sum(max(pixel) > 20 for pixel in pixels)
    assert hits > 1000, (view, hits)
    assert not delta.crop((75, 415, 235, 520)).getbbox(), (view, 'pavement changed')
    print(f'PASS {view}: {hits} strong marker-patch differences; 16,800 identical pavement-control pixels')

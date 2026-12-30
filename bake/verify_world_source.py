#!/usr/bin/env python3
"""Compare a fresh bake byte for byte and prepare an optional JSON-only add-on fixture."""
import argparse,json,shutil
from pathlib import Path
from bake_world import bake,read
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('assets',type=Path);p.add_argument('scratch',type=Path);p.add_argument('--extra',action='store_true');a=p.parse_args()
assert not a.scratch.exists(),'Choose a fresh scratch directory'
a.scratch.mkdir(); source=a.scratch/'source'; assets=a.scratch/'assets'
shutil.copytree(a.source,source);shutil.copytree(a.assets,assets,ignore=shutil.ignore_patterns('world'))
bake(source,assets,'salt_harbor.json')
want={f.name for f in (a.assets/'world').iterdir()}
assert want=={f.name for f in (assets/'world').iterdir()}
for f in want: assert (assets/'world'/f).read_bytes()==(a.assets/'world'/f).read_bytes(), f
print('PASS fresh district bake matches every runtime file byte for byte')
if a.extra:
    recipe=source/'salt_harbor.json';r=json.loads(recipe.read_text());r['districts'].append('inspection_pocket.json');recipe.write_text(json.dumps(r))
    (source/'inspection_pocket.json').write_text(json.dumps({'id':'inspection_pocket','name':'Inspection Pocket','area':[27.6,-81,28.4,-80], 'objects':[{'type':'crate','at':[28,.009,-80.5],'size':[.62,.73,.62]}]}))
    bake(source,assets,'salt_harbor.json')
    assert read(assets/'world/inspection_pocket.rwg')[0]
    assert 'district 27.6 -81 28.4 -80 Inspection Pocket' in (assets/'world/layout.txt').read_text()
    print(f'PASS JSON-only extra mesh, label and collision generated. Run MARKET_LAYOUT_QA=1 --test using {assets} to verify runtime loading.')
